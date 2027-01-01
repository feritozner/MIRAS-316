"""
predict_compare.py  -  Karşılaştırmalı tahmin
Aynı payload'ı dört yöntemle tahmin eder ve yan yana gösterir:
  RF      : regex/yapısal özelliklerle Random Forest      (rf_model_*.joblib, train_rf.py)
  NLP     : karakter n-gram TF-IDF + Logistic Regression  (nlp_model_*.joblib, train_nlp.py)
  FUSION  : w * P_rf + (1-w) * P_nlp                      (combined_*.joblib, train_combined.py)
  STACK   : RF + NLP olasılıkları ek özellik olarak       (combined_*.joblib, train_combined.py)

Kullanım:
  python predict_compare.py                      # etkileşimli döngü
  python predict_compare.py "payload1" "payload2"  # komut satırından
  python predict_compare.py --file payloadlar.txt  # her satır bir payload
"""
import sys
from pathlib import Path

import joblib
import pandas as pd

from payload_features import features, decode, explain, NAMES as CLASS_NAMES
from paths import JOBLIB 
# ---------- AYARLAR ----------
try:
    base = Path(__file__).resolve().parent
except NameError:
    base = Path(".")

MODE = "final"                 # "final": tüm veriyle eğitilmiş | "train": yalnız train ile eğitilmiş (test edilen)
SHOW_FEATURES = False          # modele giden sayısal vektörü göster
SHOW_MATCHES = False           # tetiklenen regex desenlerini göster
LOW_CONFIDENCE = 0.85
NAMES = dict(CLASS_NAMES)

RF_FILE = f"rf_model_{MODE}.joblib"
NLP_FILE = f"nlp_model_{MODE}.joblib"
BIR_FILE = f"combined_{MODE}.joblib"

# ---------- MODELLERİ YÜKLE ----------
obj = joblib.load(JOBLIB / RF_FILE)
if isinstance(obj, dict):
    rf, RF_FEATURES = obj["model"], obj["features"]
    NAMES.update(obj.get("class_names", {}))
else:
    rf, RF_FEATURES = obj, list(getattr(obj, "feature_names_in_", []))

nlp = joblib.load(JOBLIB / NLP_FILE)["model"]
pack = joblib.load(JOBLIB / BIR_FILE)
stack = pack["stack"]
STACK_FEATURES, NLP_COLS, W = pack["features"], pack["nlp_cols"], pack["fusion_w"]
NAMES.update(pack.get("class_names", {}))
CLASSES = list(rf.classes_)
assert CLASSES == list(nlp.classes_) == list(stack.classes_), "Modellerin sınıf sıraları uyuşmuyor, yeniden eğit."
print(f"Modeller yüklendi ({MODE}): {RF_FILE}, {NLP_FILE}, {BIR_FILE}  | sınıflar: {CLASSES}  | fusion w(RF)={W:.2f}")


def predict_all(payload):
    """Dört yöntemin olasılık vektörlerini döndürür: {model_adı: ndarray}"""
    feat = features(pd.DataFrame({"payload": [payload]}))
    p_rf = rf.predict_proba(feat[RF_FEATURES])[0]
    p_nlp = nlp.predict_proba([decode(payload)])[0]
    stack_X = pd.concat([feat[STACK_FEATURES].reset_index(drop=True), pd.DataFrame([p_nlp], columns=NLP_COLS)], axis=1)
    return feat, {"RF": p_rf, "NLP": p_nlp, "FUSION": W * p_rf + (1 - W) * p_nlp, "STACK": stack.predict_proba(stack_X)[0]}


def label(c):
    return f"{c} ({NAMES.get(c, '?')})"


def predict(payload):
    feat, P = predict_all(payload)
    best = {k: CLASSES[v.argmax()] for k, v in P.items()}

    print("\n" + "=" * 78)
    print(f"Girdi          : {payload!r}")
    print(f"Çözülmüş hali  : {decode(payload)!r}")
    if SHOW_FEATURES:
        print("-" * 78)
        print(feat.T.rename(columns={0: "değer"}).to_string())
    print("-" * 78)
    print(f"{'Yöntem':<8} {'Tahmin':<24} {'Güven':>8}")
    for k, v in P.items():
        print(f"{k:<8} {label(best[k]):<24} %{v.max() * 100:6.1f}{'   <-- düşük güven' if v.max() < LOW_CONFIDENCE else ''}")

    print("-" * 78)
    print("Olasılıklar (%):")
    tbl = pd.DataFrame({k: (v * 100).round(1) for k, v in P.items()}, index=[label(c) for c in CLASSES])
    print(tbl[(tbl > 0).any(axis=1)].to_string())

    print("-" * 78)
    uniq = set(best.values())
    if len(uniq) == 1:
        print(f"SONUÇ: dört yöntem de aynı sınıfı söylüyor -> {label(best['RF'])}")
    else:
        print("SONUÇ: yöntemler ANLAŞMIYOR:")
        for c in uniq:
            print(f"   {label(c):<24} <- {', '.join(k for k, b in best.items() if b == c)}")
        if best["RF"] != best["NLP"]:
            print("   (RF ile NLP ayrışıyor: bu girdi karar sınırına yakın ya da eğitim verisinde az temsil ediliyor.)")

    if SHOW_MATCHES:
        print("-" * 78)
        ex = explain(payload)
        hit = False
        for t, v in ex.items():
            if v["strong"] or v["weak"]:
                hit = True
                print(f"   {t:<7} skor={v['score']:<5} strong={v['strong'][:4]}  weak={v['weak'][:4]}")
        if not hit:
            print("   Hiçbir regex deseni tetiklenmedi.")
    print("=" * 78)


# ---------- GİRİŞ ----------
if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--file":
        for line in Path(args[1]).read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip():
                predict(line)
    elif args:
        for a in args:
            predict(a)
    else:
        print("Bir payload yaz ve Enter'a bas. Çıkmak için boş satır veya 'q'.")
        while True:
            try:
                text = input("\npayload> ")
            except EOFError:
                break
            if text.strip().lower() in ("", "q", "quit", "exit"):
                break
            predict(text)
