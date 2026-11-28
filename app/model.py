"""
model.py  -  RF + ExtraTrees + GradBoost topluluğu, batch (toplu) destekli.
Yalnızca worker süreçlerde import edilir (engine.py üzerinden).

    predict_batch(["a", "' OR 1=1 --"])
    -> [[("norm", 0.99)], [("sqli", 0.99)]]

    predict_batch(["asd' or '1'='1' -- /../../../../../etc/passwd -- asd-- {{7*7}}"])
    -> [[("ssti-csti", 0.9786), ("sqli", 0.9786), ("path-traversal", 0.9786)]]

Dönüş: Her girdi için [(saldırı_türü, güven), ...] listesi.

GÜVEN VE ÇOKLU SALDIRI (POLYGLOT) HESABI:
  1) Saldırı vs Norm kararı: Her model için toplam saldırı olasılığı P(saldırı) = 1 - P(norm) hesaplanır.
     Böylece tek bir girdide birden fazla saldırı türü (örn. SQLi + yorum içinde Path Traversal + SSTI)
     bulunduğunda olasılık sınıflar arasında bölünse bile toplam saldırı olasılığı düşmez.
  2) güven = (saldırı diyen model sayısı / 3) x (saldırı diyen modellerin ortalama P(saldırı) değeri).
  3) Saldırı tespit edilen girdide; en yüksek skoru alan ana sınıfa ek olarak, herhangi bir modelin 1. sıraya
     koyduğu veya model olasılığı + güçlü desen skoru (n_*) ile doğrulanan tüm saldırı türleri döndürülür.
"""
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from .labels import BENIGN
from .payload_features import features, NAMES as _NAMES

METHODS = ("RF", "ET", "GB")
_SCORE_COL = {
    "sqli": "n_sqli",
    "xss": "n_xss",
    "cmdi": "n_cmdi",
    "path-traversal": "n_path",
    "nosqli": "n_nosqli",
    "ssti-csti": "n_ssti",
    "xxe": "n_xxe",
}

# ---------- AYARLAR ----------
BASE = Path(__file__).resolve().parent
MODE = os.environ.get("PAYLOAD_MODEL_MODE", "final")   # "final": tüm veriyle eğitilmiş | "train": yalnız train ile eğitilmiş
CHUNK = 256               # tek seferde işlenecek en fazla değer (bellek sınırı)
MMAP = "r"                # büyük numpy dizilerini worker süreçler arasında paylaşır; sorun çıkarırsa None yap
FAST_NORM = None          # örn. 0.995: RF'nin "norm" olasılığı bunu geçerse ET/GB atlanır (None = kapalı)

# Paralelliği process pool sağlıyor; BLAS/OpenMP thread'leri 1'e sabitle
threadpool_limits(1)


def _find(name):
    """Model dosyasını sırayla şu klasörlerde ara: model.py'nin yanı, ./joblib, ../joblib"""
    for d in (BASE, BASE / "joblib", BASE.parent / "joblib"):
        if (d / name).exists():
            return d / name
    raise FileNotFoundError(f"{name} bulunamadı ({BASE}, {BASE / 'joblib'}). Önce Egitim_topluluk.py'yi çalıştır.")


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
_obj = _load(_find(f"topluluk_{MODE}.joblib"))
_models = {k: _single_thread(_obj["models"][k]) for k in METHODS}
_FEATURES = list(_obj["features"])
_NAMES = {**_NAMES, **_obj.get("class_names", {})}
_CLASSES = list(_models["RF"].classes_)
assert all(list(m.classes_) == _CLASSES for m in _models.values()), "Modellerin sınıf sıraları uyuşmuyor, yeniden eğit."
_CLASS_LABELS = [_NAMES.get(c, c) for c in _CLASSES]
_IDX = {c: i for i, c in enumerate(_CLASSES)}
_BENIGN_CLASS = next((c for c in _CLASSES if _NAMES.get(c, c) == BENIGN), None)
_BENIGN_IDX = _IDX[_BENIGN_CLASS] if _BENIGN_CLASS is not None else 0
_ATK_INDICES = [i for i in range(len(_CLASSES)) if i != _BENIGN_IDX]


# ---------- HESAPLAMA ----------
def _vote(P: np.ndarray, feat_sub: pd.DataFrame) -> list[list[tuple[str, float]]]:
    """P: (model, N, sınıf) olasılıkları, feat_sub: (N, özellik) -> N adet [(tür, güven), ...] listesi."""
    M, N, C = P.shape
    arg = P.argmax(axis=2)                                   # her modelin 1. sınıfı: (M, N)
    p_norm = P[:, :, _BENIGN_IDX]                            # (M, N)
    p_atk = 1.0 - p_norm                                     # toplam saldırı olasılığı: (M, N)

    # Bir modelin "saldırı" oyu: ya 1. sınıfı norm değildir ya da toplam saldırı olasılığı > 0.5'tir
    atk_vote = (arg != _BENIGN_IDX) | (p_atk > 0.5)          # (M, N)
    n_atk = atk_vote.sum(axis=0)                             # (N,)

    # Sınıf bazında oylar ve ortalama olasılıklar
    votes = (arg[:, :, None] == np.arange(C)).sum(axis=0)    # (N, C)
    mean_p = P.mean(axis=0)                                  # (N, C)
    score = votes + P.sum(axis=0) / (M + 1)

    out: list[list[tuple[str, float]]] = []
    for i in range(N):
        k = int(n_atk[i])
        if k == 0:
            out.append([(BENIGN, round(float(p_norm[:, i].mean()), 4))])
            continue

        # Saldırı güveni: saldırı diyen modellerin oranı x ortalama toplam saldırı olasılıkları
        conf = round(float((k / M) * p_atk[atk_vote[:, i], i].mean()), 4)

        # En güçlü saldırı sınıfı her zaman ilk sırada yer alır
        best_atk = max(_ATK_INDICES, key=lambda c: float(score[i, c]))
        row = feat_sub.iloc[i]
        picked = [best_atk]

        for c in sorted(_ATK_INDICES, key=lambda c: float(score[i, c]), reverse=True):
            if c == best_atk:
                continue
            lb = _CLASS_LABELS[c]
            col = _SCORE_COL.get(lb)
            pat_score = float(row[col]) if col and col in row else 0.0
            mp = float(mean_p[i, c])
            # İkincil saldırı türü ekleme koşulları:
            # - En az bir model bu saldırı türüne 1. sıradan oy verdiyse, VEYA
            # - Ortalama model olasılığı >= %20 ise, VEYA
            # - Güçlü desen eşleşmesi (n_* >= 1.0) + en az %10 model olasılığı varsa, VEYA
            # - Çoklu güçlü desen eşleşmesi (n_* >= 2.0) varsa
            if votes[i, c] >= 1 or mp >= 0.20 or (pat_score >= 1.0 and mp >= 0.10) or pat_score >= 2.0:
                picked.append(c)

        out.append([(_CLASS_LABELS[c], conf) for c in picked])
    return out


def _predict_chunk(payloads: list[str]) -> list[list[tuple[str, float]]]:
    full_feat = features(pd.DataFrame({"payload": payloads}))
    feat = full_feat[_FEATURES]
    p_rf = _models["RF"].predict_proba(feat)
    n = len(payloads)

    # İsteğe bağlı cascade: RF "norm"dan çok eminse ET/GB'yi çalıştırma
    out: list = [None] * n
    rest = np.arange(n)
    if FAST_NORM is not None and _BENIGN_CLASS is not None:
        pb = p_rf[:, _BENIGN_IDX]
        sure = pb >= FAST_NORM
        for i in np.flatnonzero(sure):
            out[i] = [(BENIGN, round(float(pb[i]), 4))]
        rest = np.flatnonzero(~sure)
        if rest.size == 0:
            return out

    X = feat.iloc[rest]
    P = np.stack([p_rf[rest], _models["ET"].predict_proba(X), _models["GB"].predict_proba(X)])
    for i, r in zip(rest, _vote(P, full_feat.iloc[rest])):
        out[i] = r
    return out


def predict_batch(payloads) -> list[list[tuple[str, float]]]:
    """payload listesi -> [[(saldırı_türü, 0-1 güven), ...], ...] (aynı sırada). Boş/yalnız boşluk -> [("norm", 1.0)]"""
    texts = ["" if p is None else str(p) for p in payloads]
    out: list[list[tuple[str, float]]] = [[(BENIGN, 1.0)] for _ in range(len(texts))]
    dolu = [i for i, t in enumerate(texts) if t.strip()]
    for s in range(0, len(dolu), CHUNK):
        ids = dolu[s:s + CHUNK]
        for i, r in zip(ids, _predict_chunk([texts[i] for i in ids])):
            out[i] = r
    return out


def warmup() -> None:
    """Worker süreç açılışında çağır: ilk gerçek istek yavaş kalmasın."""
    predict_batch(["warmup", "' OR 1=1 --"])
