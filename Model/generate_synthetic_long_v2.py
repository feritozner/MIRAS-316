"""
generate_synthetic_long_v2.py
Veride 193 karakterden uzun NORMAL örnek yok; model "uzunluk büyük = saldırı" kısayolunu öğrenmişti.
Bu betik iki grup ekler (uzunluk tek başına bilgi taşımasın diye):
  1) UZUN NORMAL: tekrarlı kelimeler, uzun düz yazı, sembol/rakam dizileri, hex/base64 blokları, listeler, uzun URL'ler
  2) DOLGULU SALDIRI: gerçek saldırı payload'larının önüne/arkasına uzun zararsız metin eklenir (etiket aynı kalır).
     Saldırı yapısı bozulmaz, yalnızca uzunluk büyür (WAF atlatmada kullanılan dolgu tekniği).
Çıktı: Synthetic_Long_v2_Dataset.csv  (ham dosya formatı: payload,length,attack_type,label)

NOT: SENTETİKTİR, raporda belirt. Dolgulu saldırılar gerçek payload'lardan türediği için train/test'e dağılırsa
birbirine benzer örnekler ayrı kümelere düşebilir (hafif iyimser sonuç), bunu da rapora yaz.
"""
import math
import random
import string
from pathlib import Path
from paths import HAM, SENTETIK

try:
    base = Path(__file__).resolve().parent
except NameError:
    base = Path(".")

random.seed(7)
ATTACK_SOURCES = ["payload_full.csv", "Attack_Payload_Dataset.csv", "Missed_Payloads_train.csv"]    # gerçek saldırıların alındığı dosyalar
PAD_QUOTA = {"sqli": 110, "xss": 90, "cmdi": 90, "path-traversal": 40, "ssti-csti": 60, "xxe": 30}   # nosqli: 37 örnek, çoğaltılmaz
N_BENIGN = 650

WORDS = ["apple", "table", "garden", "music", "coffee", "london", "market", "river", "holiday", "summer", "winter",
         "school", "book", "movie", "green", "happy", "quick", "family", "friend", "dinner", "flight", "hotel", "ticket",
         "shoes", "jacket", "phone", "laptop", "camera", "bread", "water", "casa", "mesa", "libro", "playa", "ciudad",
         "verano", "amigo", "trabajo", "cocina", "viaje", "okul", "deniz", "kitap", "bahçe", "çay", "güneş", "lorem",
         "ipsum", "dolor", "amet", "tempus", "rerum", "vita", "nova", "carta", "pueblo", "mundo", "tarde"]
TOKENS = ["abc", "test", "hello", "lorem", "casa", "okul", "data", "node", "user", "item", "mert", "ayse", "luis", "ana",
          "name", "word", "text", "demo", "sample", "value"]
SENT = ["this is a test of the system", "thanks for your help with the order", "the weather is nice today",
        "i would like to book a table for two", "please send me the details again", "we had a great time at the beach",
        "the meeting is moved to next week", "no worries, see you tomorrow", "that was a really long day at work"]

from real_text import REAL, REAL_WORDS      # kapalı sözlük yerine GERÇEK normal metin
if REAL:
    SENT = REAL
    WORDS = WORDS + REAL_WORDS


def rlen(lo, hi):
    """Log-uniform uzunluk: kısa-orta uzunluklar sık, çok uzunlar seyrek."""
    return int(math.exp(random.uniform(math.log(lo), math.log(hi))))


def cut(s, n):
    return s[:n]


def b_repeat_nospace():
    t = random.choice(TOKENS + WORDS)
    return cut(t * (rlen(150, 3500) // len(t) + 1), rlen(120, 3500))


def b_repeat_space():
    t = random.choice(TOKENS + WORDS)
    return cut((t + " ") * (rlen(150, 3500) // (len(t) + 1) + 1), rlen(120, 3500)).strip()


def b_words():
    n = rlen(25, 450)
    return " ".join(random.choice(WORDS) for _ in range(n))


def b_prose():
    out = []
    for _ in range(rlen(4, 60)):
        s = random.choice(SENT)
        out.append(s.capitalize() + random.choice([".", ".", "!", "?", ";"]))
    return " ".join(out)


def b_symbols():
    c = random.choice("$#*=_~+!?@%^:")
    return c * rlen(5, 1500)


def b_digits():
    return "".join(random.choice(string.digits) for _ in range(rlen(40, 1500)))


def b_blob():
    alphabet = random.choice([string.hexdigits.lower()[:16], string.ascii_letters + string.digits])
    return "".join(random.choice(alphabet) for _ in range(rlen(100, 2500)))


def b_list():
    sep = random.choice([", ", "; ", " | ", ","])
    return sep.join(random.choice(WORDS) for _ in range(rlen(25, 300)))


def b_url():
    q = "&".join(f"{random.choice(TOKENS)}{i}={random.choice(WORDS)}" for i in range(rlen(8, 80)))
    return f"https://{random.choice(WORDS)}.com/{random.choice(WORDS)}?{q}"


BENIGN_GENS = [b_repeat_nospace, b_repeat_space, b_words, b_prose, b_symbols, b_digits, b_blob, b_list, b_url]
BENIGN_W = [100, 90, 100, 80, 70, 50, 70, 50, 40]


def filler():
    return random.choice([b_words, b_prose, b_repeat_space, b_list, b_repeat_nospace])()


# ---------------------------------------------------------------- gerçek saldırıları oku
def load_attacks(path):
    rows = []
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    for ln in lines[1:]:
        parts = ln.rsplit(",", 3)
        if len(parts) != 4:
            continue
        p, _, atype, label = parts
        p = p.strip()
        if p.startswith('"') and p.endswith('"') and len(p) >= 2:
            p = p[1:-1].replace('""', '"')
        atype = atype.strip().strip('"').lower()
        if atype in PAD_QUOTA and 3 <= len(p) <= 150:
            rows.append((p, atype))
    return rows


pool, oncelik = {}, {}          # oncelik: Missed_Payloads_train.csv'den gelenler, örneklemede ÖNE alınır
for fn in ATTACK_SOURCES:
    fp = HAM / fn
    if fp.exists():
        for p, t in load_attacks(fp):
            pool.setdefault(t, set()).add(p)
            if fn.startswith("Missed"):
                oncelik.setdefault(t, set()).add(p)
    else:
        print(f"UYARI: {fn} bulunamadı, bu kaynaktan dolgulu saldırı üretilmedi.")

out = {}      # payload -> (attack_type, label)

for _ in range(N_BENIGN):
    g = random.choices(BENIGN_GENS, BENIGN_W)[0]
    s = g().strip()
    if s:
        out[s] = ("norm", "norm")

padded = {}
for t, quota in PAD_QUOTA.items():
    cand = sorted(pool.get(t, []))
    random.shuffle(cand)
    cand = [p for p in cand if p in oncelik.get(t, ())] + [p for p in cand if p not in oncelik.get(t, ())]
    for p in cand[:quota]:
        pad = filler()[: rlen(100, 1500)]
        mode = random.choice(["pre", "post", "both"])
        if mode == "pre":
            s = f"{pad} {p}"
        elif mode == "post":
            s = f"{p} {pad}"
        else:
            s = f"{pad[: len(pad) // 2]} {p} {pad[len(pad) // 2:]}"
        out[s] = (t, "anom")
        padded[t] = padded.get(t, 0) + 1

# Test örnekleriyle çakışanları çıkar
try:
    from kontrol_listeleri import BENIGN, HARD_BENIGN, ATTACKS
    held = {x.lower() for x in (set(BENIGN) | set(HARD_BENIGN) | {p for v in ATTACKS.values() for p in v})}
    n0 = len(out)
    out = {k: v for k, v in out.items() if k.lower() not in held}
    print(f"Test örnekleriyle çakışan {n0 - len(out)} satır çıkarıldı.")
except ImportError:
    pass

path = SENTETIK / "Synthetic_Long_v2_Dataset.csv"
with open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write('"payload","length","attack_type","label"\n')
    for p, (t, lab) in sorted(out.items()):
        f.write('"%s","%d","%s","%s"\n' % (p.replace('"', '""'), len(p), t, lab))
nb = sum(1 for v in out.values() if v[0] == "norm")
print(f"{len(out)} satır yazıldı -> {path}   (uzun normal: {nb}, dolgulu saldırı: {len(out) - nb})")
print("Dolgulu saldırı dağılımı:", padded)
lens = [len(p) for p in out]
print(f"Uzunluk aralığı: {min(lens)} - {max(lens)}, medyan {sorted(lens)[len(lens) // 2]}")