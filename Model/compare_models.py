"""
compare_models.py  -  Dört yöntemi AYNI TEST SETİNDE karşılaştırır (eğitim YAPMAZ, kayıtlı modelleri kullanır)
  RF (rf_model_train)  |  NLP (nlp_model_train)  |  FUSION + STACK (combined_train)

Çalıştırma sırası: train_rf.py -> train_nlp.py -> train_combined.py -> compare_models.py
Üretilenler: comparison_results.csv, comparison_class_f1.csv, comparison_errors.csv, karsilastirma_confusion.png
"""
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (accuracy_score, f1_score, classification_report, confusion_matrix,
                             precision_recall_fscore_support, ConfusionMatrixDisplay)
from paths import JOBLIB, SONUC
from nlp_common import base, load_split
from payload_features import NAMES

tr, te, all_df, FEATURES, classes = load_split()
cls_arr = np.array(classes)
X_te, y_te = te[FEATURES], te["class"]

rf = joblib.load(JOBLIB / "rf_model_train.joblib")
nlp = joblib.load(JOBLIB / "nlp_model_train.joblib")["model"]
bir = joblib.load(JOBLIB / "combined_train.joblib")
assert list(rf.classes_) == classes == list(nlp.classes_) == list(bir["stack"].classes_), "Sınıf sıraları uyuşmuyor."

P = {"RF": rf.predict_proba(X_te), "NLP": nlp.predict_proba(te["text"])}
P["FUSION"] = bir["fusion_w"] * P["RF"] + (1 - bir["fusion_w"]) * P["NLP"]
P["STACK"] = bir["stack"].predict_proba(
    pd.concat([X_te[bir["features"]].reset_index(drop=True), pd.DataFrame(P["NLP"], columns=bir["nlp_cols"])], axis=1))
pred = {k: cls_arr[v.argmax(1)] for k, v in P.items()}

# ---------- Genel tablo ----------
res = pd.DataFrame([{"model": k, "accuracy": accuracy_score(y_te, pr),
                     "makro_F1": f1_score(y_te, pr, average="macro"),
                     "agirlikli_F1": f1_score(y_te, pr, average="weighted"),
                     "makro_recall": precision_recall_fscore_support(y_te, pr, average="macro", zero_division=0)[1]}
                    for k, pr in pred.items()]).set_index("model").round(4)
print("=========== TEST SETİ KARŞILAŞTIRMA ===========")
print(res.to_string())
res.to_csv(SONUC / "comparison_results.csv")

tn = [f"{c} ({NAMES.get(c, c)})" for c in classes]
for k, pr in pred.items():
    print(f"\n--- {k} ---")
    print(classification_report(y_te, pr, labels=classes, target_names=tn, digits=4, zero_division=0))

cf1 = pd.DataFrame({k: f1_score(y_te, pr, labels=classes, average=None, zero_division=0) for k, pr in pred.items()},
                   index=[NAMES.get(c, c) for c in classes]).round(4)
print("Sınıf bazlı F1:\n", cf1.to_string())
cf1.to_csv(SONUC / "comparison_class_f1.csv")

fig, axes = plt.subplots(2, 2, figsize=(14, 12))
for ax, (k, pr) in zip(axes.ravel(), pred.items()):
    ConfusionMatrixDisplay(confusion_matrix(y_te, pr, labels=classes), display_labels=[NAMES.get(c, c) for c in classes]) \
        .plot(ax=ax, xticks_rotation=45, colorbar=False, values_format="d")
    ax.set_title(f"{k}  (makro F1={res.loc[k, 'makro_F1']:.4f})")
plt.tight_layout()
plt.savefig(SONUC / "karsilastirma_confusion.png", dpi=130)
plt.close()

# ---------- Hata analizi: RF ve NLP nerede ayrışıyor? ----------
ok_rf, ok_nlp = pred["RF"] == y_te.values, pred["NLP"] == y_te.values
print("\n=========== HATA ANALİZİ (RF vs NLP) ===========")
print(f"İkisi de doğru        : {(ok_rf & ok_nlp).sum()}")
print(f"Yalnız RF doğru       : {(ok_rf & ~ok_nlp).sum()}")
print(f"Yalnız NLP doğru      : {(~ok_rf & ok_nlp).sum()}")
print(f"İkisi de yanlış       : {(~ok_rf & ~ok_nlp).sum()}")
print(f"Üst sınır (en az biri doğru): %{(ok_rf | ok_nlp).mean() * 100:.2f}  -> birleşim bu değere yaklaştıkça NLP'nin katkısı büyük")
err = te[["payload", "class"]].copy()
for k, pr in pred.items():
    err[k] = pr
err["RF_dogru"], err["NLP_dogru"] = ok_rf, ok_nlp
err[~(ok_rf & ok_nlp)].to_csv(SONUC / "comparison_errors.csv", index=False, encoding="utf-8-sig")
for title, mask in [("Yalnız NLP doğru (RF yanıldı)", ~ok_rf & ok_nlp), ("Yalnız RF doğru (NLP yanıldı)", ok_rf & ~ok_nlp)]:
    print(f"\n{title}:")
    for _, r in err[mask].head(8).iterrows():
        print(f"   {r['payload'][:70]!r:74} gerçek={r['class']}  RF={r['RF']}  NLP={r['NLP']}")
print("\nKaydedildi: comparison_results.csv, comparison_class_f1.csv, comparison_errors.csv, karsilastirma_confusion.png")
