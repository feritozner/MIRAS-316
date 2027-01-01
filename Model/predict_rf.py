from pathlib import Path

import joblib
import pandas as pd

# payload_features.py YALNIZCA dönüşüm için kullanılır (payload -> sayısal özellik vektörü).
# Sınıflandırma kararını tamamen model verir; kural/çekimserlik katmanı yoktur.
from payload_features import features, decode_info, explain, NAMES as CLASS_NAMES
from paths import JOBLIB
# ---------- AYARLAR ----------
try:
    base = Path(__file__).resolve().parent
except NameError:
    base = Path(".")

MODEL_FILE = JOBLIB / "rf_model_final.joblib"      # istersen "rf_model_train.joblib" yaz
SHOW_MATCHES = False                       # açıklama bölümünü göster (karara etkisi YOK)
LOW_CONFIDENCE = 0.80                     # modelin kendi güveni bunun altındaysa not düş
NAMES = dict(CLASS_NAMES)                 # c0 -> norm ...

# ---------- MODELİ YÜKLE ----------
obj = joblib.load(JOBLIB / MODEL_FILE)
if isinstance(obj, dict):                       # rf_model_final.joblib: model + özellik sırası + sınıf adları
    model, FEATURES = obj["model"], obj["features"]
    NAMES.update(obj.get("class_names", {}))
else:                                           # rf_model_train.joblib: sadece model
    model = obj
    FEATURES = list(getattr(model, "feature_names_in_", []))
print(f"Model yüklendi: {MODEL_FILE}  ({len(FEATURES)} özellik, sınıflar: {list(model.classes_)})")


def predict(payload):
    # 1) DÖNÜŞÜM: payload -> özellik vektörü (eğitimdeki ile aynı kod, aynı sütun sırası)
    feat = features(pd.DataFrame({"payload": [payload]}))[FEATURES]
    # 2) KARAR: yalnızca model
    proba = model.predict_proba(feat)[0]
    order = proba.argsort()[::-1]
    best, conf = model.classes_[order[0]], proba[order[0]]

    print("\n" + "=" * 72)
    print(f"Girdi          : {payload!r}")
    decoded, steps = decode_info(payload)
    print(f"Çözülmüş hali  : {decoded!r}")
    print(f"Çözümleme      : {', '.join(steps) if steps else 'kodlama yok'}")
    print("-" * 72)
    print("Modele giden özellik vektörü:")
    print(feat.T.rename(columns={0: "değer"}).to_string())
    print("-" * 72)
    print(f"MODEL KARARI: {best} ({NAMES.get(best, best)})   güven: %{conf * 100:.1f}")
    print("Olasılıklar (ağaçların oy oranı, kalibre olasılık değildir):")
    for i in order:
        if proba[i] > 0:
            print(f"   {model.classes_[i]} ({NAMES.get(model.classes_[i], '?'):<15}) %{proba[i] * 100:5.1f}")
    if conf < LOW_CONFIDENCE:
        print(f"Not: modelin güveni %{LOW_CONFIDENCE * 100:.0f} altında, tahmin belirsiz.")

    if SHOW_MATCHES:
        print("-" * 72)
        print("Açıklama (yalnızca bilgi; karara etkisi YOK, bunlar modele giren n_*/r_* özelliklerinin kaynağıdır):")
        shown = False
        for t, v in explain(payload).items():
            if v["strong"] or v["weak"]:
                shown = True
                print(f"   {t:<7} skor={v['score']:<5} strong={len(v['strong'])} weak={len(v['weak'])}")
                for p in v["strong"][:3]:
                    print(f"        [strong] {p[:55]}")
                for p in v["weak"][:3]:
                    print(f"        [weak]   {p[:55]}")
        if not shown:
            print("   Hiçbir desen eşleşmedi (skorlar 0).")
    print("=" * 72)


# ---------- ETKİLEŞİMLİ DÖNGÜ ----------
if __name__ == "__main__":
    print("Bir payload yaz ve Enter'a bas. Çıkmak için boş satır veya 'q'.")
    while True:
        try:
            text = input("\npayload> ")
        except EOFError:
            break
        if text.strip().lower() in ("", "q", "quit", "exit"):
            break
        predict(text)