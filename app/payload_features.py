r"""
payload_features.py  (v6: bağlam duyarlı skorlama + katmanlı çözümleme)
Payload -> sayısal özellik dönüşümü için TEK kaynak.
Hem veri hazırlama (Complete_Dataset_hazirla.py) hem tahmin (tahmin.py) bu dosyayı import eder.

Skorlama (her saldırı türü için):
  STRONG desen : saldırıya özgü YAPI, tek başına yeterli (union select, ' or 1=1, <script, ../, |whoami ...) -> her biri +1
  WEAK desen   : normal metinde de geçebilen kelime/işaret (select, where, --, |, &, ..)
                 n adet weak eşleşme = 0.25 * n^2 puan:  1 = 0.25, 2 = 1.0, 3 = 2.25
  skor = strong_sayısı + 0.25 * weak_sayısı^2   (n_sqli, n_xss, ...)
  oran = skor / uzunluk                          (r_sqli, r_xss, ...)

v5'te strong desenler BAĞLAM ister (yanlış alarmı azaltmak için):
  "2+2=4"        -> sayı=sayı tek başına strong değil; ancak or/and/where/tırnak bağlamında strong
  "yazı -- yazı" -> "--" yalnızca tırnak/parantez/rakam/; yanında ya da satır sonunda strong
  "| whoami"     -> ayırıcıyı (| ; & && ||) bir KOMUT adı izlerse strong, tek başına | weak
  "C:\\Users\\.." -> sürücü yolu weak; yalnızca C:\\windows gibi sistem yolları strong
ÇÖZÜMLEME (analyze): payload en fazla 5 katman boyunca, değişmeyene kadar şu kodlamalardan arındırılır:
  unicode (NFKC: tam genişlikli ＜ -> <, sıfır genişlikli karakterler), percent (%3c, çift/üçlü %253c), %uXXXX,
  HTML entity (&lt; &#60; &#x3c;), \xNN ve \uNNNN, 0x2e0x2e0x2f / 0x3c7363..., CHAR(60,115)/String.fromCharCode(...),
  UTF-7 (+ADw-), base64 / base64url ve düz hex dizeleri.
  Base64/hex yalnızca sonuç OKUNABİLİR METİN ise kabul edilir (rastgele bayt çıkaran hash, token, kelime çözülmez).
Desenler şu görünümlerin HERHANGİ BİRİNDE eşleşirse sayılır: ham, çözülmüş, '+' boşluğa çevrilmiş, /*yorum*/ silinmiş.
Accept başlıklarındaki "*/*", "image/*" gibi MIME joker karakterleri "mime" olarak normalize edilir (SQL yorumu değil).

BU MODÜL SADECE DÖNÜŞÜM İÇİNDİR: payload -> sayısal özellik vektörü. Sınıflandırma kararını yalnızca model verir;
burada karar/çekimserlik kuralı YOKTUR (explain() yalnızca açıklama/inceleme amaçlıdır).
Desen eklemek/değiştirmek istersen sadece burayı düzenle, veriyi yeniden üret, modeli yeniden eğit
ve kontrol_testi.py ile yanlış alarm / kaçırma durumuna bak.
"""
import re
import html
import base64
import binascii
import unicodedata
from functools import lru_cache
from urllib.parse import unquote

import math
from collections import Counter

import pandas as pd

CLASS_MAP = {"norm": "c0", "sqli": "c1", "xss": "c2", "cmdi": "c3", "path-traversal": "c4",
             "nosqli": "c5", "ssti-csti": "c6", "xxe": "c7"}
CLASSES = list(CLASS_MAP.values())
NAMES = {v: k for k, v in CLASS_MAP.items()}      # c0 -> norm ...

WEAK_UNIT = 0.25      # tek weak eşleşmenin puanı; n adet weak -> WEAK_UNIT * n^2

# Komut adları: tek başına komut sayılabilecekler / yanında argüman isteyenler (günlük dilde de geçer)
_CMD = (r"(?:ls|cat|id|dir|whoami|uname|pwd|ping|nc|ncat|netcat|netstat|ipconfig|ifconfig|curl|wget|sleep|echo|"
        r"rm|chmod|chown|kill|tasklist|systeminfo|nslookup|telnet|bash|sh|cmd|powershell|python\d?|perl|php|ruby|"
        r"printf|expr|sed|awk|nohup|ps|env|groups|last|hostname|uptime|top|pkill|reg|ver|dash|zsh|ksh|make|w)")
_CMD_ARG = r"(?:type|head|tail|find|which|grep|net|tr|wc|timeout)\s+[-/\w$\"'%]"
_SEP = r"(?:&&|\|\||[;|\n\r`]|%0a|%0d)"                      # komut ayırıcılar (tek & ayrı ele alınır)

RAW_PATTERNS = {
    "sqli": {
        "strong": [
            r"union\s+(all\s+)?select",
            r"select\s+(\*|null|@@|count\s*\(|distinct\b|\d+\s*(,|--|#|from\b|\)))",
            r"\bfrom\s+\w+\s+where\s+\w+\s*(=|<|>|like\b|in\b)",
            r"sleep\s*\(", r"benchmark\s*\(", r"\bwaitfor\s+(delay|time)",
            # or/and + karşılaştırma: tırnak/parantez bağlamında ya da tautoloji (1=1, 'a'='a)
            r"['\")]\s*(or|and|\|\||&&)\s+\S+\s*(=|<>|!=|\blike\b)",
            r"\b(or|and|where|having|when)\s*['\"(]*\d+['\")]*\s*(=|<>|!=)\s*['\"(]*\d+",
            r"\b(or|and)\s+(true|false)\b", r"\b(or|and)\s+['\"]\w*['\"]\s*=\s*['\"]",
            r"\b\d{3,}\s*=\s*\d{3,}", r"\b(iif|elt|ifnull)\s*\(",
            # yorum işaretleri: yalnızca saldırı bağlamında
            r"['\")]\s*--|;\s*--|\d--|--\s*$|--\+|--\s*-|--%20", r"['\")\d]\s*/\*|/\*.*?\*/|/\*!",
            r"['\"]\s*#\s*$|['\"]#|['\"]\s*#\s*(\+|--|;)", r"['\"]\s*-\s*['\"]",
            r";\s*select\s+(\*|null|@@|\d|distinct\b|\w+\s*\(|\w+(\s*,\s*\w+)*\s+from\s+\w+)", r"count\s*\(\s*\*\s*\)", r"information_schema",
            r"xp_cmdshell|@@version|\bversion\s*\(\)", r"extractvalue|updatexml",
            r"\b(create|alter|truncate)\s+(table|database)\b", r"\bupdate\s+\w+\s+set\b", r"\bdrop\s+(table|database)\b"],
        "weak": [
            r"\bunion\b", r"\bselect\b", r"\bwhere\b", r"\bfrom\b", r"\binsert\b", r"\bdrop\b", r"\bupdate\b",
            r"\bdelete\b", r"\bgroup\s+by\b", r"\border\s+by\b", r"\bhaving\b", r"\blimit\s+\d",
            r"\b(char|concat|ascii|substring)\s*\(", r"\bexec\b", r"\binsert\s+into\b", r"\bdelete\s+from\b",
            r"\b(or|and)\s+\w+\s*(=|<|>)\s*\w+", r"\bwhere\s+\w+\s*(=|<|>)", r"\b(\d+)\s*=\s*\1\b",
            r"\d--|--", r"/\*", r"['\"]\s*#", r"['\"]\s*(or|and)\s*['\"]"],
    },
    "xss": {
        "strong": [
            r"<script", r"</script", r"\b(javascript|vbscript|livescript):\S",
            r"\bon(error|load|click|mouse\w+|focus|blur|key\w+|submit|change|toggle|start|begin|pointer\w+|animation\w*)\s*=",
            r"\b(alert|prompt|confirm)\s*\(\s*(['\"`/\d]|document|window|this|string)", r"<svg", r"<img", r"<iframe", r"<body",
            r"document\.(cookie|write|location)", r"\beval\s*\(",
            r"<(video|audio|math|details|marquee|style|link|object|embed|form|input|button|meta|base)\b"],
        "weak": [
            r"</?[a-z]+[^>]*>", r"\bon\w+\s*=", r"\b(src|href|style|datasrc)\s*=", r"<!--|-->", r"&lt;|&gt;",
            r"<!\[cdata\[", r"\b(javascript|vbscript):", r"\b(alert|prompt|confirm)\s*\(", r"\bexpression\s*\("],
    },
    "cmdi": {
        "strong": [
            rf"{_SEP}\s*{_CMD}\b", rf"{_SEP}\s*{_CMD_ARG}", rf"&\s*{_CMD}\s+[-/\w$\"'%]", rf"&\s*{_CMD_ARG}",
            r"`\s*" + _CMD + r"\b[^`]*`", r"\$\(\s*" + _CMD + r"\b", r"\$\(\(", r"\$\{?ifs\}?",
            r"\[\s*\d+\s*-(ne|eq|gt|lt)\s*\$", r"\bstr=\$",
            r"\bnetsh\b|\bnet\s+(user|localgroup)\b|\bnc\s+-\w",
            r"\b(cmd(\.exe)?\s*/c|powershell(\.exe)?\s+-|bash\s+-[ci]|sh\s+-c|perl\s+-e|python\d?\s+-c|ruby\s+-e)",
            r"/bin/|/usr/bin/|/sbin/", r"\bcat\s+/", 
            r"\bsystem\s*\(\s*['\"$]|\bpassthru\s*\(|\bshell_exec\s*\(|\bpopen\s*\(|\bproc_open",
            r"\{\s*" + _CMD + r"\s*,", r"/dev/tcp/|/dev/udp/", r"\bnc\s+-[el]", r"\|\s*(curl|wget)\s+\S*://",
            r"\bexec\s+(bash|sh)\b", r"\bIEX\s*\(|downloadstring\(", r"\bfind\s+\S+\s+-exec\b",
            rf"{_SEP}\s*(tee|w)\b", r"[a-z_]+=/[a-z0-9_./]+\$\{?PATH\}?", r"\bLD_PRELOAD\s*=|\bBASH_ENV\s*="],
        "weak": [
            r"\|", r"&&", r"\s&\s*\w|^&\s*\w", r"`[^`]+`", r"\$\(", r"\bif\s*\[", r"\buname\b",
            r"\b(dir|whoami|ping|wget|curl|netstat|ipconfig|ifconfig|systeminfo|tasklist|nslookup|telnet|netcat|echo|env|groups|last|hostname|uptime|top|pkill|ps|w|id|ls|pwd|kill|reg)\b",
            r"\b(chmod|chown|rm|mkdir|touch|kill|sleep)\s+[-/\w]", r"%0a|%0d|%09|%26|%7c|%3b|\\n|\\r|\\t",
            r"[\\][nrt][a-z]{2,}", r"^[;|]\s*[\\]+\s*$", r"\$0\b|\$\{0\}", r"\$\{[a-z_]+(:{1,2}-?\d+|%{1,2}/?\*?)\}",
            r"%(temp|systemroot|userprofile|appdata|computername|username)%", r">>?\s*/|2>&1|1>&2",
            r"[a-z]\\[a-z]\s|\{\s*\w+\s*;\s*\}", r"\bsource\s+/",
            r"\b[a-z]:\\|c:/", r"c:\\(windows|winnt|boot|inetpub|program files)|c:/(windows|winnt|boot)", r"\{[a-z0-9_./,-]+\}", r"[/\\]\?+[/\\]|\?{1,3}[a-z]", r"['\"][a-z]['\"][a-z]",
            r"<\(|\)\s*$|^\s*\(|2>&1|1>&2|>>?\s*/|\|\s*tee\b", r"\$\{[a-z_]+(:[:\d-]*)?(##|%%)?[^}]*\}",
            r"\bexec\s+\w|\beval\s+['\"]"],
    },
    "path": {
        "strong": [
            r"\.\./", r"\.\.\\", r"%2e%2e", r"\.\.;/", r"\.{3,}[/\\]", r"(0x2e){2}",
            r"%c0%(ae|af|2e|9v|qf)|%c1%(9c|1c|af|8s|pc)|%e0%80%(ae|af)|%f0%80%80%(ae|af)|%f8%80%80%80%(ae|af)|%fc%80%80%80%80%(ae|af)",
            r"%u(002e|2215|2216|ff0e|efc8|f025)", r"%25(2e|5c|2f)|%%32%65|%%35%63", r"\.%00|%00\."],
        "file": [r"etc[^\s]{0,14}?(passwd|shadow|hosts|issue)", r"etc[/\\]group", r"win\.ini|boot\.ini", r"/proc/self", r"windows.{0,14}system32|system32.{0,14}drivers|drivers.{0,14}etc", r"php://(filter|input)", r"expect://", r"phar://", r"zip://", r"glob://", r"compress\.(zlib|bzip2)://"],
        "weak": [r"(?<!\.)\.\.(?!\.)", r"%5c|%2f", r"0x2f|0x5c"],
    },
    "nosqli": {
        "strong": [
            r"\$(ne|eq|gt|gte|lt|lte|in|nin|or|and|not|nor|exists|regex|where|expr|elemmatch|mod|all|size|comment)\b",
            r"\[\$\w+\]", r"\{\s*[\"']?\$[a-z]\w*", r"[\"']\$[a-z]\w*[\"']\s*:", r"&exists|\bexists\"?\s*:",
            r"\|\|\s*['\"]?\w+['\"]?\s*==", r"&&\s*this\.", r";\s*return\b", r"\bdb\.\w+\.",
            r"\bsleep\s*\(\s*\d+\s*\)", r"\bdo\s*\{.*\}\s*while", r"/\.\*/"],
        "weak": [
            r"\breturn\s*\(?\s*(true|'a'|1)\b", r"\bthis\.\w+", r"\bnew(%20|\s)date\b", r"\bwhile\s*\(",
            r"\bundefined\b", r"\bemit\s*\(|mapreduce|\binsert\s*\(", r"\bpassword\s*:",
            r"\{\s*[\"']\w+[\"']\s*:\s*\{"],
    },
    "ssti": {
        "strong": [
            r"\{\{.*?\}\}", r"\{%.*?%\}", r"#\{.*?\}", r"\*\{.*?\}", r"<%.*?%>",
            r"\$\{\s*\d+\s*[*+\-/]\s*\d+\s*\}", r"\$\{[^}]*[(\[#@'\"]",
            r"__class__|__mro__|__subclasses__|__globals__|__import__|__builtins__|__init__",
            r"\bconfig\.items|\bself\._|_self\.env|registerundefinedfiltercallback|\bgetfilter\b",
            r"getclass|getruntime|freemarker|\bT\(java|#set\b|#foreach|#if\b|\bpopen\b|os\.system",
            r"request\.application|constructor\.constructor|\$eval|ng-app|ng-init|\$on\.constructor",
            r"\{php\}|\{/php\}|<\?php", r"file_get_contents|call_user_func|\bsystem\s*\(\s*['\"$]",
            r"\$velocity|<#\w+|</#", r"process\.mainmodule|child_process|execsync|readfilesync|\b_load\b|\brequire\s*\(",
            r"java\.(lang|io|nio|net|util)|processbuilder|getlocalhost|httpservlet|getheader", r"\$\{param\}|\{\$\w+\}",
            r"@\(\s*\d+\s*[*+\-/]\s*\d+\s*\)", r"\[\s*\d+\s*[*+\-/]\s*\d+\s*\]",
            r"\{\^\w+\}.*\{/\w+\}", r"\{\s*\d+\s*[*+\-/]\s*\d+\s*\}"],
        "weak": [r"\$\{.*?\}", r"\blipsum\b|\bcycler\b|\bjoiner\b|\bnamespace\b", r"\binclude\b",
                 r"^-\s*var\b|\bvar\s+\w+\s*=", r"<%=?|%>", r"\{\s*\w+\s*\|\s*\d+\s*[*+\-/]\s*\d+\s*\}",
                 r"\b\d+\s*[*+\-/]\s*\d+\b"],
    },
    "xxe": {
        "strong": [
            r"<\?xml", r"<!doctype", r"<!entity", r"<!element", r"<!attlist", r"\bsystem\s+[\"']", r"\bpublic\s+[\"']",
            r"file://", r"php://", r"expect://", r"netdoc:", r"xmlns", r"\bxinclude\b|xi:include", r"xlink:href",
            r"https?://[^\s\"']+\.dtd", r"\+adw|\+ad0|\+aci|\+afs|utf-7", r"<xml\b|</xml>",
            r"child::|\bxpath\b|/\*\[|//\*\[|\bcount\s*\(\s*/|string-length|\bname\s*\(\s*\)|\btext\s*\(\s*\)|\bnode\s*\(\s*\)"],
        "file": [r"/etc/(passwd|hosts|shadow)"],
        "weak": [r"&\w+;", r"%\w+;", r"<!\[cdata\[", r"\bencoding\s*=", r"ftp://", r"data://", r"jar:", r"/proc/|/dev/"],
    },
}

PATTERNS = {t: {tier: [re.compile(p, re.S | re.I) for p in lst] for tier, lst in d.items()}
            for t, d in RAW_PATTERNS.items()}


def _tiers(t, views, cmd_ctx):
    """(strong_sayısı, weak_sayısı, strong_listesi, weak_listesi). "file" desenleri (etc/passwd, win.ini, php:// ...)
    aynı girdide KOMUT kanıtı (cmdi strong) varsa weak sayılır: '; cat /etc/passwd' cmdi'dir, path-traversal değil."""
    d = PATTERNS[t]
    s, w = _hits(d["strong"], views), _hits(d["weak"], views)
    f = _hits(d.get("file", []), views)
    (w if (cmd_ctx or (t == "xxe" and not s)) else s).extend(f)   # xxe: XML/ENTITY kanıtı yoksa dosya adı tek başına yetmez
    return s, w
SCORE_COLS = [f"n_{t}" for t in PATTERNS]
RATIO_COLS = [f"r_{t}" for t in PATTERNS]


# ---------------------------------------------------------------------------------------------
# ÇÖZÜMLEME
# ---------------------------------------------------------------------------------------------
MAX_DEPTH = 5

_ZW = re.compile("[\u200b-\u200f\u2060\ufeff\u00ad\x00]")
_PCT_U = re.compile(r"%u([0-9a-f]{4})", re.I)
_BS_X = re.compile(r"\\x([0-9a-f]{2})", re.I)
_BS_U = re.compile(r"\\u([0-9a-f]{4})|\\u\{([0-9a-f]{1,6})\}", re.I)
_HEX_CHUNK = re.compile(r"(?:0x[0-9a-f]{2}){2,}", re.I)
_HEX_LIT = re.compile(r"0x((?:[0-9a-f]{2}){4,})", re.I)
_CHR_ONE = r"(?:\bn?char|\bchr|string\.fromcharcode)\s*\(\s*(?:0x[0-9a-f]+|\d+)(?:\s*,\s*(?:0x[0-9a-f]+|\d+))*\s*\)"
_CHR = re.compile(_CHR_ONE + r"(?:\s*(?:\+|\|\||&|\.)\s*" + _CHR_ONE + r")*", re.I)    # zincir: CHAR(39)+CHAR(32)+...
_UTF7 = re.compile(r"\+(A[A-Za-z0-9/+]{1,})-?")
_B64 = re.compile(r"(?<![A-Za-z0-9+/_-])([A-Za-z0-9+/_-]{6,}={1,2}|[A-Za-z0-9+/_-]{8,})(?![A-Za-z0-9+/_-])")
_HEXSTR = re.compile(r"(?<![0-9a-fA-F])((?=[0-9a-fA-F]*[a-fA-F])(?:[0-9a-fA-F]{2}){5,})(?![0-9a-fA-F])")
_MIME_WILD = re.compile(r"(?:\*|[a-z]+)/\*(?=[;,]|$)", re.I)         # */*  image/*  text/*;q=0.8
_SQL_CMT = re.compile(r"/\*!\d*(.*?)\*/|/\*.*?\*/", re.S)


def _texty(b, min_len=4):
    """Bayt dizisi okunabilir metin mi? (rastgele bayt çıkaran hash/token/kelimeleri reddeder)
    Kısa sonuçlarda (<12 karakter) yalnızca yazdırılabilir ASCII kabul edilir, bu yanlış çözümleme riskini düşürür."""
    try:
        t = b.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if len(t) < min_len or sum(c.isalnum() for c in t) < 2:
        return None
    if len(t) < 12:
        return t if all(0x20 <= ord(c) < 0x7F for c in t) else None
    ok = sum(1 for c in t if c.isprintable() or c in "\t\n\r")
    return t if ok / len(t) >= 0.95 else None


def _b64_token(tok):
    t = tok.replace("-", "+").replace("_", "/")
    core = t.rstrip("=")
    if len(core) % 4 == 1:
        return None
    try:
        raw = base64.b64decode(core + "=" * (-len(core) % 4), validate=True)
    except (binascii.Error, ValueError):
        return None
    return _texty(raw)


# Kısa (<24) base64 belirteçleri yalnızca kodlama bağlamında çözülür: payload başı, = : , ; " ' ( > ya da Basic/Bearer/base64/atob yanı.
# Düz yazı içindeki 8 harfli kelimelerin (ör. "Violante") tesadüfen base64 sayılıp bozulmasını engeller.
_B64_CTX = re.compile(r"(?:^|[=:,;\"'(>]|\b(?:basic|bearer|base64|atob|token|data)\s*[:=]?\s*)$", re.I)


def _b64_sub(m):
    tok = m.group(1)
    if len(tok) < 24 and not _B64_CTX.search(m.string[:m.start(1)]):
        return m.group(0)
    return _b64_token(tok) or m.group(0)


def _hex_token(tok):
    try:
        return _texty(bytes.fromhex(tok))
    except ValueError:
        return None


def _utf7_seg(m):
    seg = m.group(1)
    try:
        t = base64.b64decode(seg + "=" * (-len(seg) % 4), validate=True).decode("utf-16-be")
    except (binascii.Error, ValueError, UnicodeDecodeError):
        return m.group(0)
    return t if t and all(0x20 <= ord(c) < 0x7F for c in t) else m.group(0)


def _chr_call(m):
    try:
        codes = [int(x, 16) if x.lower().startswith("0x") else int(x) for x in re.findall(r"0x[0-9a-f]+|\d+", m.group(0), re.I)]
        return "".join(chr(c) for c in codes if 0 < c < 0x110000)
    except (ValueError, OverflowError):
        return m.group(0)


def _hex_chunks(m):
    return "".join(chr(int(h, 16)) for h in re.findall(r"0x([0-9a-f]{2})", m.group(0), re.I))


def _hex_lit(m):
    t = _hex_token(m.group(1))
    return t if t is not None else m.group(0)


def _decode_layers(payload):
    """(çözülmüş metin, uygulanan adım adları, katman sayısı)"""
    s, steps, layers = payload, [], 0
    for _ in range(MAX_DEPTH):
        before = s
        steps_this_iter = set()
        for name, fn in (
            ("unicode", lambda x: _ZW.sub("", unicodedata.normalize("NFKC", x))),
            ("percent", lambda x: unquote(x, errors="replace")),
            ("%u", lambda x: _PCT_U.sub(lambda m: chr(int(m.group(1), 16)), x)),
            ("html", html.unescape),
            ("\\x/\\u", lambda x: _BS_U.sub(lambda m: chr(int(m.group(1) or m.group(2), 16)), _BS_X.sub(lambda m: chr(int(m.group(1), 16)), x))),
            ("0x-hex", lambda x: _HEX_LIT.sub(_hex_lit, _HEX_CHUNK.sub(_hex_chunks, x))),
            ("char()", lambda x: _CHR.sub(_chr_call, x)),
            ("utf-7", lambda x: _UTF7.sub(_utf7_seg, x)),
            ("base64", lambda x: _B64.sub(_b64_sub, x)),
            ("hex", lambda x: _HEXSTR.sub(lambda m: _hex_token(m.group(1)) or m.group(0), x)),
        ):
            new = fn(s)
            if new != s:
                s = new
                steps_this_iter.add(name)
                if name not in steps:
                    steps.append(name)
        if s == before:
            break
        if steps_this_iter - {"unicode"}:
            layers += 1
    return s, tuple(steps), layers


@lru_cache(maxsize=300000)
def analyze(payload):
    """Desen eşleştirme ve özellikler için çözümlenmiş görünümler.
    döner: (views, dec, steps, layers)   views: aranacak metinler (küçük harf, tekrarsız)
                                          dec: sayısal özellikler için tek çözülmüş metin"""
    fin, steps, layers = _decode_layers(payload)
    if _MIME_WILD.search(fin) and "mime-joker" not in steps:
        steps = steps + ("mime-joker",)      # */*  image/* gibi MIME jokerleri "mime" olarak normalize edildi
    norm = lambda x: _MIME_WILD.sub("mime", x.lower())
    fin_plus = fin.replace("+", " ")
    cands = [norm(payload), norm(fin), norm(fin_plus)]
    stripped = _SQL_CMT.sub(lambda m: " " + (m.group(1) or "") + " ", cands[-1])
    cands.append(stripped)
    views = tuple(dict.fromkeys(cands))
    return views, cands[2], steps, layers


def decode(s):
    """Çözülmüş metin (küçük harf, '+' -> boşluk)."""
    return analyze(s)[1]


def decode_info(s):
    """(çözülmüş metin, uygulanan çözümleme adımları) - ekranda göstermek için."""
    a = analyze(s)
    return a[1], a[2]


def max_run(s, ch):
    runs = re.findall(re.escape(ch) + "+", s)
    return max((len(r) for r in runs), default=0)


def _hits(patterns, views):
    return [p.pattern for p in patterns if any(p.search(v) for v in views)]


def score(n_strong, n_weak):
    return n_strong + WEAK_UNIT * n_weak ** 2


def explain(payload):
    """Her türde hangi strong/weak desenlerin eşleştiğini ve skoru döndürür."""
    views = analyze(payload)[0]
    ctx = bool(_hits(PATTERNS["cmdi"]["strong"], views))
    out = {}
    for t in PATTERNS:
        s, w = _tiers(t, views, ctx and t != "cmdi")
        out[t] = {"strong": s, "weak": w, "score": score(len(s), len(w))}
    return out


FOCUS_LEN, FOCUS_STEP = 48, 16     # odak penceresi: uzun girdilerde yapısal özellikler EN ŞÜPHELİ 48 karakterden hesaplanır


def focus_text(dec):
    """Kısa metinde metnin kendisi. Uzun metinde (>72 karakter) desen kanıtı en yüksek 96 karakterlik pencere.
    Böylece saldırının önüne/arkasına eklenen zararsız dolgu özellikleri 'seyreltmez' (uzunluk saldırıyı gizleyemez)."""
    n = len(dec)
    if n <= FOCUS_LEN * 1.5:
        return dec
    starts = list(range(0, n - FOCUS_LEN, FOCUS_STEP)) + [n - FOCUS_LEN]
    best, best_s = dec[:FOCUS_LEN], 0.0
    for i in starts:
        w = dec[i:i + FOCUS_LEN]
        ctx = bool(_hits(PATTERNS["cmdi"]["strong"], (w,)))
        sc = sum(score(*map(len, _tiers(t, (w,), ctx and t != "cmdi"))) for t in PATTERNS)
        if sc > best_s:
            best, best_s = w, sc
    return best


_NONWORD = re.compile(r"[^\w\s]|_", re.UNICODE)     # ç, ş, é, ñ gibi harfler özel karakter SAYILMAZ
_WORD = re.compile(r"[^\W\d_]{2,}", re.UNICODE)     # en az 2 harfli kelimeler


def _entropy(s):
    c = Counter(s)
    n = len(s) or 1
    return -sum(v / n * math.log2(v / n) for v in c.values())


# Token sınıfları: W kelime, N sayı, Q tırnak, O işleç, B parantez/köşeli/küme, P noktalama, S boşluk
_TOK = re.compile(r"(?P<W>[^\W\d_]+)|(?P<N>\d+)|(?P<Q>['\"`])|(?P<O>[=<>!+\-*/%^&|~])"
                  r"|(?P<B>[()\[\]{}])|(?P<P>[;,:.?@#$\\])|(?P<S>\s+)")
_TCLS = "WNQOBPS"
_TBIG = [a + b for a in _TCLS for b in _TCLS]          # 49 bigram


def _tok_bigrams(s):
    """Metni token sınıfı dizisine çevirip bigram oranlarını verir (regex'ten bağımsız YAPISAL imza)."""
    seq = [m.lastgroup for m in _TOK.finditer(s)]
    c = Counter(a + b for a, b in zip(seq, seq[1:]))
    n = max(len(seq) - 1, 1)
    return [c.get(b, 0) / n for b in _TBIG]


def _case_flips(s):
    """Harf büyük/küçük geçiş sayısı (sElEcT gibi karışık yazım). HAM metinden hesaplanır; analyze() küçük harfe çevirir."""
    return sum(a.islower() != b.islower() for a, b in zip(s, s[1:]) if a.isalpha() and b.isalpha())


def features(df):
    an = df["payload"].apply(analyze)
    dec_full = an.apply(lambda a: a[1])
    dec = dec_full.apply(focus_text)                        # yapısal özellikler odak penceresinden
    views = an.apply(lambda a: a[0])
    raw = df["payload"].str.lower()
    out = pd.DataFrame(index=df.index)
    # (ham "len" kaldırıldı: model "uzun = saldırı" kısayolunu öğreniyordu)
    flen = dec.str.len().clip(lower=1)
    out["n_special"] = dec.apply(lambda x: len(_NONWORD.findall(x)))
    out["special_ratio"] = (out["n_special"] / flen).round(4)
    out["n_digits"] = dec.apply(lambda x: sum(c.isdigit() for c in x))
    out["n_words"] = dec.apply(lambda x: len(_WORD.findall(x)))
    out["alpha_ratio"] = (dec.apply(lambda x: sum(c.isalpha() for c in x)) / flen).round(4)
    out["n_spaces"] = dec.str.count(r"\s")
    out["n_encoded"] = raw.str.count(r"%[0-9a-f]{2}")
    out["n_layers"] = an.apply(lambda a: a[3])
    out["n_pct_u"] = raw.str.count(r"%u[0-9a-f]{4}")
    out["n_overlong"] = raw.str.count(r"%c0|%c1|%e0%80|%f0%80|%f8|%fc")
    out["n_brace"] = dec.str.count(r"[{}]")
    out["n_dollar"] = dec.str.count(r"\$")
    out["n_angle"] = dec.str.count(r"[<>]")
    out["n_quote"] = dec.str.count(r"['\"]")
    out["n_dot"] = dec.str.count(r"\.")
    # Sembol kimliği: hangi özel karakter? (tek karakterli girdilerde ',' ile '!' ayırt edilebilsin; ';' cmdi/sqli, '/' '\\' path, '=' sqli ...)
    out["n_semicolon"] = dec.str.count(";")
    out["n_equals"] = dec.str.count("=")
    out["n_comma"] = dec.str.count(",")
    out["n_slash"] = dec.str.count("/")
    out["n_backslash"] = dec.str.count(r"\\")
    out["n_pipe_amp"] = dec.str.count(r"[|&]")
    out["n_paren"] = dec.str.count(r"[()]")
    out["n_hash"] = dec.str.count("#")
    # Kalan noktalama sembollerinin kimliği: aksi halde "-2" (sqli) ile "?0" / "!1" / "#1" (norm) modele AYNI vektör görünür
    out["n_dash"] = dec.str.count("-")
    out["n_question"] = dec.str.count(r"\?")
    out["n_excl"] = dec.str.count("!")
    out["n_at"] = dec.str.count("@")
    out["n_percent"] = dec.str.count("%")
    out["n_plus"] = raw.str.count(r"\+")
    out["n_star"] = dec.str.count(r"\*")
    out["n_colon"] = dec.str.count(":")
    out["n_bracket"] = dec.str.count(r"[\[\]]")
    out["n_tilde_caret"] = dec.str.count(r"[~^]")
    out["max_dot_run"] = dec.apply(lambda x: max_run(x, "."))
    out["n_unique_chars"] = dec.apply(lambda x: len(set(x)))
    # --- Regex'ten bağımsız yapısal özellikler (v7) ---
    full = df["payload"]
    out["entropy"] = dec.apply(_entropy).round(3)
    out["quote_odd"] = dec.apply(lambda x: (x.count("'") % 2) | ((x.count('"') % 2) << 1))
    out["paren_diff"] = dec.apply(lambda x: x.count("(") - x.count(")"))
    out["case_flips"] = full.apply(_case_flips)
    out["upper_ratio"] = (full.str.count(r"[A-Z]") / full.str.len().clip(lower=1)).round(4)
    tb = pd.DataFrame(dec.apply(_tok_bigrams).tolist(), columns=[f"tb_{b}" for b in _TBIG], index=df.index).round(4)
    out = pd.concat([out, tb], axis=1)
    ln = flen                                              # yoğunluk (skor/uzunluk) odak penceresine göre
    ctx = [bool(_hits(PATTERNS["cmdi"]["strong"], v)) for v in views]
    for t in PATTERNS:
        sc = []
        for v, c in zip(views, ctx):
            st, wk = _tiers(t, v, c and t != "cmdi")
            sc.append(score(len(st), len(wk)))
        out[f"n_{t}"] = pd.Series(sc, index=df.index).clip(upper=6).round(2)   # tek bir regex'in puanı modeli domine etmesin
        # (r_* yoğunluk sütunları kaldırıldı: n_* ile gereksiz tekrar + uzunluğa bağımlı)
    return out