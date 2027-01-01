"""
train_rf.py - Random Forest (v2)
DEĞİŞENLER: grup bazlı iç CV (sızıntısız), augmentation + regex dropout (train_common.py), daha kısıtlayıcı grid,
            testin hem normal hem "regex sütunları sıfır" raporu.
"""
import time

import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")                      # pencere açmadan grafiği dosyaya kaydeder
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedGroupKFold, GridSearchCV, cross_val_predict
from sklearn.metrics import (classification_report, confusion_matrix, f1_score,
                             accuracy_score, ConfusionMatrixDisplay)

from paths import COMPLETE, JOBLIB, SONUC
from train_common import veri_yukle, test_ikili, SEED

# ---------- AYARLAR ----------
TUNE = True        # False: hiperparametre aramasını atlar (çok daha hızlı)

NAMES = {"c0": "norm", "c1": "sqli", "c2": "xss", "c3": "cmdi",
         "c4": "path-traversal", "c5": "nosqli", "c6": "ssti-csti", "c7": "xxe"}

# ---------- 1) VERİYİ OKU ----------
d = veri_yukle()
X_tr, y_tr, g_tr = d["X_tr"], d["y_tr"], d["g_tr"]
X_te, y_te = d["X_te"], d["y_te"]
X_all, y_all = d["X_all"], d["y_all"]
labels = sorted(y_tr.unique())
print(f"Train: {len(X_tr)}  Test: {len(X_te)}  Tümü: {len(X_all)}  Özellik: {X_tr.shape[1]}")

# ---------- 2) MODEL AYARI (yalnızca TRAIN üzerinde, GRUP bazlı CV) ----------
base_rf = RandomForestClassifier(random_state=SEED, n_jobs=-1)
if TUNE:
    grid = {
        "n_estimators": [200],
        "max_depth": [20, 40],
        "min_samples_leaf": [2, 5, 10],                 # eskiden 1-2: ezberi azaltmak için daha büyük yapraklar
        "max_features": ["sqrt", 0.3],
        "class_weight": [None, "balanced_subsample"],
    }
    gs = GridSearchCV(base_rf, grid, scoring="f1_macro",
                      cv=StratifiedGroupKFold(3, shuffle=True, random_state=SEED), n_jobs=1, verbose=1)
    t = time.time()
    gs.fit(X_tr, y_tr, groups=g_tr)
    print(f"\nEn iyi ayarlar: {gs.best_params_}  (CV makro F1 = {gs.best_score_:.4f}, {time.time()-t:.0f} sn)")
    model = gs.best_estimator_
else:
    model = RandomForestClassifier(n_estimators=200, class_weight="balanced_subsample", min_samples_leaf=5,
                                   random_state=SEED, n_jobs=-1)

# ---------- 3) TRAIN İÇİ 5-FOLD GRUP CV ----------
cv_pred = cross_val_predict(model, X_tr, y_tr, groups=g_tr,
                            cv=StratifiedGroupKFold(5, shuffle=True, random_state=SEED))
print(f"\n[Train içi 5-fold grup CV] accuracy={accuracy_score(y_tr, cv_pred):.4f}  "
      f"makro F1={f1_score(y_tr, cv_pred, average='macro'):.4f}")

# ---------- 4) TEST SETİ: yalnızca bir kez ----------
model.fit(X_tr, y_tr)
pred = model.predict(X_te)
print(f"\n[Test seti] accuracy={accuracy_score(y_te, pred):.4f}  "
      f"makro F1={f1_score(y_te, pred, average='macro'):.4f}\n")
print(classification_report(y_te, pred, labels=labels,
                            target_names=[f"{l} ({NAMES[l]})" for l in labels], digits=4))
print("Ezber kontrolü (regex sütunları sıfırlanınca skor ne kadar düşüyor?):")
test_ikili(model.predict, d, "RF")

cm = confusion_matrix(y_te, pred, labels=labels)
print("\nConfusion Matrix (satır = gerçek, sütun = tahmin):")
print(pd.DataFrame(cm, index=labels, columns=labels))

fig, ax = plt.subplots(figsize=(8, 7))
ConfusionMatrixDisplay(cm, display_labels=[NAMES[l] for l in labels]).plot(
    ax=ax, xticks_rotation=45, colorbar=False, values_format="d")
plt.tight_layout()
plt.savefig(SONUC / "rf_confusion_matrix.png", dpi=150)
plt.close()

# ---------- 5) ÖZELLİK ÖNEMİ ----------
imp = pd.Series(model.feature_importances_, index=X_tr.columns).sort_values(ascending=False)
print("\nÖzellik önemi (ilk 12):\n", imp.head(12).round(4))
imp.to_csv(SONUC / "rf_feature_importance.csv", header=["importance"])

# ---------- 6) MODELİ KAYDET ----------
joblib.dump(model, JOBLIB / "rf_model_train.joblib")           # train ile eğitilmiş (test edilen) model
final = RandomForestClassifier(**model.get_params()).fit(X_all, y_all)   # tüm veriyle yeniden eğitim
joblib.dump({"model": final, "features": list(X_all.columns), "class_names": NAMES},
            JOBLIB / "rf_model_final.joblib")
print("\nKaydedildi: rf_model_train.joblib, rf_model_final.joblib, rf_confusion_matrix.png, rf_feature_importance.csv")