"""
generate_synthetic_short.py
Kısa girdilerde (1-3 karakter) model eğitimde görmediği kombinasyonlara "genelleme" yapıp zararsız girdileri saldırı sayıyordu
(ör. "??", "?0", "$$", "@1"). Tek tek örnek eklemek yerine bu betik bölgeyi SİSTEMATİK doldurur:

  1) Gerçek saldırı etiketli kısa payload'lardan (<=2 karakter) "saldırı sembolleri" kümesi D ÇIKARILIR (ör. ' " ; = , \\ ` | & ...).
  2) D dışındaki semboller N kümesidir. N'in tüm tek karakterleri, tüm sembol+sembol ikilileri, sembol+rakam / sembol+harf
     ikilileri (iki sırayla) ve rastgele üçlüleri NORMAL olarak üretilir.
  3) Gerçek veride saldırı etiketli olan kısa payload'lar (<=3 karakter) asla üretilmez (etiket çatışması çıkmasın).
Çıktı: Synthetic_Short_Dataset.csv  (ham dosya formatı: payload,length,attack_type,label), yaklaşık 700-900 satır.
NOT: SENTETİKTİR, raporda belirt. D kümesi gerçek veriden çıkarıldığı için "hangi semboller tehlikeli" kararını veri verir.
"""
import itertools
import random
import string
from pathlib import Path
from paths import HAM, SENTETIK

try:
    base = Path(__file__).resolve().parent
except NameError:
    base = Path(".")

random.seed(23)
ATTACK_SOURCES = ["payload_full.csv", "Attack_Payload_Dataset.csv"]
MAX_ROWS = 900
LETTERS = list("abxzqAZ")
DIGITS = list("0123456789")


def oku(path):
    out = []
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
        out.append((p, atype.strip().strip('"').lower()))
    return out


# 1) gerçek saldırı etiketli kısa payload'lar
kisa_saldiri = set()
for fn in ATTACK_SOURCES:
    fp = HAM / fn
    if fp.exists():
        kisa_saldiri |= {p for p, t in oku(fp) if t != "norm" and 0 < len(p) <= 3}
D = {c for p in kisa_saldiri if len(p) <= 2 for c in p if not c.isalnum() and not c.isspace()}
N = [c for c in string.punctuation if c not in D]
print(f"Saldırı etiketli kısa (<=3 karakter) payload: {len(kisa_saldiri)} | saldırı sembolleri D = {''.join(sorted(D))!r}")
print(f"Zararsız sembol kümesi N ({len(N)}): {''.join(N)}")

# 2) normal kısa girdiler
rows = set(N)                                                          # tek semboller
rows |= {a + b for a, b in itertools.product(N, N)}                    # sembol + sembol (hepsi)
sd = [s + d for s in N for d in DIGITS] + [d + s for s in N for d in DIGITS]
random.shuffle(sd)
rows |= set(sd[: len(sd) // 2])                                        # sembol + rakam (iki sıra, yarısı)
sl = [s + l for s in N for l in LETTERS] + [l + s for s in N for l in LETTERS]
random.shuffle(sl)
rows |= set(sl[: len(sl) // 2])                                        # sembol + harf
pool = N + DIGITS + LETTERS
while len(rows) < MAX_ROWS:
    t = "".join(random.choice(pool) for _ in range(3))
    if sum(c in N for c in t) >= 2:
        rows.add(t)
rows = {r for r in rows if r not in kisa_saldiri}

# 3) test örnekleriyle çakışanları çıkar
try:
    from kontrol_listeleri import BENIGN, HARD_BENIGN, ATTACKS
    held = {x.lower() for x in (set(BENIGN) | set(HARD_BENIGN) | {p for v in ATTACKS.values() for p in v})}
    rows = {r for r in rows if r.lower() not in held}
except ImportError:
    pass
rows = sorted(rows)
if len(rows) > MAX_ROWS:
    random.shuffle(rows)
    rows = sorted(rows[:MAX_ROWS])

path = SENTETIK / "Synthetic_Short_Dataset.csv"
with open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write('"payload","length","attack_type","label"\n')
    for p in rows:
        f.write('"%s","%d","norm","norm"\n' % (p.replace('"', '""'), len(p)))
print(f"{len(rows)} satır yazıldı -> {path}")