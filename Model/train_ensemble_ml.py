"""
train_ensemble_ml.py - NLP YERİNE ağaç tabanlı topluluk: RF + ExtraTrees + GradientBoosting (üçü de payload_features özellikleri)
Neden: NLP (karakter n-gram TF-IDF) zararsız dolguyla seyreliyor (100 karakterlik dolguda yakalama %84 -> %17) ve bağımsız listelerde
en zayıf model çıktı. Üç ağaç modeli farklı algoritmalar olduğu için ortak hata yapmaz, hepsi aynı sayısal özellikleri kullanır.

Çalıştırma sırası: prepare_dataset.py -> train_ensemble_ml.py -> predict_ensemble.py
Gerekenler : Complete_Dataset.csv, Complete_Dataset_train.csv, Complete_Dataset_test.csv
Üretilenler: ensemble_train.joblib (test edilen), ensemble_final.joblib (tüm veriyle), topluluk_confusion_matrix.png
"""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.metrics import classification_report, confusion_matrix, f1_score, accuracy_score, ConfusionMatrixDisplay

from payload_features import NAMES

try:                                             # paths.py kullanıyorsan klasörler oradan gelir
    from paths import COMPLETE, JOBLIB, SONUC
except ImportError:
    COMPLETE = JOBLIB = SONUC = Path(__file__).resolve().parent

SEED = 42


def read(name):
    d = pd.read_csv(COMPLETE / f"{name}.csv")
    return d.drop(columns="class"), d["class"]


def yeni_modeller():
    return {
        "RF": RandomForestClassifier(200, class_weight="balanced_subsample", random_state=SEED, n_jobs=-1),
        "ET": ExtraTreesClassifier(300, class_weight="balanced_subsample", random_state=SEED, n_jobs=-1),
        "GB": HistGradientBoostingClassifier(max_iter=150, class_weight="balanced", random_state=SEED),
    }


X_tr, y_tr = read("Complete_Dataset_train")
X_te, y_te = read("Complete_Dataset_test")
X_all, y_all = read("Complete_Dataset")
print(f"Train {len(X_tr)}  Test {len(X_te)}  Tümü {len(X_all)}  Özellik {X_tr.shape[1]}")

models = {k: m.fit(X_tr, y_tr) for k, m in yeni_modeller().items()}
classes = list(models["RF"].classes_)
P = {k: m.predict_proba(X_te) for k, m in models.items()}
P["OY (ortalama)"] = np.mean([P["RF"], P["ET"], P["GB"]], axis=0)

print("\n=========== TEST SETİ ===========")
for k, p in P.items():
    pred = np.array(classes)[p.argmax(1)]
    print(f"  {k:<14} accuracy={accuracy_score(y_te, pred):.4f}  makro F1={f1_score(y_te, pred, average='macro'):.4f}")
pred = np.array(classes)[P["OY (ortalama)"].argmax(1)]
print("\n--- OY (ortalama) ---")
print(classification_report(y_te, pred, labels=classes, target_names=[f"{c} ({NAMES[c]})" for c in classes], digits=4))
cm = confusion_matrix(y_te, pred, labels=classes)
fig, ax = plt.subplots(figsize=(8, 7))
ConfusionMatrixDisplay(cm, display_labels=[NAMES[c] for c in classes]).plot(ax=ax, xticks_rotation=45, colorbar=False, values_format="d")
plt.tight_layout(); plt.savefig(SONUC / "topluluk_confusion_matrix.png", dpi=150); plt.close()

joblib.dump({"models": models, "features": list(X_tr.columns), "class_names": NAMES}, JOBLIB / "ensemble_train.joblib")
final = {k: m.fit(X_all, y_all) for k, m in yeni_modeller().items()}          # tüm veriyle yeniden eğitim
joblib.dump({"models": final, "features": list(X_all.columns), "class_names": NAMES}, JOBLIB / "ensemble_final.joblib")
print("\nKaydedildi: ensemble_train.joblib, ensemble_final.joblib, topluluk_confusion_matrix.png")