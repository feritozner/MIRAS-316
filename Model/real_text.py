"""
real_text.py - (YENİ) Sentetik üreteçlerin kapalı kelime listeleri yerine kullanacağı GERÇEK normal metin havuzu
+ ham CSV okuma yardımcısı (diagnostics.py de kullanır).

REAL       : Normal_Payload_Dataset.csv'den süzülmüş, düz yazıya benzeyen en fazla 5000 cümle
REAL_WORDS : bu cümlelerdeki kelimeler (en fazla 2000)
NOT: REAL gerçek norm verisinden geldiği için, aynı cümleler hem sentetik (hep train) hem gerçek norm (train/test)
     içinde olabilir. Test norm skoru çok hafif iyimser çıkabilir; raporda belirt.
"""
import random
import re

from paths import HAM


def oku_ham(path):
    """Ham CSV -> [(payload, attack_type, label), ...]  (prepare_dataset.load ile aynı ayrıştırma, BOM destekli)"""
    rows = []
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        lines = f.read().splitlines()
    start = 1 if lines and lines[0].lower().lstrip('"').startswith("payload") else 0
    for ln in lines[start:]:
        if not ln.strip():
            continue
        parts = ln.rsplit(",", 3)
        if len(parts) != 4:
            continue
        p, _, t, lab = parts
        p = p.strip()
        if p.startswith('"') and p.endswith('"') and len(p) >= 2:
            p = p[1:-1].replace('""', '"')
        rows.append((p, t.strip().strip('"').lower(), lab.strip().strip('"').lower()))
    return rows


_OK = re.compile(r"^[^\W\d_][\w\s.,!?'’-]*$")          # harfle başlayan, düz yazı karakterleri


def _yukle(n=5000, seed=1):
    path = HAM / "Normal_Payload_Dataset.csv"
    if not path.exists():
        return []
    s = {p for p, t, lab in oku_ham(path)
         if (t == "norm" or lab in ("norm", "0")) and 8 <= len(p) <= 120 and len(p.split()) >= 2 and _OK.match(p)}
    s = sorted(s)
    random.Random(seed).shuffle(s)
    return s[:n]


REAL = _yukle()
REAL_WORDS = sorted({w.lower() for t in REAL for w in re.findall(r"[^\W\d_]{3,}", t)})[:2000]
if not REAL:
    print("UYARI: real_text.REAL boş (Normal_Payload_Dataset.csv bulunamadı/uygun satır yok); üreteçler eski listeleri kullanır.")