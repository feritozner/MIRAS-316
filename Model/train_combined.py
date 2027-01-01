"""
train_combined.py  -  RF + NLP BİRLEŞİK modeller (FUSION ve STACK)  (v2: grup bazlı out-of-fold)
  FUSION : w * P_rf + (1-w) * P_nlp        (w, train üzerinde out-of-fold olasılıklarla seçilir)
  STACK  : RF'nin girdisine NLP olasılıkları (out-of-fold) ek özellik olarak eklenir

Çalıştırma sırası: prepare_dataset.py -> train_rf.py -> train_nlp.py -> train_combined.py
Gerekenler : rf_model_train.joblib, rf_model_final.joblib, nlp_model_train.joblib, nlp_model_final.joblib
Üretilenler: combined_train.joblib, combined_final.joblib, birlesik_confusion_matrix.png
"""
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.metrics import classification_report, f1_score, accuracy_score, confusion_matrix, ConfusionMatrixDisplay

from nlp_common import SEED, N_FOLDS, N_JOBS, make_model, load_split
from paths import JOBLIB, SONUC
from payload_features import NAMES

tr, te, all_df, FEATURES, classes = load_split()
cls_arr = np.array(classes)

rf_tr = joblib.load(JOBLIB / "rf_model_train.joblib")
nlp_tr = joblib.load(JOBLIB / "nlp_model_train.joblib")
best_C = nlp_tr["best_C"]
assert list(rf_tr.classes_) == classes == list(nlp_tr["model"].classes_), "Sınıf sıraları uyuşmuyor, modelleri yeniden eğit."
NLP_COLS = [f"nlp_p_{c}" for c in classes]
rf_params = rf_tr.get_params()                       # RF ile aynı hiperparametreler (adil karşılaştırma)
skf = StratifiedGroupKFold(N_FOLDS, shuffle=True, random_state=SEED)


def new_rf():
    return RandomForestClassifier(**rf_params)


def stack_X(X, P):
    return pd.concat([X.reset_index(drop=True), pd.DataFrame(P, columns=NLP_COLS)], axis=1)


X_tr, y_tr, X_te, y_te = tr[FEATURES], tr["class"], te[FEATURES], te["class"]
g_tr, g_all = tr["skel"].values, all_df["skel"].values

# ---------- 1) OUT-OF-FOLD olasılıklar (yalnız TRAIN; grup bazlı, sızıntısız) ----------
print("Out-of-fold olasılıklar hesaplanıyor (NLP + RF)...")
nlp_oof = cross_val_predict(make_model(best_C), tr["text"], y_tr, cv=skf, groups=g_tr, method="predict_proba", n_jobs=N_JOBS)
rf_oof = cross_val_predict(new_rf(), X_tr, y_tr, cv=skf, groups=g_tr, method="predict_proba", n_jobs=1)

# ---------- 2) FUSION ağırlığı ----------
best_w, best_f1 = 0.5, -1
for w in np.linspace(0, 1, 21):
    f = f1_score(y_tr, cls_arr[(w * rf_oof + (1 - w) * nlp_oof).argmax(1)], average="macro")
    if f > best_f1:
        best_w, best_f1 = float(w), f
print(f"Fusion ağırlığı (RF payı) w={best_w:.2f}  (train OOF makro F1={best_f1:.4f})")

# ---------- 3) STACK modelini eğit (train'e OOF NLP olasılıkları ile) ----------
stack_train = new_rf().fit(stack_X(X_tr, nlp_oof), y_tr)

# ---------- 4) TEST (yalnızca bir kez) ----------
p_rf = rf_tr.predict_proba(X_te)
p_nlp = nlp_tr["model"].predict_proba(te["text"])
P = {"FUSION": best_w * p_rf + (1 - best_w) * p_nlp,
     "STACK": stack_train.predict_proba(stack_X(X_te, p_nlp))}
fig, axes = plt.subplots(1, 2, figsize=(14, 6))
for ax, (k, pr) in zip(axes, P.items()):
    pred = cls_arr[pr.argmax(1)]
    print(f"\n=========== {k} ===========")
    print(f"[Test seti] accuracy={accuracy_score(y_te, pred):.4f}  makro F1={f1_score(y_te, pred, average='macro'):.4f}\n")
    print(classification_report(y_te, pred, labels=classes, target_names=[f"{c} ({NAMES[c]})" for c in classes], digits=4))
    ConfusionMatrixDisplay(confusion_matrix(y_te, pred, labels=classes), display_labels=[NAMES[c] for c in classes]).plot(
        ax=ax, xticks_rotation=45, colorbar=False, values_format="d")
    ax.set_title(k)
plt.tight_layout()
plt.savefig(SONUC / "birlesik_confusion_matrix.png", dpi=130)
plt.close()

joblib.dump({"stack": stack_train, "fusion_w": best_w, "features": FEATURES, "nlp_cols": NLP_COLS, "class_names": NAMES},
            JOBLIB / "combined_train.joblib")

# ---------- 5) FİNAL: tüm veriyle yeniden eğitim ----------
print("\nFinal birleşik model tüm veriyle eğitiliyor...")
X_all, y_all = all_df[FEATURES], all_df["class"]
nlp_oof_all = cross_val_predict(make_model(best_C), all_df["text"], y_all, cv=skf, groups=g_all, method="predict_proba", n_jobs=N_JOBS)
stack_final = new_rf().fit(stack_X(X_all, nlp_oof_all), y_all)
joblib.dump({"stack": stack_final, "fusion_w": best_w, "features": FEATURES, "nlp_cols": NLP_COLS, "class_names": NAMES},
            JOBLIB / "combined_final.joblib")
print("\nKaydedildi: combined_train.joblib, combined_final.joblib, birlesik_confusion_matrix.png")