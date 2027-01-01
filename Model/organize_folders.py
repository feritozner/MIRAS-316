"""
organize_folders.py - mevcut dosyaları yeni klasör yapısına taşır (paths.py'deki yapı).
  python organize_folders.py            -> YALNIZCA ne yapacağını listeler (hiçbir şey taşımaz)
  python organize_folders.py --uygula   -> gerçekten taşır
.py dosyalarına dokunmaz. Hedefte aynı adlı dosya varsa atlar (üzerine yazmaz). Tekrar çalıştırmak güvenlidir.
"""
import fnmatch
import shutil
import sys

from paths import KOK, HAM, SENTETIK, COMPLETE, JOBLIB, SONUC

KURALLAR = [                       # (desen, hedef klasör) - ilk eşleşen kazanır
    ("payload_full_features.csv", KOK / "arsiv"),          # eski, artık kullanılmayan türev dosya
    ("payload_full.csv", HAM), ("Attack_Payload_Dataset.csv", HAM), ("Normal_Payload_Dataset.csv", HAM),
    ("benign_atomic_headers_dataset.csv", HAM), ("csic_atomic_benign.csv", HAM),
    ("Synthetic_*.csv", SENTETIK),
    ("Complete_Dataset*.csv", COMPLETE), ("Complete_Dataset*.arff", COMPLETE),
    ("*.joblib", JOBLIB),
    ("*.png", SONUC), ("comparison_*.csv", SONUC), ("nlp_ngram_importance.csv", SONUC), ("rf_feature_importance.csv", SONUC),
]
uygula = "--uygula" in sys.argv
n = 0
for f in sorted(KOK.iterdir()):
    if not f.is_file() or f.suffix == ".py":
        continue
    for desen, hedef in KURALLAR:
        if fnmatch.fnmatch(f.name, desen):
            yeni = hedef / f.name
            if yeni.exists():
                print(f"ATLA  {f.name}  (hedefte var)")
            else:
                print(f"{'TAŞI ' if uygula else 'taşınacak'}  {f.name}  ->  {hedef.relative_to(KOK)}/")
                if uygula:
                    hedef.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(f), str(yeni))
                n += 1
            break
print(f"\n{n} dosya {'taşındı' if uygula else 'taşınacak (denemek için bu çıktı; taşımak için --uygula ekle)'}.")