"""
rules.py - model gerektirmeyen, kural tabanlı tespitler.
check(text, where) -> [(etiket, güven), ...]   (where: path|query|header|cookie|body)
Etiketler: ssrf, ldapi, proto-pollution, crlf
"""
import ipaddress
import re
from urllib.parse import unquote, urlsplit

RULE_LABELS = ("ssrf", "ldapi", "proto-pollution", "crlf")


def _decode(t: str) -> str:
    for _ in range(3):  # çift/üçlü URL kodlamayı aç
        u = unquote(t)
        if u == t:
            break
        t = u
    return t


# ---------------- Prototype pollution ----------------
_PROTO = re.compile(r"__proto__|\bconstructor\s*(?:\.|\[\s*[\"']?)\s*prototype\b", re.I)


def _proto(t):
    low = t.lower()
    if ("proto" in low or "constructor" in low) and _PROTO.search(t):
        return [("proto-pollution", 0.9)]
    return []


# ---------------- CRLF / header injection ----------------
_CRLF_HDR = re.compile(r"[\r\n][ \t]*(?:set-cookie|location|content-(?:type|length|disposition)|transfer-encoding|refresh|x-[\w-]+|access-control-[\w-]+|bcc|cc|to|from|subject|mime-version|host)[ \t]*:", re.I)
_CRLF_BODY = re.compile(r"[\r\n][ \t]*(?:set-cookie|location|content-length|transfer-encoding)[ \t]*:", re.I)
_CRLF_RESP = re.compile(r"[\r\n][ \t]*HTTP/\d(?:\.\d)?[ \t]+\d{3}", re.I)


def _crlf(t, where):
    if "\r" not in t and "\n" not in t:
        return []
    if where in ("body", "ws"):  # çok satırlı metin alanları normal; yalnızca belirgin yanıt bölme kalıpları
        return [("crlf", 0.85)] if (_CRLF_BODY.search(t) or _CRLF_RESP.search(t)) else []
    if _CRLF_HDR.search(t) or _CRLF_RESP.search(t):
        return [("crlf", 0.95)]
    return [("crlf", 0.6)]  # path/query/header değerinde çıplak CR/LF olmamalı


# ---------------- LDAP injection ----------------
_LD_STRONG = [re.compile(p, re.I) for p in (
    r"\)\s*\(\s*[|&!]",                              # )(|  )(&  )(!
    r"\*\s*\)\s*\(",                                 # *)(
    r"\(\s*[|&!]\s*\(\s*[a-z][\w.\-]*\s*[=~<>]",     # (|(uid=  (&(cn=
    r"\)\s*\(\s*[a-z][\w.\-]*\s*=",                  # )(uid=
)]
_LD_WEAK = re.compile(r"\b(?:uid|cn|objectclass|objectcategory|samaccountname|userpassword|memberof|givenname|sn)\s*=\s*\*", re.I)


def _ldap(t):
    if ")" not in t and "*" not in t:
        return []
    n = sum(1 for r in _LD_STRONG if r.search(t))
    w = bool(_LD_WEAK.search(t))
    if n:
        return [("ldapi", min(0.95, 0.7 + 0.1 * (n - 1) + (0.1 if w else 0)))]
    if w and "(" in t:
        return [("ldapi", 0.55)]
    return []


# ---------------- SSRF ----------------
_URL = re.compile(r"[a-z][a-z0-9+.\-]{1,15}://[^\s\"'<>\\]+", re.I)
_BARE = re.compile(r"^(\[[0-9a-f:.]+\]|\d{1,3}(?:\.\d{1,3}){3}|localhost)(?::\d{1,5})?([/?#]\S*)?$", re.I)
_BAD_SCHEMES = {"gopher": 0.9, "dict": 0.9, "tftp": 0.9, "jar": 0.9, "netdoc": 0.9,
                "ldap": 0.9, "ldaps": 0.9, "smb": 0.8, "ftp": 0.7, "sftp": 0.7}
_NET = {"http", "https", "ftp", "sftp", "gopher", "dict", "ldap", "ldaps", "tftp", "smb", "ws", "wss",
        "jar", "netdoc", "rtsp", "redis", "mysql", "telnet"}  # php://, file:// gibi şemalarda 'host' anlamsızdır
_META = {"169.254.169.254", "169.254.170.2", "100.100.100.200", "fd00:ec2::254"}
_META_HOSTS = {"metadata.google.internal", "instance-data"}
_LOCAL_SUFFIX = (".localhost", ".local", ".internal", ".intranet", ".lan", ".home.arpa", ".svc")
_PROBE = ("nip.io", "xip.io", "sslip.io", "localtest.me", "lvh.me", "vcap.me", "burpcollaborator.net",
          "oastify.com", "interact.sh", "dnslog.cn", "ceye.io", "oast.pro", "oast.live", "oast.site",
          "oast.online", "oast.fun", "oast.me")
_CGNAT = ipaddress.ip_network("100.64.0.0/10")


def _num(p):
    try:
        if p.lower().startswith("0x"):
            return int(p, 16)
        if len(p) > 1 and p.startswith("0"):
            return int(p, 8)
        return int(p, 10)
    except ValueError:
        return None


def _to_ip(host):
    """127.0.0.1, 2130706433, 0x7f.1, 0177.0.0.1, [::ffff:127.0.0.1] ... -> IP nesnesi (değilse None)"""
    h = host.strip("[]").lower().rstrip(".")
    try:
        return ipaddress.ip_address(h)
    except ValueError:
        pass
    parts = h.split(".")
    if not 1 <= len(parts) <= 4:
        return None
    nums = [_num(p) for p in parts]
    if any(n is None for n in nums):
        return None
    *head, last = nums
    if any(n > 255 for n in head) or last >= 256 ** (4 - len(head)):
        return None
    val = last
    for i, n in enumerate(head):
        val += n << (8 * (3 - i))
    return ipaddress.IPv4Address(val)


def _host_score(host):
    h = host.lower().rstrip(".")
    ip = _to_ip(h)
    if ip is not None:
        ip = getattr(ip, "ipv4_mapped", None) or ip
        if str(ip) in _META:
            return 0.98
        if ip.is_loopback or ip.is_private or ip.is_link_local or ip.is_unspecified or ip in _CGNAT:
            return 0.9
        return 0.0
    if h in _META_HOSTS:
        return 0.98
    if h == "localhost" or h.endswith(_LOCAL_SUFFIX):
        return 0.9
    if any(h == p or h.endswith("." + p) for p in _PROBE):
        return 0.85
    if "." not in h:
        return 0.6  # tek etiketli ad: redis, db, metadata ... (iç servis adları)
    return 0.0


def _ssrf(t, where):
    if where in ("header", "cookie"):  # Referer/Origin gibi alanlarda localhost normaldir -> yanlış pozitif
        return []
    best, found = 0.0, 0
    for m in _URL.finditer(t):
        if found >= 5:
            break
        found += 1
        u = m.group(0)
        scheme = u.split(":", 1)[0].lower()
        best = max(best, _BAD_SCHEMES.get(scheme, 0.0))
        if scheme not in _NET:
            continue
        try:
            host = urlsplit(u).hostname
        except ValueError:
            host = None
        if host:
            best = max(best, _host_score(host))
    if not found:  # şemasız: 127.0.0.1:8080, localhost/admin, 169.254.169.254/latest ...
        s = t.strip()
        m = _BARE.match(s)
        if m:
            host = m.group(1).strip("[]")
            sc = _host_score(host)
            if s != m.group(1):
                best = sc * 0.9
            elif host in _META:
                best = 0.9
    return [("ssrf", round(best, 2))] if best else []


def check(text: str, where: str = ""):
    if not text or len(text) < 3:
        return []
    t = _decode(text)
    best = {}
    for lb, cf in (_proto(t) + _crlf(t, where) + _ldap(t) + _ssrf(t, where)):
        if cf > best.get(lb, 0):
            best[lb] = cf
    return list(best.items())