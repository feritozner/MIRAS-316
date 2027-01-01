"""
thesis_evaluation.py - Tez için TÜM modellerin test seti metrikleri (tablo + grafik). Eğitim YAPMAZ, kayıtlı modelleri kullanır.

Modeller : RF, ET, GB, OY (üçünün çoğunluk oyu)            <- train_separate_ml.py (separate_*_train.joblib)
           NLP, FUSION, STACK  (varsa, otomatik eklenir)    <- rf_model_train, nlp_model_train, combined_train
ÖNEMLİ   : Test için *_train.joblib dosyaları kullanılır (yalnız train ile eğitilmiş). *_final.joblib tüm veriyi, yani testi de
           gördüğü için testte KULLANILMAZ; tezde bu modellerle ölçülen skoru raporlama.

Tablolar (sonuclar/tez/):
  thesis_overall_metrics.csv      model başına accuracy, makro/ağırlıklı precision-recall-F1, MCC
  thesis_class_metrics.csv        model x sınıf: destek, TP, FP, FN, TN, precision, recall, F1
  thesis_binary_norm_attack.csv   norm / saldırı ikili görünümü: TP, FP, FN, TN, precision, recall, F1, FPR, FNR
  thesis_no_regex.csv             regex sütunları sıfırlanınca makro F1 (ezber kontrolü)
  tez_sonuclar.xlsx            hepsi tek Excel'de (openpyxl varsa)     tez_tablo_*.tex  LaTeX (jinja2 varsa)
Grafikler (300 dpi PNG): tez_genel_metrikler, tez_f1_sinif, tez_recall_sinif, tez_precision_sinif, tez_tp_fp_fn,
  tez_ikili_fp_fn, tez_regexsiz, tez_cm_<model> (sayı), tez_cm_normalize (satır oranı, tüm modeller)

Çalıştırma sırası: prepare_dataset.py -> train_separate_ml.py (-> train_rf/train_nlp/train_combined) -> thesis_evaluation.py
"""
import warnings

import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, matthews_corrcoef,
                             precision_score, recall_score, ConfusionMatrixDisplay)

from payload_features import NAMES, SCORE_COLS, RATIO_COLS
from paths import COMPLETE, JOBLIB, SONUC

warnings.filterwarnings("ignore")
OUT = SONUC / "tez"
OUT.mkdir(parents=True, exist_ok=True)
DPI = 300
plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": .3, "axes.axisbelow": True})

# ---------- 1) TEST VERİSİ + MODELLER ----------
te = pd.read_csv(COMPLETE / "Complete_Dataset_test.csv")
y = te["class"].values
X = te.drop(columns="class")
RX = [c for c in SCORE_COLS + RATIO_COLS if c in X.columns]
P, P_off = {}, {}                                    # model -> (N, sınıf) olasılık

labels = None
for ad in ("RF", "ET", "GB"):
    f = JOBLIB / f"separate_{ad.lower()}_train.joblib"
    if not f.exists():
        print(f"UYARI: {f.name} yok, {ad} atlandı.")
        continue
    o = joblib.load(f)
    m, fe = o["model"], list(o["features"])
    labels = labels or list(m.classes_)
    assert list(m.classes_) == labels, "Sınıf sıraları uyuşmuyor."
    Xo = X[fe].copy()
    Xo[[c for c in fe if c in RX]] = 0
    P[ad], P_off[ad] = m.predict_proba(X[fe]), m.predict_proba(Xo)
if not P:
    raise SystemExit("Hiç separate_*_train.joblib bulunamadı. Önce train_separate_ml.py'yi çalıştır.")
lab = np.array(labels)


def oy_ver(PP):
    """(model, N, sınıf) -> kazanan indeksi (train_separate_ml.py ile aynı çoğunluk oyu)"""
    M, N, C = PP.shape
    votes = PP.argmax(2)
    counts = (votes[:, :, None] == np.arange(C)).sum(0)
    return (counts + PP.sum(0) / (M + 1)).argmax(1)


pred = {k: lab[p.argmax(1)] for k, p in P.items()}
if len(P) >= 2:
    pred["OY"] = lab[oy_ver(np.stack(list(P.values())))]
    pred_off = {"OY": lab[oy_ver(np.stack(list(P_off.values())))]}
else:
    pred_off = {}
pred_off.update({k: lab[p.argmax(1)] for k, p in P_off.items()})

# NLP / FUSION / STACK (isteğe bağlı)
try:
    from nlp_common import load_split
    _, te_s, _, FEAT, cls = load_split()
    assert len(te_s) == len(te) and list(cls) == labels
    rf = joblib.load(JOBLIB / "rf_model_train.joblib")
    nlp = joblib.load(JOBLIB / "nlp_model_train.joblib")["model"]
    bir = joblib.load(JOBLIB / "combined_train.joblib")
    p_rf, p_nlp = rf.predict_proba(te_s[FEAT]), nlp.predict_proba(te_s["text"])
    stk = bir["stack"].predict_proba(pd.concat(
        [te_s[bir["features"]].reset_index(drop=True), pd.DataFrame(p_nlp, columns=bir["nlp_cols"])], axis=1))
    pred["NLP"] = lab[p_nlp.argmax(1)]
    pred["FUSION"] = lab[(bir["fusion_w"] * p_rf + (1 - bir["fusion_w"]) * p_nlp).argmax(1)]
    pred["STACK"] = lab[stk.argmax(1)]
    print("NLP / FUSION / STACK dahil edildi.")
except Exception as e:                                  # dosyalar yoksa sessizce atla
    print(f"NLP/FUSION/STACK atlandı ({type(e).__name__}: {str(e)[:80]})")

MODELS = list(pred)
SN = {c: NAMES.get(c, c) for c in labels}                # c1 -> sqli ...
print(f"Test: {len(y)} örnek  | modeller: {MODELS}")

# ---------- 2) TABLOLAR ----------
genel, sinif = [], []
for k, pr in pred.items():
    genel.append({"Model": k, "Accuracy": accuracy_score(y, pr),
                  "Makro Precision": precision_score(y, pr, average="macro", zero_division=0),
                  "Makro Recall": recall_score(y, pr, average="macro", zero_division=0),
                  "Makro F1": f1_score(y, pr, average="macro", zero_division=0),
                  "Ağırlıklı F1": f1_score(y, pr, average="weighted", zero_division=0),
                  "MCC": matthews_corrcoef(y, pr)})
    cm = confusion_matrix(y, pr, labels=labels)
    tp = np.diag(cm)
    fp = cm.sum(0) - tp
    fn = cm.sum(1) - tp
    tn = cm.sum() - tp - fp - fn
    prec = np.divide(tp, tp + fp, out=np.zeros(len(tp)), where=(tp + fp) > 0)
    rec = np.divide(tp, tp + fn, out=np.zeros(len(tp)), where=(tp + fn) > 0)
    f1 = np.divide(2 * prec * rec, prec + rec, out=np.zeros(len(tp)), where=(prec + rec) > 0)
    for i, c in enumerate(labels):
        sinif.append({"Model": k, "Sınıf": f"{c} ({SN[c]})", "Sınıf adı": SN[c], "Destek": int(cm[i].sum()),
                      "TP": int(tp[i]), "FP": int(fp[i]), "FN": int(fn[i]), "TN": int(tn[i]),
                      "Precision": prec[i], "Recall": rec[i], "F1": f1[i]})
genel = pd.DataFrame(genel).set_index("Model")
sinif = pd.DataFrame(sinif)

# Norm / saldırı ikili görünümü (WAF açısından: FP = yanlış alarm, FN = kaçırılan saldırı)
ikili = []
yb = y != "c0"
for k, pr in pred.items():
    pb = pr != "c0"
    tp, fn = int((yb & pb).sum()), int((yb & ~pb).sum())
    fp, tn = int((~yb & pb).sum()), int((~yb & ~pb).sum())
    pre, rec = tp / max(tp + fp, 1), tp / max(tp + fn, 1)
    ikili.append({"Model": k, "TP (yakalanan saldırı)": tp, "FN (kaçırılan saldırı)": fn, "FP (yanlış alarm)": fp,
                  "TN (doğru norm)": tn, "Precision": pre, "Recall": rec, "F1": 2 * pre * rec / max(pre + rec, 1e-12),
                  "FPR": fp / max(fp + tn, 1), "FNR": fn / max(fn + tp, 1)})
ikili = pd.DataFrame(ikili).set_index("Model")

reg = pd.DataFrame({"Makro F1 (normal)": {k: genel.loc[k, "Makro F1"] for k in pred_off},
                    "Makro F1 (regex sütunları sıfır)": {k: f1_score(y, pr, average="macro", zero_division=0) for k, pr in pred_off.items()}})
reg["Düşüş"] = reg.iloc[:, 0] - reg.iloc[:, 1]
reg.index.name = "Model"

genel.round(4).to_csv(OUT / "thesis_overall_metrics.csv", encoding="utf-8-sig")
sinif.round(4).to_csv(OUT / "thesis_class_metrics.csv", index=False, encoding="utf-8-sig")
ikili.round(4).to_csv(OUT / "thesis_binary_norm_attack.csv", encoding="utf-8-sig")
reg.round(4).to_csv(OUT / "thesis_no_regex.csv", encoding="utf-8-sig")
try:
    with pd.ExcelWriter(OUT / "tez_sonuclar.xlsx") as xw:
        genel.round(4).to_excel(xw, sheet_name="Genel")
        sinif.round(4).to_excel(xw, sheet_name="Sinif_metrikleri", index=False)
        for k in MODELS:
            sinif[sinif["Model"] == k].drop(columns=["Model", "Sınıf adı"]).round(4).to_excel(xw, sheet_name=f"{k}"[:31], index=False)
        ikili.round(4).to_excel(xw, sheet_name="Norm_Saldiri")
        reg.round(4).to_excel(xw, sheet_name="Regexsiz")
except Exception as e:
    print(f"Excel yazılamadı ({type(e).__name__}); CSV dosyaları yazıldı. (pip install openpyxl)")
try:
    genel.round(4).to_latex(OUT / "tez_tablo_genel.tex", float_format="%.4f")
    for k in MODELS:
        sinif[sinif["Model"] == k].drop(columns=["Model", "Sınıf adı"]).round(4).to_latex(OUT / f"tez_tablo_{k}.tex", index=False, float_format="%.4f")
except Exception as e:
    print(f"LaTeX yazılamadı ({type(e).__name__}); gerekirse pip install jinja2")

pd.set_option("display.width", 200, "display.max_columns", 30)
print("\n=========== GENEL METRİKLER ===========\n", genel.round(4).to_string())
for k in MODELS:
    print(f"\n--- {k}: sınıf bazlı ---")
    print(sinif[sinif["Model"] == k].drop(columns=["Model", "Sınıf adı"]).round(4).to_string(index=False))
print("\n=========== NORM / SALDIRI (ikili) ===========\n", ikili.round(4).to_string())
print("\n=========== REGEX SÜTUNLARI SIFIR ===========\n", reg.round(4).to_string())

# ---------- 3) GRAFİKLER ----------
snames = [SN[c] for c in labels]


def kaydet(fig, ad):
    fig.tight_layout()
    fig.savefig(OUT / f"{ad}.png", dpi=DPI)
    plt.close(fig)


def grouped(metric, ad, baslik):
    w = sinif.pivot(index="Sınıf adı", columns="Model", values=metric).loc[snames, MODELS]
    fig, ax = plt.subplots(figsize=(11, 5))
    w.plot.bar(ax=ax, width=.82, edgecolor="black", linewidth=.4)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel(metric)
    ax.set_xlabel("Saldırı sınıfı")
    ax.set_title(baslik)
    ax.tick_params(axis="x", rotation=30)
    ax.legend(title="Model", ncol=min(len(MODELS), 7), fontsize=8)
    kaydet(fig, ad)


grouped("F1", "tez_f1_sinif", "Sınıf bazlı F1 skoru (test seti)")
grouped("Recall", "tez_recall_sinif", "Sınıf bazlı Recall (duyarlılık) (test seti)")
grouped("Precision", "tez_precision_sinif", "Sınıf bazlı Precision (kesinlik) (test seti)")

# Genel metrikler
fig, ax = plt.subplots(figsize=(10, 5))
g = genel[["Accuracy", "Makro Precision", "Makro Recall", "Makro F1", "Ağırlıklı F1"]]
g.plot.bar(ax=ax, width=.82, edgecolor="black", linewidth=.4)
lo = max(0.0, float(g.values.min()) - 0.05)
ax.set_ylim(lo, 1.005)
ax.set_ylabel("Skor")
ax.set_title("Modellerin genel test metrikleri")
ax.tick_params(axis="x", rotation=0)
ax.legend(fontsize=8, ncol=5, loc="lower center")
for cont in ax.containers:
    ax.bar_label(cont, fmt="%.3f", fontsize=6, rotation=90, padding=2)
kaydet(fig, "tez_genel_metrikler")

# TP / FP / FN (sınıf bazlı, log ölçek: norm sınıfı çok büyük)
fig, axes = plt.subplots(1, 3, figsize=(17, 5), sharey=True)
for ax, m, renk in zip(axes, ("TP", "FP", "FN"), ("#2e7d32", "#ef6c00", "#c62828")):
    w = sinif.pivot(index="Sınıf adı", columns="Model", values=m).loc[snames, MODELS]
    w.plot.bar(ax=ax, width=.82, edgecolor="black", linewidth=.4, legend=(m == "TP"))
    ax.set_yscale("symlog")
    ax.set_title({"TP": "TP (doğru yakalanan)", "FP": "FP (yanlış alarm)", "FN": "FN (kaçırılan)"}[m])
    ax.set_xlabel("Sınıf")
    ax.tick_params(axis="x", rotation=40)
axes[0].set_ylabel("Örnek sayısı (symlog ölçek)")
fig.suptitle("Sınıf bazlı TP / FP / FN sayıları (test seti)")
kaydet(fig, "tez_tp_fp_fn")

# Norm/saldırı ikili: kaçırılan saldırı ve yanlış alarm
fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
ikili[["FN (kaçırılan saldırı)", "FP (yanlış alarm)"]].plot.bar(ax=axes[0], color=["#c62828", "#ef6c00"], edgecolor="black", linewidth=.4)
axes[0].set_title("Kaçırılan saldırı (FN) ve yanlış alarm (FP) sayısı")
axes[0].set_ylabel("Örnek sayısı")
ikili[["FNR", "FPR"]].plot.bar(ax=axes[1], color=["#c62828", "#ef6c00"], edgecolor="black", linewidth=.4)
axes[1].set_title("FNR (kaçırma oranı) ve FPR (yanlış alarm oranı)")
axes[1].set_ylabel("Oran")
for ax in axes:
    ax.tick_params(axis="x", rotation=0)
    for cont in ax.containers:
        ax.bar_label(cont, fmt="%.0f" if ax is axes[0] else "%.4f", fontsize=7, padding=2)
kaydet(fig, "tez_ikili_fp_fn")

# Regex sütunları sıfır (ezber kontrolü)
fig, ax = plt.subplots(figsize=(8, 4.5))
reg.iloc[:, :2].plot.bar(ax=ax, width=.7, edgecolor="black", linewidth=.4, color=["#1565c0", "#9e9e9e"])
ax.set_ylim(max(0.0, float(reg.iloc[:, :2].values.min()) - 0.1), 1.005)
ax.set_ylabel("Makro F1")
ax.set_title("Regex skor sütunları sıfırlanınca makro F1 (ezber kontrolü)")
ax.tick_params(axis="x", rotation=0)
for cont in ax.containers:
    ax.bar_label(cont, fmt="%.3f", fontsize=8, padding=2)
kaydet(fig, "tez_regexsiz")

# Karmaşıklık matrisleri: her model için sayı, hepsi bir arada satır-normalize
for k, pr in pred.items():
    fig, ax = plt.subplots(figsize=(8, 7))
    ConfusionMatrixDisplay(confusion_matrix(y, pr, labels=labels), display_labels=snames).plot(
        ax=ax, xticks_rotation=45, colorbar=False, values_format="d", cmap="Blues")
    ax.grid(False)
    ax.set_title(f"{k} - karmaşıklık matrisi (test seti)")
    ax.set_xlabel("Tahmin edilen sınıf")
    ax.set_ylabel("Gerçek sınıf")
    kaydet(fig, f"tez_cm_{k}")

n = len(MODELS)
cols = 2 if n <= 4 else 3
rows = int(np.ceil(n / cols))
fig, axes = plt.subplots(rows, cols, figsize=(7 * cols, 6.2 * rows), squeeze=False)
for ax, (k, pr) in zip(axes.ravel(), pred.items()):
    ConfusionMatrixDisplay(confusion_matrix(y, pr, labels=labels, normalize="true"), display_labels=snames).plot(
        ax=ax, xticks_rotation=45, colorbar=False, values_format=".2f", cmap="Blues")
    ax.grid(False)
    ax.set_title(f"{k}  (makro F1={genel.loc[k, 'Makro F1']:.4f})")
for ax in axes.ravel()[n:]:
    ax.axis("off")
fig.suptitle("Satır-normalize karmaşıklık matrisleri (her satır = gerçek sınıfın recall dağılımı)")
kaydet(fig, "tez_cm_normalize")

print(f"\nBitti. Tüm tablolar ve grafikler: {OUT}")