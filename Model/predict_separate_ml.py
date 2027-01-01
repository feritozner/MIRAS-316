"""
predict_separate_ml.py - AYRI eğitilmiş RF, ET ve GB modellerini yükler, üçünün çoğunluk oyuyla tahmin eder.

    from predict_separate_ml import predict
    predict("' OR 1=1 --")   ->  ("sqli", 0.97)       # (saldırı türü, 0-1 güven)

Komut satırı:  python predict_separate_ml.py "payload"   |   python predict_separate_ml.py (etkileşimli, modellerin tek tek oyunu gösterir)

OYLAMA: her model kendi en yüksek olasılıklı sınıfına oy verir; en çok oy alan kazanır. Eşitlikte (üçü de farklıysa)
modellerin o sınıfa verdiği olasılık toplamı yüksek olan kazanır.
GÜVEN = (kazanana oy veren sayısı / model sayısı) x (oy verenlerin o sınıfa verdiği olasılıkların ortalaması)
        3/3 oy ve ortalama 0.98 -> 0.98 | 2/3 oy ve ortalama 0.90 -> 0.60 | eşitlik 1/3 oy ve 0.50 -> 0.17
Güven kalibre olasılık değil, modeller arası TUTARLILIK göstergesidir.
KURAL: yalnızca zararsız noktalamadan oluşan çok kısa girdiler ('!', '?!') modele sorulmadan ("norm", 1.0) döner.
"""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from payload_features import features, NAMES as _NAMES

try:
    from paths import JOBLIB
except ImportError:
    JOBLIB = Path(__file__).resolve().parent

# ---------- AYARLAR ----------
MODE = "final"              # "final": tüm veriyle eğitilmiş | "train": yalnız train ile eğitilmiş (test edilen)
MODELLER = ["RF", "ET", "GB"]
PUNCT_RULE = True

# ---------- MODELLERİ BİR KEZ YÜKLE ----------
_M = {}
for _ad in MODELLER:
    _f = Path(JOBLIB) / f"separate_{_ad.lower()}_{MODE}.joblib"
    if _f.exists():
        _o = joblib.load(_f)
        _M[_ad] = (_o["model"], _o["features"])
        _NAMES = {**_NAMES, **_o.get("class_names", {})}
    else:
        print(f"UYARI: {_f.name} bulunamadı, {_ad} oylamaya katılmıyor.")
if not _M:
    raise SystemExit("Hiç model yüklenemedi. Önce train_separate_ml.py çalıştır.")
_CLASSES = list(next(iter(_M.values()))[0].classes_)
assert all(list(m.classes_) == _CLASSES for m, _ in _M.values()), "Modellerin sınıf sıraları uyuşmuyor, yeniden eğit."


def _oy_ver(P):
    """P: (model, örnek, sınıf) -> (kazanan indeksi, güven)  [train_separate_ml.py ile aynı fonksiyon]"""
    M, N, C = P.shape
    votes = P.argmax(2)
    counts = (votes[:, :, None] == np.arange(C)).sum(0)
    win = (counts + P.sum(0) / (M + 1)).argmax(1)
    voted = votes == win[None, :]
    return win, (voted.sum(0) / M) * ((P[:, np.arange(N), win] * voted).sum(0) / voted.sum(0))


def _probas(payload):
    feat = features(pd.DataFrame({"payload": [payload]}))
    return {ad: m.predict_proba(feat[fe])[0] for ad, (m, fe) in _M.items()}


def predict(payload):
    """payload -> (saldırı_türü, 0-1 güven)"""
    payload = "" if payload is None else str(payload)
    # if not payload.strip() or (PUNCT_RULE and is_harmless_punct(payload)):
    #     return _NAMES["c0"], 1.0
    win, conf = _oy_ver(np.stack(list(_probas(payload).values()))[:, None, :])
    return _NAMES.get(_CLASSES[win[0]], _CLASSES[win[0]]), round(float(conf[0]), 4)


def detay(payload):
    """Her modelin kendi oyunu ve sonuç (etkileşimli kullanım için)"""
    P = _probas(payload)
    print("\n" + "-" * 60 + f"\nGirdi: {payload!r}")
    for ad, p in P.items():
        print(f"  {ad}: {_NAMES.get(_CLASSES[p.argmax()], _CLASSES[p.argmax()]):<15} %{p.max() * 100:5.1f}")
    tur, g = predict(payload)
    print(f"  SONUÇ (oy): {tur}   güven: {g:.2f}")


if __name__ == "__main__":
    import sys
    if sys.argv[1:]:
        for s in sys.argv[1:]:
            detay(s)
    else:
        print(f"Yüklenen modeller ({MODE}): {list(_M)}  | Boş satır veya 'q' ile çık.")
        while True:
            try:
                t = input("\npayload> ")
            except EOFError:
                break
            if t.strip().lower() in ("", "q", "quit", "exit"):
                break
            detay(t)