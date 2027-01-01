"""
paths.py - projedeki TÜM klasör yolları tek yerde. Diğer betikler `from paths import ...` ile alır.

proje/                         <- .py dosyalarının hepsi burada (import'lar bozulmasın)
├─ paths.py
├─ CSV/
│  ├─ Ham datasetler/          payload_full, Attack_Payload, Normal_Payload, benign_atomic_headers, csic_atomic_benign
│  ├─ Sentetik/                Synthetic_Norm / Long / Prefix  (generate_synthetic_*.py üretir)
│  └─ Complete Dataset/        Complete_Dataset*.csv, *.arff, _inspection.csv  (prepare_dataset.py üretir)
├─ joblib/                     rf_model_*, nlp_model_*, combined_*
└─ sonuclar/                   *.png, comparison_*.csv, nlp_ngram_importance.csv, rf_feature_importance.csv
"""
from pathlib import Path

try:
    KOK = Path(__file__).resolve().parent
except NameError:
    KOK = Path(".")

CSV = KOK / "CSV"
HAM = CSV / "Ham datasetler"
SENTETIK = CSV / "Sentetik"
COMPLETE = CSV / "Complete Dataset"
JOBLIB = KOK / "joblib"
SONUC = KOK / "sonuclar"

for _d in (HAM, SENTETIK, COMPLETE, JOBLIB, SONUC):
    _d.mkdir(parents=True, exist_ok=True)