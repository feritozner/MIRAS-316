"""
generate_synthetic_norm.py
Saldırı gibi görünebilen ama NORMAL olan girdileri üretir. Modelin "özel karakter / anahtar kelime = saldırı"
kısayolunu öğrenmesini engellemek için gerçek veride az bulunan normal biçimleri ekler:
  anahtar kelimeli arama sorguları, matematik, noktalama, markdown/kod, JSON, query string,
  URL/yol/e-posta/tarih/telefon/kimlik, aksanlı isimler, | & ... gibi işaretler.
Çıktı: Synthetic_Norm_Dataset.csv  (ham dosya formatı: payload,length,attack_type,label)

Dengeyi korumak için toplam üretim sınırlıdır (MAX_TOTAL); gerçek veriyi bastırmaz.
NOT: Bu veri SENTETİKTİR (şablonlardan türetildi). Raporda mutlaka belirt.
kontrol_listeleri.py'deki test örnekleri üretilen veriden otomatik çıkarılır (sızıntı olmaz).
"""
import base64
import html as _html
import random
from pathlib import Path
from urllib.parse import quote
from paths import SENTETIK

try:
    base = Path(__file__).resolve().parent
except NameError:
    base = Path(".")

random.seed(42)
MAX_TOTAL = 4300

# ---------------------------------------------------------------- 1) Anahtar kelimeli kısa/uzun normal metinler
SHORT = [
    "select your country", "select a size", "please select an option", "select all", "select language",
    "select date", "select seat", "select payment method", "select a store", "select the color",
    "select delivery time", "select",
    "where is my order", "where to buy", "where can i find it", "where are you located",
    "where is the nearest store", "where do you ship", "where",
    "from madrid to barcelona", "made from cotton", "from 10 to 20 euros", "flights from istanbul",
    "tickets from 5 euros", "a gift from me", "from",
    "union station", "european union", "credit union", "trade union", "union square hotel", "western union",
    "drop shadow effect", "drop off point", "a drop of water", "drop me a message", "price drop alert",
    "insert coin", "insert card", "please insert disc", "insert image",
    "update profile", "update my address", "software update", "latest update", "update payment method",
    "delete account", "delete message", "delete photo", "delete cookies", "delete history",
    "order by price", "order by date", "order by name", "group by category", "group by month",
    "having fun", "having dinner tonight", "having trouble logging in",
    "limit 10 per customer", "limit 5 results", "exec summary", "exec team",
    "echo chamber", "ping pong table", "hair curl cream", "sleep well tonight", "touch screen monitor",
    "kill switch", "dir general de trafico", "dir comercial", "undefined", "password: required",
    "return true to continue", "return 1 item", "new date picker", "include tax", "include gift wrap",
    "var x = 5", "namespace", "operating system (os)", "expression of interest", "alert me when available",
    "confirm (yes/no)", "prompt delivery", "javascript: the good parts", "python - a tutorial",
]
LONG = [
    "please select your country from the list below", "select a store from the list",
    "where can i update my address from my phone", "select where to deliver from the saved addresses",
    "delete items from cart", "update from the previous version", "select all items from the order",
    "drop items from the list where you want", "select the date from the calendar",
    "where is the union station from here", "select a seat where you want to sit",
    "insert the card where the arrow points", "update my profile from the account page",
    "order by price from low to high", "group by category and order by date",
    "select your size and update the cart", "delete the old address and select a new one",
    "tickets from madrid where is the departure gate", "select the payment method from the options",
    "i am having trouble where to select the delivery from", "select a language from the menu where available",
    "i would like to select a room where i can work from home", "please delete the old one and update my account",
]

WORDS = ["apple", "table", "garden", "music", "coffee", "london", "market", "river", "holiday", "summer",
         "winter", "school", "book", "movie", "green", "happy", "quick", "family", "friend", "dinner",
         "flight", "hotel", "ticket", "shoes", "jacket", "phone", "laptop", "camera", "bread", "water",
         "casa", "mesa", "libro", "playa", "ciudad", "verano", "amigo", "trabajo", "cocina", "viaje",
         "okul", "deniz", "kitap", "bahçe", "çay", "güneş"]
CITIES = ["madrid", "barcelona", "valencia", "sevilla", "istanbul", "london", "paris", "berlin", "roma", "lisboa"]
NUMS = ["1", "2", "3", "5", "7", "10", "12", "25", "42", "100", "250", "2024"]
NAMES = ["José Pérez", "María Núñez", "Noé", "Lía", "Ñandú", "Çiçek", "İstanbul", "Şişli", "Müller", "Zoë",
         "Ángel", "Iñaki", "Nuño", "Gülşen", "Ömer", "Işık", "Cañete", "Peña", "Françoise", "Søren", "Björk"]


def w():
    return random.choice(WORDS)


def n():
    return random.choice(NUMS)


def hexs(k):
    return "".join(random.choice("0123456789abcdef") for _ in range(k))


# ---------------------------------------------------------------- 2) Kategori üreticileri
def g_keywords():
    base_text = random.choice(SHORT + LONG)
    r = random.random()
    if r < 0.30:
        return base_text
    if r < 0.45:
        return base_text.capitalize()
    if r < 0.55:
        return base_text.upper()
    x = random.choice(CITIES + WORDS + NUMS)
    return f"{base_text} {x}" if r < 0.8 else f"{x} {base_text}"


def g_math():
    a, b, c = random.randint(1, 99), random.randint(1, 99), random.randint(1, 20)
    v = random.choice("xyzabnk")
    return random.choice([
        f"{a}+{b}={a + b}", f"{a}*{b}={a * b}", f"{a}-{b}={a - b}", f"{a} + {b} = {a + b}", f"{a}/{c}",
        f"{v} = {a}", f"{v} = {a} and {v}2 = {b}", f"{a} < {b} and {b} < {a + b}", f"{a} > {b}", f"{a} <= {b}",
        f"{v}+{c}={a}", f"({v}+{c})^2", f"f({v}) = {c}{v} + {b}", f"{a} x {b} = {a * b}",
        f"{v} = {a} or {v} = {b}", f"if {v} > {c} then {v} = {b}", f"{a}% of {b}", f"{a}={a} is trivially true",
        f"solve for {v}: {c}{v} = {b}", f"{a} * {b}", f"{a}^2 + {b}^2 = {c}^2",
    ])


def g_prose():
    greet = random.choice(["Hello", "Hi", "Hey", "Good morning", "Hola", "Buenos días", "Thanks", "Well", "Sure", "Ok"])
    clause = random.choice(["how are you", "see you later", "thanks for your help", "call me tomorrow",
                            "it's fine", "don't worry", "what time is it", "i agree", "that works for me",
                            "let me know", "talk soon", "i'll be there"])
    sep = random.choice([";", ",", " --", " -", "...", ":", " /", " -- ", "!", " &"])
    end = random.choice(["?", "!", ".", ""])
    return random.choice([
        f"{greet}{sep} {clause}{end}", f"{greet}{sep} {clause}{random.choice(['?', '.'])}",
        f"{clause.capitalize()}{sep} {w()}{end}", f"{w()}{sep} {w()}{sep} {w()}",
        f"Call me at {n()}{n()}-{random.randint(1000, 9999)} -- thanks", f"Don't worry -- it's {w()}",
        f"{w().capitalize()}... maybe.", f"Yes; no; maybe", f"{w()} (again)!", f"[draft] {w()}", f"see note [{n()}]",
        f"wait.. {w()}", f"{w()} -- {w()}", f"'{w()}' and '{w()}'", f"\"{w()}\" and \"{w()}\"",
        f"She said: \"{w()}\"", f"it's a {w()} day", f"O'Neil's {w()}", f"{w()}; {w()}",
    ])


def g_symbols():
    a, b = w(), w()
    return random.choice([
        f"{a} | {b}", f"{a} & {b}", f"{a.capitalize()} & {b.capitalize()}", f"{a}/{b}", f"{a} or {b}", f"{a} and {b}",
        f"{a}...", f"{a}.. {b}", f"{a} * {b}", f"use * for {a}", f"{a} + {b}", f"{a} > {b}", f"{a} < {b}", f"<3 {a}",
        f"{n()} * {n()}", f"{a} && {b}" if random.random() < 0.15 else f"{a} | {b} | {w()}", f"Q&A {a}", f"AT&T {a}",
        f"#{n()} {a}", f"I love #{a}", f"order #{random.randint(1000, 99999)}", f"{a}@{b}.com", f"${random.randint(1, 99)}.{random.randint(10, 99)}",
        f"{n()}% off", f"{a} (~{n()})", f"{a}: {b}", f"{a} - {b}", f"{a}_{b}", f"{a}-{b}", f"{a}.{b}",
    ])


def g_code():
    a, b = w(), w()
    return random.choice([
        f"**{a}**", f"`{a}`", f"# {a}", f"## {a} {b}", f"- {a}", f"* {a}", f"> {a}", f"`{a}` and `{b}`",
        f"print('{a}')", f"print(\"{a}\")", f"console.log('{a}')", f"for i in range({n()}):", f"if x > {n()}:",
        f"x = [{n()}, {n()}, {n()}]", f"def {a}():", f"return {a}", f"{a} = {n()}", f"{a} == {b}", f"{a}++", f"i += {n()}",
        f"[{a}]({b}.com)", f"{{{a}}}", f"({a}, {b})", f"[{a}, {b}]", f"<{a}>", f"a < b", f"b > a",
    ])


def g_json():
    a, b = w(), w()
    return random.choice([
        f'{{"name": "{a}", "age": {n()}}}', f'{{"id": {n()}, "ok": true}}', f'["{a}", "{b}"]',
        f'{{"{a}": "{b}"}}', f'{{"title": "{a} {b}", "price": {n()}.{n()}}}', f"{{'{a}': {n()}}}",
        f'{{"user": "{a}", "tags": ["{b}", "{w()}"]}}', f'{{"data": {{"id": {n()}}}}}',
    ])


def g_query():
    a, b = w(), w()
    return random.choice([
        f"a={n()}&b={n()}", f"q={a}&lang=es", f"page={n()}&sort=asc", f"id={n()}", f"user={a}&ok=1", f"{a}={b}",
        f"key={a}", f"width={n()}&height={n()}", f"name = {a}", f"color: {a}", f"font-size: {n()}px",
        f"{a}={n()}&{b}={n()}&c={n()}", f"?{a}={b}", f"cat={a}&p={n()}",
    ])


def g_url_path():
    a, b = w(), w()
    return random.choice([
        f"https://{a}.com/{b}?id={n()}", f"https://{a}.com/{b}?a={n()}&c={n()}", f"www.{a}.com", f"{a}.com/{b}",
        f"C:\\Users\\{random.choice(['Ana', 'Mert', 'Luis'])}\\{a}.txt", f"D:\\Documents\\{a}.docx",
        f"C:\\Program Files\\{a}\\{b}.exe", f"/home/{a}/{b}.pdf", f"/usr/local/{a}", f"{a}/{b}.md", f"{a}.png",
        f"{a}_{b}-v{n()}.txt", f"mailto:{a}@{b}.com", f"tel:+34{random.randint(600000000, 699999999)}",
        f"ftp.{a}.org", f"./{a}/{b}", f"~/{a}", f"{a}/{b}/{w()}",
    ])


def g_ids():
    a = w()
    r = random.randint(0, 9)
    if r == 0:
        return hexs(32)
    if r == 1:
        return hexs(40)
    if r == 2:
        return f"{hexs(8)}-{hexs(4)}-{hexs(4)}-{hexs(4)}-{hexs(12)}"
    if r == 3:
        return f"ID: {random.randint(10000, 99999)}-{random.choice(['AB', 'XZ', 'QK'])}"
    if r == 4:
        return f"{random.randint(1, 28):02d}/{random.randint(1, 12):02d}/{random.randint(2018, 2026)}"
    if r == 5:
        return f"{random.randint(2018, 2026)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}"
    if r == 6:
        return f"+34 {random.randint(600, 699)} {random.randint(100, 999)} {random.randint(100, 999)}"
    if r == 7:
        return f"({random.randint(200, 999)}) {random.randint(100, 999)}-{random.randint(1000, 9999)}"
    if r == 8:
        return f"{random.randint(1, 12)}:{random.randint(10, 59)} {random.choice(['AM', 'PM'])}"
    return f"{a.capitalize()} {random.randint(1, 120)}, {random.randint(1, 9)}º {random.choice('ABCD')}"


def g_names():
    r = random.random()
    nm = random.choice(NAMES)
    if r < 0.4:
        return nm
    if r < 0.6:
        return f"¿{random.choice(['Cómo estás', 'Qué tal', 'Dónde está', 'Cuánto cuesta'])}?"
    if r < 0.8:
        return f"{nm} {random.choice(['Mahallesi', 'Sokak', 'Calle', 'Avenida', 'GmbH', 'S.L.'])} {n()}"
    return f"Calle {nm.split()[0]}, {n()} - {random.randint(1, 9)}º {random.choice('ABCD')}"



def g_short():
    """Çok kısa (2-8 karakter) ama normal girdiler: modelin kısa+özel karakter = saldırı kısayolunu kırar."""
    L = random.choice("abcdefghkmnpqrstuvwxyz")
    M = random.choice("abcdefghkmnpqrstuvwxyz")
    a, b = random.randint(1, 20), random.randint(1, 9)
    word = random.choice(["foo", "bar", "baz", "var", "main", "code", "text", "item", "name", "value", "data", "temp"])
    return random.choice([
        f"{L} | {M}", f"{L}|{M}", f"{L} & {M}", f"yes | no", f"{word} | {L}",
        f"{L}/{M}", "w/o", "a/c", "b/w", "c/o", "i/o", "y/n", "r/w", f"{word}/{L}",
        f"`{L}`", f"`{word}`", f"`{L}{b}`", f"`{word}()`",
        random.choice(["<3", "</3", ":)", ":-)", ":(", ";)", ":D", "xD", "^_^", "->", "=>", "<-", "<>", "<=", ">="]),
        f"{L}<{M}", f"{L}>{M}", f"{a}<{a + b}", f"{a + b}>{a}",
        f"{a + b}-{b}={a}", f"{a}+{b}={a + b}", f"{a}*{b}={a * b}", f"{a}/{b}", f"{a}^{b}", f"{a}-{b}",
        f"{L}={M}", f"{L}={b}", f"{a}={a} ok", f"{a}={a} is true", f"{a}={a}.",
        f"{word}.", f"{word}!", f"{word}?", f"({L})", f"[{L}]", f"{{{L}}}", f"#{b}", f"@{word}", f"{L}.{M}.",
    ])


OPENERS = ["Welcome; ", "Hello, ", "Please ", "Today ", "First, ", "Note: ", "Hey, ", "Well, ", "", "", "", "Remember to ",
           "Don't forget to ", "Ok so ", "Honestly, ", "Hola, ", "By the way, "]
KW_CLAUSES = [
    "select your {x}", "select the {x} you like", "select one of the {x}s", "select an {x} from the menu",
    "where did you learn {x}", "where can i find {x}", "tell me where the {x} is", "where the {x} lives",
    "from your perspective", "from here to {city}", "made from {x}", "a letter from {city}", "from {city} to {city2}",
    "union of all {x}s", "union all of these {x}s", "the union members", "european union rules",
    "update your {x}", "update the {x} soon", "delete the old {x}", "delete all {x}s from the list",
    "drop the {x}", "drop by {city}", "insert the {x} here", "insert a {x} where it fits",
    "order by {x}", "group by {x}", "having a great {x}", "having {x} for dinner", "limit of {n} {x}s",
    "exec summary of the {x}", "return the {x} to the store", "include the {x} in the box",
]
FILLERS = ["this is incredible", "thanks for asking", "it was a long day", "i love this {x}", "that makes sense",
           "good luck", "see you soon", "what a {adj} {x}", "no worries", "i did not expect that", "that is so {adj}",
           "damn that was {adj}", "this shit is {adj}", "please let me know", "it works for me", "wow"]
NOUNS = ["seat", "answer", "room", "color", "size", "item", "ticket", "plan", "story", "song", "recipe", "gift",
         "photo", "answers", "question", "profile", "address", "game", "lesson", "movie"]
ADJ = ["great", "weird", "amazing", "crazy", "nice", "boring", "awesome", "terrible", "funny"]


def g_sentences():
    """Doğal düz yazı: 1-5 SQL benzeri kelime + sıradan cümleler (uzun, kelime bol, seyrek anahtar kelime)."""
    k = random.choice([1, 1, 2, 2, 3, 3, 4, 5])
    parts = [random.choice(KW_CLAUSES) for _ in range(k)] + [random.choice(FILLERS) for _ in range(random.randint(0, 3))]
    random.shuffle(parts)
    out = random.choice(OPENERS)
    for i, c in enumerate(parts):
        c = c.format(x=random.choice(NOUNS), city=random.choice(CITIES), city2=random.choice(CITIES),
                     n=n(), adj=random.choice(ADJ))
        if i == 0 and not out:
            c = c.capitalize()
        out += c
        if i < len(parts) - 1:
            out += random.choice([". ", ". ", "; ", ", ", " - ", ".", " "])
    out += random.choice([".", ".", "!", "?", ""])
    r = random.random()
    return out.lower() if r < 0.25 else out


MIME_BASE = ["text/html", "application/xhtml+xml", "application/xml", "application/json", "image/webp", "image/png",
             "image/jpeg", "text/plain", "text/css", "application/javascript", "audio/mpeg", "video/mp4", "application/pdf"]
MIME_WILD = ["text/*", "image/*", "application/*", "audio/*", "video/*", "*/*"]
PHRASES = ["hello world", "test string", "my name is ana", "thanks for the update", "good morning everyone",
           "select your seat", "where is my order", "price list 2024", "user password", "see you tomorrow",
           "this is a test of the system", "please send me the details again", "we had a great time at the beach"]


def g_mime():
    """Accept başlığı / dosya deseni benzeri normal girdiler: */*  image/*  text/html,*/*;q=0.8  *.txt"""
    r = random.random()
    if r < 0.2:
        return random.choice(["text/*", "image/*", "video/*", "audio/*", "application/*", "*/*;q=0.8", "*/*;q=0.5", "*.txt", "*.*",
                              "src/**/*.js", "docs/*", "images/*.png", "*.pdf"])
    items = random.sample(MIME_BASE, random.randint(1, 3)) + random.sample(MIME_WILD, random.randint(1, 2))
    random.shuffle(items)
    parts = [it + (f";q=0.{random.randint(1, 9)}" if random.random() < 0.5 else "") for it in items]
    s = ",".join(parts)
    return random.choice([s, "Accept: " + s, s.replace(",", ", ")])


def g_encoded_benign():
    """Kodlanmış AMA zararsız: base64 metin, yüzde-kodlu metin, HTML entity, JWT, Basic/Bearer, çerez değeri."""
    ph = random.choice(PHRASES) + random.choice(["", "", " " + w(), " " + n()])
    r = random.randint(0, 12)
    if r == 0:
        return base64.b64encode(ph.encode()).decode()
    if r == 1:
        return base64.urlsafe_b64encode(ph.encode()).decode().rstrip("=")
    if r in (2, 3):
        return quote(ph, safe="") if r == 2 else ph.replace(" ", "+")
    if r == 4:
        return random.choice([f"Tom &amp; {w().capitalize()}", f"&copy; 2024 {w()}", f"caf&eacute; {w()}", f"&quot;{w()}&quot;",
                              f"{w()} &nbsp; {w()}", f"a &lt; b {w()}", f"&#169; {n()} {w()}", f"{w()} &amp; {w()} &amp; {w()}"])
    if r == 5:
        hdr = base64.urlsafe_b64encode(b'{"alg":"HS256","typ":"JWT"}').decode().rstrip("=")
        pay = base64.urlsafe_b64encode(f'{{"sub":"{n()}","name":"{w()}"}}'.encode()).decode().rstrip("=")
        sig = base64.urlsafe_b64encode(bytes(random.randrange(256) for _ in range(32))).decode().rstrip("=")
        return f"{hdr}.{pay}.{sig}"
    if r == 6:
        return "Basic " + base64.b64encode(f"{w()}:{w()}".encode()).decode()
    if r == 7:
        return "Bearer " + base64.urlsafe_b64encode(bytes(random.randrange(256) for _ in range(24))).decode().rstrip("=")
    if r == 8:
        return random.choice(["session", "token", "sid", "csrf"]) + "=" + hexs(32)
    if r == 10:
        return quote(f"{w()}/{w()}/{w()}", safe="")
    if r == 11:
        return quote(f"{w()}={w()}&{w()}={n()}", safe="")
    if r == 12:
        return random.choice([quote(f"https://{w()}.com/{w()}", safe=""), quote(f"{w()}, {w()}; {w()}", safe=""),
                              quote(f"{w()}:{n()}", safe=""), quote(f"{w()}/{w()}", safe=""), f"{w()}%2F{w()}"])
    return random.choice([f"q={quote(ph, safe='')}&lang=es", f"name={quote(w().capitalize() + ' ' + w().capitalize(), safe='')}",
                          f"{quote('café ' + w(), safe='')}", f"%E2%9C%93%20{w()}"])

GENS = [(g_keywords, 900), (g_sentences, 650), (g_math, 330), (g_prose, 420), (g_symbols, 360), (g_code, 300), (g_json, 130),
        (g_query, 170), (g_url_path, 220), (g_ids, 220), (g_names, 150), (g_short, 300), (g_mime, 130), (g_encoded_benign, 280)]

rows, counts = set(), {}
for gen, quota in GENS:
    got, tries = 0, 0
    while got < quota and tries < quota * 40:
        tries += 1
        s = gen().strip()
        if s and s not in rows:
            rows.add(s)
            got += 1
    counts[gen.__name__] = got

# Test örnekleriyle çakışanları çıkar (sızıntı olmasın)
try:
    from kontrol_listeleri import BENIGN, HARD_BENIGN, ATTACKS
    held = set(BENIGN) | set(HARD_BENIGN) | {p for v in ATTACKS.values() for p in v}
    low = {h.lower() for h in held}
    before = len(rows)
    rows = {r for r in rows if r.lower() not in low}
    print(f"Test örnekleriyle çakışan {before - len(rows)} satır çıkarıldı.")
except ImportError:
    print("kontrol_listeleri.py bulunamadı, çakışma kontrolü yapılmadı.")

rows = sorted(rows)
if len(rows) > MAX_TOTAL:
    random.shuffle(rows)
    rows = sorted(rows[:MAX_TOTAL])

# Tek başına sembol girdileri: gerçek veride yalnızca  , / ; = \  (tek) ve '' "" // == \\ `` ' & ; | (iki karakter)
# SALDIRI etiketli. Etiket çatışması çıkmasın diye onlar HARİÇ, diğer semboller normal olarak eklenir.
SYMBOLS_ONLY = list("${}[]|#><*()@!%&~^-_+.?:") + [
    "()", "[]", "{}", "!!", "??", "**", "$$", "##", "@@", "%%", "~~", ">>", "<<", "#1", "$5", "@a", "50%", "a&b", "a|b",
    "((", "))", "[[", "]]", "( )", "< >", "# #", "$ $", "*a", "a*", "_a", "a_", "+1", "-1", "?a", "a?",
]
# Sembol girdilerini çeşitlendir (boşluklu, rakam/harfle birleşik, üçlü tekrar): tek satırlık örnekler kararsız kalır
_EXP = []
for _s in "${}[]|#><*()@!%&~^-_+.?:":
    _EXP += [f"{_s} ", f" {_s}", f"{_s}1", f"a{_s}"]
    if _s not in "{|&<>-.":
        _EXP.append(_s * 3)
SYMBOLS_ONLY = SYMBOLS_ONLY + _EXP
try:                                   # test listesindekiler eğitime girmesin
    SYMBOLS_ONLY = [x for x in SYMBOLS_ONLY if x.lower() not in low]
except NameError:
    pass
rows = sorted(set(rows) | set(SYMBOLS_ONLY))

path = SENTETIK / "Synthetic_Norm_Dataset.csv"
with open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write('"payload","length","attack_type","label"\n')
    for p in rows:
        f.write('"%s","%d","norm","norm"\n' % (p.replace('"', '""'), len(p)))
print(f"{len(rows)} sentetik norm örneği yazıldı -> {path}")
print("Kategori dağılımı:", counts)