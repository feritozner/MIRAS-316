"""
predict_common.py - train_separate_ml.py (train_common.py ile eğitilen) RF, ET, GB modellerinin tahmin dosyası.
Üç modelin çoğunluk oyuyla tahmin eder, toplu (batch) çalışır, ekrana yazmaz, DEĞER DÖNDÜRÜR.

Kullanım (başka dosyadan):
    from predict_common import tahmin, tahmin_batch
    tahmin("' or 1=1--")                  -> ("sqli", 0.97)
    tahmin_batch(["a", "<script>"])       -> [("norm", 0.99), ("xss", 0.95)]

Komut satırı:
    python predict_common.py "payload"              # (tür, güven)
    python predict_common.py -v "payload"           # modellerin tek tek oyu + çözülmüş metin
    python predict_common.py -r "payload"           # ayrıca REGEX SÜTUNLARI SIFIRLANMIŞ halde tahmin (ezber kontrolü)
    python predict_common.py --file payloadlar.txt  # her satır bir payload
    python predict_common.py --csv girdi.csv        # "payload" sütunlu CSV -> girdi_predictions.csv
    python predict_common.py                        # etkileşimli döngü

Model seçimi: ortam değişkeni PAYLOAD_MODEL_MODE=train  (varsayılan "final": tüm veriyle eğitilmiş)
GÜVEN = (kazanana oy veren sayısı / model sayısı) x (oy verenlerin o sınıfa verdiği olasılıkların ortalaması)
        Kalibre olasılık değil, modeller arası TUTARLILIK göstergesidir (3 modelde 2/3 oyun üst sınırı 0.667).
"""
import os
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from payload_features import features, decode, NAMES as _NAMES, SCORE_COLS, RATIO_COLS

try:
    from paths import JOBLIB
except ImportError:
    JOBLIB = Path(__file__).resolve().parent

# ---------- AYARLAR ----------
MODE = os.environ.get("PAYLOAD_MODEL_MODE", "final")     # "final" | "train"
MODELLER = ["RF", "ET", "GB"]
CHUNK = 512                                              # tek seferde işlenecek en fazla payload
BENIGN = "norm"

# ---------- MODELLERİ BİR KEZ YÜKLE ----------
_M = {}
for _ad in MODELLER:
    _f = Path(JOBLIB) / f"separate_{_ad.lower()}_{MODE}.joblib"
    if not _f.exists() and _ad == "RF":                  # train_rf.py'nin RF'ine geri dön
        _alt = Path(JOBLIB) / f"rf_model_{MODE}.joblib"
        if _alt.exists():
            _f = _alt
    if _f.exists():
        _o = joblib.load(_f)
        if isinstance(_o, dict):
            _M[_ad] = (_o["model"], list(_o["features"]))
            _NAMES = {**_NAMES, **_o.get("class_names", {})}
        else:
            _M[_ad] = (_o, list(_o.feature_names_in_))
    else:
        print(f"UYARI: {_ad} modeli bulunamadı ({_f.name}), oylamaya katılmıyor.")
if not _M:
    raise SystemExit("Hiç model yüklenemedi. Önce train_separate_ml.py (ya da train_rf.py) çalıştır.")
_CLASSES = list(next(iter(_M.values()))[0].classes_)
assert all(list(m.classes_) == _CLASSES for m, _ in _M.values()), "Modellerin sınıf sıraları uyuşmuyor, yeniden eğit."
_RX = set(SCORE_COLS + RATIO_COLS)


def _ad(c):
    return _NAMES.get(c, c)


def _oy_ver(P):
    """P: (model, örnek, sınıf) -> (kazanan indeksi, güven)  [train_separate_ml.py ile aynı oylama]"""
    M, N, C = P.shape
    votes = P.argmax(2)
    counts = (votes[:, :, None] == np.arange(C)).sum(0)
    win = (counts + P.sum(0) / (M + 1)).argmax(1)           # oy sayısı esas, eşitlikte olasılık toplamı
    voted = votes == win[None, :]
    idx = np.arange(N)
    return win, (voted.sum(0) / M) * ((P[:, idx, win] * voted).sum(0) / voted.sum(0))


def _probas(payloads, regexsiz=False):
    """-> {model_adı: (N, sınıf) olasılık}"""
    feat = features(pd.DataFrame({"payload": payloads}))
    out = {}
    for ad, (m, fe) in _M.items():
        X = feat[fe].copy()
        if regexsiz:
            X[[c for c in fe if c in _RX]] = 0
        out[ad] = m.predict_proba(X)
    return out


def tahmin_batch(payloads, regexsiz=False):
    """payload listesi -> [(saldırı_türü, 0-1 güven), ...] (aynı sırada). Boş/None -> ("norm", 1.0)"""
    texts = ["" if p is None else str(p) for p in payloads]
    out = [(BENIGN, 1.0)] * len(texts)
    dolu = [i for i, t in enumerate(texts) if t.strip()]
    for s in range(0, len(dolu), CHUNK):
        ids = dolu[s:s + CHUNK]
        P = np.stack(list(_probas([texts[i] for i in ids], regexsiz).values()))
        win, conf = _oy_ver(P)
        for i, w, c in zip(ids, win, conf):
            out[i] = (_ad(_CLASSES[w]), round(float(c), 4))
    return out


def tahmin(payload, regexsiz=False):
    """tek payload -> (saldırı_türü, 0-1 güven)"""
    return tahmin_batch([payload], regexsiz)[0]


def tahmin_detay(payload):
    """Hata ayıklama: {"tur","guven","oy","cozulmus","yontemler":{"RF":(tür,olasılık),...}}"""
    text = "" if payload is None else str(payload)
    if not text.strip():
        return {"tur": BENIGN, "guven": 1.0, "oy": "-", "cozulmus": "", "yontemler": {}}
    P = _probas([text])
    tur, guven = tahmin(text)
    yon = {k: (_ad(_CLASSES[int(p[0].argmax())]), round(float(p[0].max()), 4)) for k, p in P.items()}
    oy = sum(1 for t, _ in yon.values() if t == tur)
    return {"tur": tur, "guven": guven, "oy": f"{oy}/{len(yon)}", "cozulmus": decode(text), "yontemler": yon}


# ---------- KOMUT SATIRI ----------
def _goster(payload, ayrinti, regex_kontrol):
    print(f"{payload[:70]!r:74} -> {tahmin(payload)}")
    if ayrinti:
        d = tahmin_detay(payload)
        print(f"   çözülmüş: {d['cozulmus'][:80]!r}")
        print(f"   oy: {d['oy']}   " + "  ".join(f"{k}={t}(%{p * 100:.0f})" for k, (t, p) in d["yontemler"].items()))
    if regex_kontrol:
        a, b = tahmin(payload), tahmin(payload, regexsiz=True)
        print(f"   regex sütunları sıfır -> {b}   {'(AYNI)' if a[0] == b[0] else '(FARKLI: karar regex skoruna yaslanıyor)'}")


if __name__ == "__main__":
    args = sys.argv[1:]
    v, r = "-v" in args, "-r" in args
    args = [a for a in args if a not in ("-v", "-r")]
    if args and args[0] == "--csv":
        src = Path(args[1])
        df = pd.read_csv(src, encoding="utf-8-sig", keep_default_na=False)
        res = tahmin_batch(df["payload"].astype(str).tolist())
        df["tahmin"], df["guven"] = [t for t, _ in res], [g for _, g in res]
        if r:
            df["tahmin_regexsiz"] = [t for t, _ in tahmin_batch(df["payload"].astype(str).tolist(), regexsiz=True)]
        dst = src.with_name(src.stem + "_predictions.csv")
        df.to_csv(dst, index=False, encoding="utf-8-sig")
        print(f"{len(df)} satır -> {dst}")
        if "attack_type" in df.columns:
            print(f"attack_type ile uyum: %{(df['attack_type'] == df['tahmin']).mean() * 100:.2f}")
    elif args and args[0] == "--file":
        for line in Path(args[1]).read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip():
                _goster(line, v, r)
    elif args:
        for a in args:
            _goster(a, v, r)
    else:
        print(f"Yüklenen modeller ({MODE}): {list(_M)}  | Boş satır veya 'q' ile çık. (-v/-r bayrakları komut satırından)")
        while True:
            try:
                t = input("\npayload> ")
            except EOFError:
                break
            if t.strip().lower() in ("", "q", "quit", "exit"):
                break
            _goster(t, True, True)