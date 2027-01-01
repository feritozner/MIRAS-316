"""
generate_synthetic_prefix_v2.py
Gerçek bir girdi çoğu zaman "zararsız metin + kısa enjeksiyon" biçiminde gelir:
    Welcome to the Vulnerable Web App'or1=1;          q=shoes' or 1=1--          Hello world<script>alert(1)</script>
Eğitim verisindeki saldırılar ise çoğunlukla çıplak payload'lardır; bu yüzden özellikle NLP (karakter n-gram TF-IDF,
L2 normalize) zararsız önekle "sulanıp" saldırıyı kaçırıyordu. Bu betik iki grup üretir:

  1) ÖNEKLİ SALDIRI : gerçek saldırı payload'larının önüne/arkasına kısa zararsız metin (ya da "alan=" öneki) eklenir;
                       bir kısmı URL-kodlu (%20, %27), sqli'de bir kısmının boşlukları sıkıştırılır (' or 1=1 -> 'or1=1).
  2) KARŞIT NORMAL   : aynı öneklerle, tırnak / "or" / sayı içeren ama zararsız cümleler (it's 5 or 6, Tom's or Jerry's).
                       Modelin "kesme işareti + or = saldırı" kısayolunu öğrenmesini engeller.

Çıktı: Synthetic_Prefix_v2_Dataset.csv  (ham dosya formatı: payload,length,attack_type,label)
NOT: SENTETİKTİR (gerçek payload'lardan türetildi), raporda belirt. Aynı saldırının farklı önekli kopyaları train/test'e
dağılabileceği için bu satırlarda sonuç hafif iyimser olabilir. kontrol_listeleri.py'deki test örnekleri ve test önekleri
üretilen veriden otomatik çıkarılır.
"""
import random
import re
from pathlib import Path
from paths import HAM, SENTETIK
from urllib.parse import quote

try:
    base = Path(__file__).resolve().parent
except NameError:
    base = Path(".")

random.seed(11)
ATTACK_SOURCES = ["payload_full.csv", "Attack_Payload_Dataset.csv", "Missed_Payloads_train.csv"]
QUOTA = {"sqli": 320, "xss": 150, "cmdi": 150, "path-traversal": 60, "ssti-csti": 90, "xxe": 30}   # nosqli: 37 örnek, çoğaltılmaz
N_BENIGN = 320
MAX_ATTACK_LEN = 120

PREFIXES = [
    "Welcome to the shop", "Welcome back", "Hello, my name is Ana", "Search results for", "Please log in", "Thanks for your order",
    "Your cart is empty", "Click here to continue", "Enter your email", "Contact us today", "Product details", "Customer reviews",
    "Order confirmation", "Terms and conditions", "Forgot your password", "Sign up now", "Latest news", "About our company",
    "Free shipping on all orders", "Bienvenido a la tienda", "Buscar productos", "Gracias por su compra", "Inicia sesión aquí",
    "Hola, me llamo Luis", "Mi cuenta", "Contáctenos", "Hoş geldiniz", "Ürün detayları", "Sepetiniz boş", "Lütfen giriş yapın",
    "see you tomorrow", "good morning everyone", "my phone number is", "the quick brown fox", "user comment", "feedback form",
    "Dear sir or madam", "Item number", "Delivery address", "Welcome to our website", "Test page", "Demo application",
    "Hello", "Thanks", "Name", "City", "Title", "Message", "Welcome", "Login page", "Support ticket", "New message",
]
from real_text import REAL      # gerçek metinden ek önekler
if REAL:
    PREFIXES = PREFIXES + random.sample(REAL, min(300, len(REAL)))
FIELDS = ["id=", "q=", "name=", "user=", "search=", "page=", "email=", "comment=", "title=", "city=", "item=", "cat="]
TAILS = ["thanks", "please", "and more", "see you", "ok", "now", "today", "for me", "thank you", "regards"]
WORDS = ["shoes", "coffee", "london", "garden", "music", "book", "apple", "hotel", "ticket", "casa", "libro", "okul", "bread", "table"]

# Karşıt normaller: tırnak / or / and / sayı / eşittir içeren zararsız kuyruklar
BENIGN_TAILS = ["it's fine", "don't worry", "tom's or jerry's", "5 or 6", "Rock 'n' Roll", "that's all", "O'Neil's", "what's up",
                "1 or 2", "2 and 3", "x=5; y=6", "yes or no?", "it's 3 or 4 o'clock", "you and me", "a=1 and b=2", "black or white",
                "Ben's or Sam's", "3 or more", "l'amour", "d'accord", "men's", "women's", "can't wait", "rock & roll or pop",
                "1=1 is true", "5 > 3 or 2 < 1", "it's ok; or not"]


def load_attacks(path):
    rows = []
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    for ln in lines[1:]:
        parts = ln.rsplit(",", 3)
        if len(parts) != 4:
            continue
        p, _, atype, _label = parts
        p = p.strip()
        if p.startswith('"') and p.endswith('"') and len(p) >= 2:
            p = p[1:-1].replace('""', '"')
        atype = atype.strip().strip('"').lower()
        if atype in QUOTA and 3 <= len(p) <= MAX_ATTACK_LEN and p.strip():
            rows.append((p, atype))
    return rows


def compact_sqli(p):
    """' or 1=1 -> 'or1=1 ; ' and 'a'='a -> 'and'a'='a   (boşluksuz enjeksiyon denemeleri)"""
    return re.sub(r"\s*\b(or|and)\b\s*(?=['\"\d(])", lambda m: m.group(1), p, flags=re.I)


def compose(prefix, attack, kind):
    atk = compact_sqli(attack) if kind == "sqli" and random.random() < 0.35 else attack
    sep = "" if atk[:1] in "'\";|&`$(<{" else " "
    r = random.random()
    if r < 0.60:                                  # önek + saldırı
        s = prefix + sep + atk
    elif r < 0.78:                                # alan=değer + saldırı (query string)
        s = random.choice(FIELDS) + (random.choice(WORDS) if random.random() < 0.6 else "") + sep + atk
    elif r < 0.90:                                # saldırı + kuyruk
        s = atk + " " + random.choice(TAILS)
    else:                                         # önek + saldırı + kuyruk
        s = prefix + sep + atk + " " + random.choice(TAILS)
    if "%" not in s and random.random() < 0.30:      # URL kodlu hali (%20, %27 ...); zaten kodlu olanı tekrar kodlama
        s = quote(s, safe="=;,.-")
    return s


pool, oncelik = {}, {}          # oncelik: Missed_Payloads_train.csv'den gelenler, örneklemede ÖNE alınır
for fn in ATTACK_SOURCES:
    fp = HAM / fn
    if fp.exists():
        for p, t in load_attacks(fp):
            pool.setdefault(t, set()).add(p)
            if fn.startswith("Missed"):
                oncelik.setdefault(t, set()).add(p)
    else:
        print(f"UYARI: {fn} bulunamadı, bu kaynaktan önekli saldırı üretilmedi.")

out = {}
counts = {}
for t, quota in QUOTA.items():
    cand = sorted(pool.get(t, []))
    random.shuffle(cand)
    cand = [p for p in cand if p in oncelik.get(t, ())] + [p for p in cand if p not in oncelik.get(t, ())]
    for p in cand[:quota]:
        s = compose(random.choice(PREFIXES), p, t)
        out[s] = (t, "anom")
        counts[t] = counts.get(t, 0) + 1

nb = 0
while nb < N_BENIGN:
    pre = random.choice(PREFIXES)
    tail = random.choice(BENIGN_TAILS)
    r = random.random()
    s = f"{pre}, {tail}" if r < 0.45 else (f"{pre} {tail}" if r < 0.7 else (random.choice(FIELDS) + random.choice(WORDS) + " " + tail))
    if random.random() < 0.25:
        s = quote(s, safe="=;,.-")
    if s not in out:
        out[s] = ("norm", "norm")
        nb += 1

# Test örnekleriyle çakışanları çıkar (sızıntı olmasın)
try:
    from kontrol_listeleri import BENIGN, HARD_BENIGN, ATTACKS, _HELD_PRE
    held = {x.lower() for x in (set(BENIGN) | set(HARD_BENIGN) | {p for v in ATTACKS.values() for p in v})}
    held_pre = [p.lower() for p in _HELD_PRE]
    n0 = len(out)
    out = {k: v for k, v in out.items() if k.lower() not in held and not any(hp in k.lower().replace("%20", " ") for hp in held_pre)}
    print(f"Test örnekleri / test önekleriyle çakışan {n0 - len(out)} satır çıkarıldı.")
except ImportError:
    print("kontrol_listeleri.py bulunamadı, çakışma kontrolü yapılmadı.")

path = SENTETIK / "Synthetic_Prefix_v2_Dataset.csv"
with open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write('"payload","length","attack_type","label"\n')
    for p, (t, lab) in sorted(out.items()):
        f.write('"%s","%d","%s","%s"\n' % (p.replace('"', '""'), len(p), t, lab))
na = sum(1 for v in out.values() if v[0] != "norm")
print(f"{len(out)} satır yazıldı -> {path}   (önekli saldırı: {na}, karşıt normal: {len(out) - na})")
print("Önekli saldırı dağılımı:", counts)
for s, (t, _) in random.sample(sorted(out.items()), 8):
    print(f"   [{t:<14}] {s[:90]!r}")