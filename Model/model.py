"""
model.py  -  RF + ExtraTrees + GradBoost topluluğu, batch (toplu) destekli

    from .model import predict, predict_batch
    predict("' OR 1=1 --")                 ->  ("sqli", 0.97)
    predict_batch(["a", "' OR 1=1 --"])    ->  [("norm", 0.99), ("sqli", 0.97)]

Dönüş: (saldırı_türü, güven)   tür: norm | sqli | xss | cmdi | path-traversal | nosqli | ssti-csti | xxe
                               güven: 0-1 arası (yüzdeye çevirmek için *100)

GÜVEN NASIL HESAPLANIYOR (çoğunluk oyu):
  1) 3 model (RF, ET, GB) kendi en yüksek olasılıklı sınıfına OY verir.
  2) En çok oy alan sınıf kazanır. Eşitlikte (1-1-1), 3 modelin o sınıfa verdiği olasılıkların toplamı yüksek olan kazanır.
  3) güven = (kazanana oy veren model sayısı / 3)  x  (kazanana oy verenlerin o sınıfa verdiği olasılıkların ortalaması)
     Örn: 3/3 oy, ortalama 0.98 -> 0.98 | 2/3 oy, ortalama 0.90 -> 0.60 | 1/3 oy, ortalama 0.60 -> 0.20
  Not: oylar kalibre olasılık değildir; "kesinlik" değil "tutarlılık" göstergesidir. 3 modelde 2/3 oyun üst sınırı 0.667'dir.

NLP KALDIRILDI: karakter n-gram NLP modeli zararsız dolguyla seyreliyordu (100 karakterlik dolguda yakalama %84 -> %17).
Yerine aynı sayısal özellikleri kullanan üç farklı ağaç algoritması geldi (train_ensemble_ml.py eğitir).

GEREKENLER: ensemble_<MODE>.joblib (train_ensemble_ml.py), payload_features.py (modelin eğitildiği AYNI sürüm), rules.py (RULE_LABELS),
            scikit-learn, pandas, numpy, joblib, threadpoolctl  (requirements.txt)

HIZ:
  - Tüm hesap batch: N değer için 1 özellik çıkarımı + 3 model çağrısı (eskiden N kez).
  - Oylama numpy ile vektörize.
  - Modeller tek thread'e sabitlendi (paralelliği process pool sağlıyor), n_jobs=-1 thread patlamasını önler.
  - İsteğe bağlı cascade (FAST_NORM): RF çok eminse ET/GB atlanır. Varsayılan KAPALI.
"""
import os
from collections import Counter  # noqa: F401  (eski kodla uyumluluk için)
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

try:                                              # paket içinde:  from .model import predict
    from .rules import RULE_LABELS
    from .payload_features import features, NAMES as _NAMES
except ImportError:                               # tek başına çalıştırma / aynı klasörden import
    from payload_features import features, NAMES as _NAMES
    try:
        from rules import RULE_LABELS
    except ImportError:
        RULE_LABELS = []

BENIGN = "norm"
LABELS = [BENIGN, "sqli", "xss", "cmdi", "path-traversal", "xxe", "ssti-csti", "nosqli", *RULE_LABELS]
METHODS = ("RF", "ET", "GB")

# ---------- AYARLAR ----------
try:
    base = Path(__file__).resolve().parent
except NameError:
    base = Path(".")

MODE = os.environ.get("PAYLOAD_MODEL_MODE", "final")   # "final": tüm veriyle eğitilmiş | "train": yalnız train ile eğitilmiş
CHUNK = 256               # tek seferde işlenecek en fazla değer (bellek sınırı)
MMAP = "r"                # büyük numpy dizilerini worker süreçler arasında paylaşır; sorun çıkarırsa None yap
FAST_NORM = None          # örn. 0.995: RF'nin "norm" olasılığı bunu geçerse ET/GB atlanır (None = kapalı)

# Paralelliği process pool sağlıyor; BLAS/OpenMP thread'leri 1'e sabitle
threadpool_limits(1)


def _find(name):
    """Model dosyasını sırayla şu klasörlerde ara: model.py'nin yanı, ./joblib, ../joblib"""
    for d in (base, base / "joblib", base.parent / "joblib"):
        if (d / name).exists():
            return d / name
    raise FileNotFoundError(f"{name} bulunamadı ({base}, {base / 'joblib'}). Önce train_ensemble_ml.py'yi çalıştır.")


def _load(path):
    if MMAP:
        try:
            return joblib.load(path, mmap_mode=MMAP)
        except Exception:
            pass
    return joblib.load(path)


def _single_thread(model):
    """n_jobs=-1 olan modeller her predict_proba çağrısında thread havuzu açar; 1'e indir."""
    try:
        params = {k: 1 for k in model.get_params(deep=True) if k == "n_jobs" or k.endswith("__n_jobs")}
        if params:
            model.set_params(**params)
    except Exception:
        pass
    return model


# ---------- MODELLERİ BİR KEZ YÜKLE ----------
_obj = _load(_find(f"ensemble_{MODE}.joblib"))
_models = {k: _single_thread(_obj["models"][k]) for k in METHODS}
_FEATURES = list(_obj["features"])
_NAMES = {**_NAMES, **_obj.get("class_names", {})}
_CLASSES = list(_models["RF"].classes_)
assert all(list(m.classes_) == _CLASSES for m in _models.values()), "Modellerin sınıf sıraları uyuşmuyor, yeniden eğit."
_IDX = {c: i for i, c in enumerate(_CLASSES)}
_BENIGN_CLASS = next((c for c in _CLASSES if _NAMES.get(c, c) == BENIGN), None)


# ---------- HESAPLAMA ----------
def _vote(P: np.ndarray) -> list[tuple[str, float]]:
    """P: (model, N, sınıf) olasılıkları -> N adet (tür, güven). Çoğunluk oyu, eşitlikte olasılık toplamı."""
    M, N, C = P.shape
    arg = P.argmax(axis=2)                                   # her modelin oyu: (M, N)
    votes = (arg[:, :, None] == np.arange(C)).sum(axis=0)    # (N, C) sınıf başına oy
    score = votes + P.sum(axis=0) / (M + 1)                  # oy esas; olasılık toplamı yalnız eşitlik bozar
    win = score.argmax(axis=1)
    idx = np.arange(N)
    agree = arg == win[None, :]                              # kazanana oy verenler
    mean_agree = (P[:, idx, win] * agree).sum(axis=0) / agree.sum(axis=0)
    conf = votes[idx, win] / M * mean_agree
    return [(_NAMES.get(_CLASSES[w], _CLASSES[w]), round(float(c), 4)) for w, c in zip(win, conf)]


def _predict_chunk(payloads: list[str]) -> list[tuple[str, float]]:
    feat = features(pd.DataFrame({"payload": payloads}))[_FEATURES]
    p_rf = _models["RF"].predict_proba(feat)
    n = len(payloads)

    # İsteğe bağlı cascade: RF "norm"dan çok eminse ET/GB'yi çalıştırma
    out: list = [None] * n
    rest = np.arange(n)
    if FAST_NORM is not None and _BENIGN_CLASS is not None:
        pb = p_rf[:, _IDX[_BENIGN_CLASS]]
        sure = pb >= FAST_NORM
        for i in np.flatnonzero(sure):
            out[i] = (BENIGN, round(float(pb[i]), 4))
        rest = np.flatnonzero(~sure)
        if rest.size == 0:
            return out

    X = feat.iloc[rest]
    P = np.stack([p_rf[rest], _models["ET"].predict_proba(X), _models["GB"].predict_proba(X)])
    for i, r in zip(rest, _vote(P)):
        out[i] = r
    return out


def predict_batch(payloads) -> list[tuple[str, float]]:
    """payload listesi -> [(saldırı_türü, 0-1 güven), ...] (aynı sırada). Boş/None/yalnız boşluk -> ("norm", 1.0)"""
    texts = ["" if p is None else str(p) for p in payloads]
    out: list = [(BENIGN, 1.0)] * len(texts)
    dolu = [i for i, t in enumerate(texts) if t.strip()]
    for s in range(0, len(dolu), CHUNK):
        ids = dolu[s:s + CHUNK]
        for i, r in zip(ids, _predict_chunk([texts[i] for i in ids])):
            out[i] = r
    return out


def predict(payload) -> tuple[str, float]:
    """tek payload -> (saldırı_türü, 0-1 güven)  (eski API)"""
    return predict_batch([payload])[0]


def predict_detail(payload) -> dict:
    """Hata ayıklama: {"tur", "guven", "oy", "yontemler": {"RF": (tür, olasılık), ...}}  (cascade uygulanmaz)"""
    text = "" if payload is None else str(payload)
    if not text.strip():
        return {"tur": BENIGN, "guven": 1.0, "oy": "-", "yontemler": {}}
    feat = features(pd.DataFrame({"payload": [text]}))[_FEATURES]
    P = np.stack([_models[k].predict_proba(feat) for k in METHODS])
    tur, guven = _vote(P)[0]
    nm = lambda i: _NAMES.get(_CLASSES[int(i)], _CLASSES[int(i)])
    return {"tur": tur, "guven": guven,
            "oy": f"{sum(1 for k in range(len(METHODS)) if nm(P[k, 0].argmax()) == tur)}/{len(METHODS)}",
            "yontemler": {k: (nm(P[i, 0].argmax()), round(float(P[i, 0].max()), 4)) for i, k in enumerate(METHODS)}}


def warmup() -> None:
    """Worker süreç açılışında çağır: ilk gerçek istek yavaş kalmasın."""
    predict_batch(["warmup", "' OR 1=1 --"])