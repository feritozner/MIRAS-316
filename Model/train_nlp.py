"""
train_nlp.py  -  Yalnızca NLP modeli (v2: pencere tabanlı + grup bazlı CV)
Karakter n-gram TF-IDF + Logistic Regression, tahminde örtüşen pencereler (nlp_common.WindowNLP).
Regex özelliklerini KULLANMAZ; sadece payload metnine bakar.

Gerekenler : Complete_Dataset_inspection.csv, Complete_Dataset_train.csv, payload_features.py, nlp_common.py
Üretilenler: nlp_model_train.joblib, nlp_model_final.joblib, nlp_confusion_matrix.png, nlp_ngram_importance.csv
"""
import time

import joblib
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import StratifiedGroupKFold, GridSearchCV
from sklearn.metrics import (classification_report, confusion_matrix, f1_score, accuracy_score, ConfusionMatrixDisplay)

from nlp_common import SEED, WindowNLP, make_model, load_split
from paths import JOBLIB, SONUC
from payload_features import NAMES

TUNE = True        # False: C aramasını atlar (çok daha hızlı)
TOP_NGRAM = 15     # her sınıf için gösterilecek en belirleyici n-gram sayısı

tr, te, all_df, FEATURES, classes = load_split()

# ---------- 1) MODEL AYARI (yalnızca TRAIN üzerinde, grup bazlı CV) ----------
best_C = 10.0
if TUNE:
    gs = GridSearchCV(WindowNLP(), {"C": [1.0, 10.0, 50.0]}, scoring="f1_macro",
                      cv=StratifiedGroupKFold(3, shuffle=True, random_state=SEED), n_jobs=1, verbose=1)
    t = time.time()
    gs.fit(tr["text"], tr["class"], groups=tr["skel"].values)
    best_C = gs.best_params_["C"]
    print(f"\nEn iyi C={best_C}  (CV makro F1 = {gs.best_score_:.4f}, {time.time() - t:.0f} sn)")

# ---------- 2) TRAIN ile eğit, TEST'te yalnızca bir kez değerlendir ----------
model = make_model(best_C).fit(tr["text"], tr["class"])
pred = model.predict(te["text"])
print(f"\n[Test seti] accuracy={accuracy_score(te['class'], pred):.4f}  makro F1={f1_score(te['class'], pred, average='macro'):.4f}\n")
print(classification_report(te["class"], pred, labels=classes,
                            target_names=[f"{c} ({NAMES[c]})" for c in classes], digits=4))
cm = confusion_matrix(te["class"], pred, labels=classes)
print("Confusion Matrix (satır = gerçek, sütun = tahmin):")
print(pd.DataFrame(cm, index=classes, columns=classes))

fig, ax = plt.subplots(figsize=(8, 7))
ConfusionMatrixDisplay(cm, display_labels=[NAMES[c] for c in classes]).plot(
    ax=ax, xticks_rotation=45, colorbar=False, values_format="d")
plt.tight_layout()
plt.savefig(SONUC / "nlp_confusion_matrix.png", dpi=150)
plt.close()

# ---------- 3) En belirleyici n-gram'lar (yorumlanabilirlik) ----------
pipe = model.pipe_
vocab = pipe.named_steps["tfidf"].get_feature_names_out()
coef = pipe.named_steps["clf"].coef_
rows = []
for i, c in enumerate(pipe.classes_):
    for j in coef[i].argsort()[::-1][:TOP_NGRAM]:
        rows.append({"sinif": c, "ad": NAMES[c], "ngram": vocab[j], "agirlik": round(float(coef[i][j]), 3)})
ng = pd.DataFrame(rows)
ng.to_csv(SONUC / "nlp_ngram_importance.csv", index=False, encoding="utf-8-sig")
print("\nEn belirleyici n-gram'lar (ilk 6):")
for c in pipe.classes_:
    print(f"  {c} ({NAMES[c]:<14}):", " | ".join(repr(x) for x in ng[ng['sinif'] == c]['ngram'].head(6)))

# ---------- 4) KAYDET ----------
joblib.dump({"model": model, "best_C": best_C, "class_names": NAMES}, JOBLIB / "nlp_model_train.joblib")
final = make_model(best_C).fit(all_df["text"], all_df["class"])          # tüm veriyle yeniden eğitim
joblib.dump({"model": final, "best_C": best_C, "class_names": NAMES}, JOBLIB / "nlp_model_final.joblib")
print("\nKaydedildi: nlp_model_train.joblib, nlp_model_final.joblib, nlp_confusion_matrix.png, nlp_ngram_importance.csv")