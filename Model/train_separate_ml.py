"""
train_separate_ml.py - RF, ExtraTrees ve HistGradientBoosting modellerini AYRI AYRI eğitir, her birini AYRI dosyaya kaydeder (v2).
DEĞİŞENLER: grup bazlı iç CV, augmentation + regex dropout (train_common.py), daha kısıtlayıcı gridler,
            her model için testin normal ve "regex sütunları sıfır" raporu.
Sonda üç modelin çoğunluk oyu (predict_separate_ml.py ile AYNI oylama) test setinde ayrıca raporlanır.

Çalıştırma sırası: prepare_dataset.py -> train_separate_ml.py -> predict_separate_ml.py
Üretilenler (her model için): separate_{rf|et|gb}_train.joblib, separate_{rf|et|gb}_final.joblib,
             ayri_{rf|et|gb}_confusion_matrix.png, separate_{rf|et}_feature_importance.csv, ayri_oy_confusion_matrix.png
"""
import time

import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.model_selection import StratifiedGroupKFold, GridSearchCV, cross_val_predict
from sklearn.metrics import (classification_report, confusion_matrix, f1_score,
                             accuracy_score, ConfusionMatrixDisplay)

from paths import COMPLETE, JOBLIB, SONUC
from train_common import veri_yukle, test_ikili, SEED

# ---------- AYARLAR ----------
TUNE = True        # False: hiperparametre aramasını atlar (çok daha hızlı)
MODELLER = ["RF", "ET", "GB"]      # sadece birini eğitmek istersen listeyi daralt, örn. ["GB"]

NAMES = {"c0": "norm", "c1": "sqli", "c2": "xss", "c3": "cmdi",
         "c4": "path-traversal", "c5": "nosqli", "c6": "ssti-csti", "c7": "xxe"}

ADAYLAR = {   # ad: (varsayılan model, arama ızgarası)
    "RF": (RandomForestClassifier(n_estimators=200, class_weight="balanced_subsample", min_samples_leaf=5,
                                  random_state=SEED, n_jobs=-1),
           {"n_estimators": [200], "max_depth": [20, 40], "min_samples_leaf": [2, 5, 10],
            "max_features": ["sqrt", 0.3], "class_weight": [None, "balanced_subsample"]}),
    "ET": (ExtraTreesClassifier(n_estimators=300, class_weight="balanced_subsample", min_samples_leaf=5,
                                random_state=SEED, n_jobs=-1),
           {"n_estimators": [300], "max_depth": [20, 40], "min_samples_leaf": [2, 5, 10],
            "max_features": ["sqrt", 0.3], "class_weight": [None, "balanced_subsample"]}),
    "GB": (HistGradientBoostingClassifier(max_iter=150, class_weight="balanced", min_samples_leaf=30, random_state=SEED),
           {"max_iter": [150], "learning_rate": [0.05, 0.1], "max_leaf_nodes": [31, 63],
            "min_samples_leaf": [20, 50], "l2_regularization": [0.0, 1.0], "class_weight": [None, "balanced"]}),
}


def oy_ver(P):
    """Çoğunluk oyu. P: (model_sayısı, örnek, sınıf) olasılıkları. Döner: (kazanan sınıf indeksi, güven 0-1).
    Eşitlikte modellerin o sınıfa verdiği olasılık toplamı yüksek olan kazanır.
    güven = (kazanana oy veren sayısı / model sayısı) x (oy verenlerin o sınıfa verdiği olasılıkların ortalaması)"""
    M, N, C = P.shape
    votes = P.argmax(2)                                                # (M, N)
    counts = (votes[:, :, None] == np.arange(C)).sum(0)                # (N, C)
    win = (counts + P.sum(0) / (M + 1)).argmax(1)                      # sayı önce, eşitlikte olasılık toplamı
    idx = np.arange(N)
    voted = votes == win[None, :]                                      # (M, N) kazanana oy verenler
    mean_p = (P[:, idx, win] * voted).sum(0) / voted.sum(0)
    return win, (voted.sum(0) / M) * mean_p


# ---------- 1) VERİYİ OKU ----------
d = veri_yukle()
X_tr, y_tr, g_tr = d["X_tr"], d["y_tr"], d["g_tr"]
X_te, y_te, X_te_off = d["X_te"], d["y_te"], d["X_te_off"]
X_all, y_all = d["X_all"], d["y_all"]
labels = sorted(y_tr.unique())
lab = np.array(labels)
print(f"Train: {len(X_tr)}  Test: {len(X_te)}  Tümü: {len(X_all)}  Özellik: {X_tr.shape[1]}")

cv = StratifiedGroupKFold(5, shuffle=True, random_state=SEED)
P_te, P_off, P_cv, ozet = {}, {}, {}, []


def rapor(ad, pred):
    cm = confusion_matrix(y_te, pred, labels=labels)
    print(classification_report(y_te, pred, labels=labels, target_names=[f"{l} ({NAMES[l]})" for l in labels], digits=4))
    print("Confusion Matrix (satır = gerçek, sütun = tahmin):")
    print(pd.DataFrame(cm, index=labels, columns=labels))
    fig, ax = plt.subplots(figsize=(8, 7))
    ConfusionMatrixDisplay(cm, display_labels=[NAMES[l] for l in labels]).plot(
        ax=ax, xticks_rotation=45, colorbar=False, values_format="d")
    plt.tight_layout()
    plt.savefig(SONUC / f"ayri_{ad.lower()}_confusion_matrix.png", dpi=150)
    plt.close()


for ad in MODELLER:
    print(f"\n{'=' * 20} {ad} {'=' * 20}")
    varsayilan, grid = ADAYLAR[ad]
    # ---------- 2) MODEL AYARI (yalnızca TRAIN üzerinde, GRUP bazlı CV) ----------
    if TUNE:
        gs = GridSearchCV(varsayilan, grid, scoring="f1_macro",
                          cv=StratifiedGroupKFold(3, shuffle=True, random_state=SEED), n_jobs=1, verbose=1)
        t = time.time()
        gs.fit(X_tr, y_tr, groups=g_tr)
        print(f"\nEn iyi ayarlar: {gs.best_params_}  (CV makro F1 = {gs.best_score_:.4f}, {time.time() - t:.0f} sn)")
        model = gs.best_estimator_
    else:
        model = varsayilan

    # ---------- 3) TRAIN İÇİ 5-FOLD GRUP CV ----------
    P_cv[ad] = cross_val_predict(model, X_tr, y_tr, cv=cv, groups=g_tr, method="predict_proba")
    cv_pred = lab[P_cv[ad].argmax(1)]
    print(f"\n[Train içi 5-fold grup CV] accuracy={accuracy_score(y_tr, cv_pred):.4f}  makro F1={f1_score(y_tr, cv_pred, average='macro'):.4f}")

    # ---------- 4) TEST SETİ: yalnızca bir kez ----------
    model.fit(X_tr, y_tr)
    assert list(model.classes_) == labels
    P_te[ad] = model.predict_proba(X_te)
    P_off[ad] = model.predict_proba(X_te_off)
    pred = lab[P_te[ad].argmax(1)]
    ozet.append({"model": ad, "accuracy": accuracy_score(y_te, pred), "makro_F1": f1_score(y_te, pred, average="macro"),
                 "makro_F1_regexsiz": f1_score(y_te, lab[P_off[ad].argmax(1)], average="macro")})
    print(f"\n[Test seti] accuracy={ozet[-1]['accuracy']:.4f}  makro F1={ozet[-1]['makro_F1']:.4f}\n")
    rapor(ad, pred)
    print("Ezber kontrolü (regex sütunları sıfırlanınca):")
    test_ikili(lambda X, m=model: lab[m.predict_proba(X).argmax(1)], d, ad)

    # ---------- 5) ÖZELLİK ÖNEMİ (GB vermez) ----------
    if hasattr(model, "feature_importances_"):
        imp = pd.Series(model.feature_importances_, index=X_tr.columns).sort_values(ascending=False)
        print("\nÖzellik önemi (ilk 12):\n", imp.head(12).round(4))
        imp.to_csv(SONUC / f"separate_{ad.lower()}_feature_importance.csv", header=["importance"])

    # ---------- 6) KAYDET (her model AYRI dosya) ----------
    joblib.dump({"model": model, "features": list(X_tr.columns), "class_names": NAMES}, JOBLIB / f"separate_{ad.lower()}_train.joblib")
    final = clone(model).fit(X_all, y_all)                                  # tüm veriyle yeniden eğitim
    joblib.dump({"model": final, "features": list(X_all.columns), "class_names": NAMES}, JOBLIB / f"separate_{ad.lower()}_final.joblib")
    print(f"\nKaydedildi: separate_{ad.lower()}_train.joblib, separate_{ad.lower()}_final.joblib")

# ---------- 7) ÇOĞUNLUK OYU ----------
if len(MODELLER) >= 2:
    print(f"\n{'=' * 20} ÇOĞUNLUK OYU ({'+'.join(MODELLER)}) {'=' * 20}")
    cv_win, _ = oy_ver(np.stack([P_cv[a] for a in MODELLER]))
    print(f"[Train içi 5-fold grup CV] accuracy={accuracy_score(y_tr, lab[cv_win]):.4f}  makro F1={f1_score(y_tr, lab[cv_win], average='macro'):.4f}")
    win, conf = oy_ver(np.stack([P_te[a] for a in MODELLER]))
    pred = lab[win]
    win_off, _ = oy_ver(np.stack([P_off[a] for a in MODELLER]))
    ozet.append({"model": "OY", "accuracy": accuracy_score(y_te, pred), "makro_F1": f1_score(y_te, pred, average="macro"),
                 "makro_F1_regexsiz": f1_score(y_te, lab[win_off], average="macro")})
    print(f"[Test seti] accuracy={ozet[-1]['accuracy']:.4f}  makro F1={ozet[-1]['makro_F1']:.4f}  ortalama güven={conf.mean():.3f}\n")
    rapor("oy", pred)
    print("\nÖZET (test seti):\n", pd.DataFrame(ozet).set_index("model").round(4).to_string())