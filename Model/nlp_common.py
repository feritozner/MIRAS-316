"""
nlp_common.py  -  NLP betiklerinin ORTAK parçası (veri bölünmesi + NLP model tanımı)
train_nlp.py, train_combined.py ve compare_models.py bunu import eder.

DEĞİŞENLER:
  - Bölme artık BURADA yapılmaz: prepare_dataset.py, Complete_Dataset_inspection.csv'ye "split" (train/test) ve "skel" (grup) yazar.
    Böylece tüm betikler AYNI grup bazlı bölmeyi kullanır.
  - WindowNLP: payload'ı örtüşen pencerelere bölüp pencere olasılıklarını birleştirir (dolguyla seyrelmeye karşı).
    Sınıf burada durur çünkü joblib ile kaydedilen modelin import edilebilir olması gerekir.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from payload_features import decode
from paths import CSV, COMPLETE

try:
    base = Path(__file__).resolve().parent
except NameError:
    base = Path(".")

# ---------- AYARLAR ----------
SEED = 42
N_FOLDS = 5          # out-of-fold olasılıklar için (train_combined.py)
N_JOBS = -1          # bellek sorunu olursa 1 yap
NGRAM = (2, 5)       # karakter n-gram aralığı
MAX_FEATURES = 300_000
WIN, STEP = 64, 32   # pencere uzunluğu ve kaydırma (karakter)


def make_nlp(C=10.0):
    """Karakter n-gram TF-IDF + Logistic Regression (girdi: decode() edilmiş metin)."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char", ngram_range=NGRAM, sublinear_tf=True, min_df=2,
                                  max_features=MAX_FEATURES, lowercase=False, dtype=np.float32)),
        ("clf", LogisticRegression(C=C, max_iter=500, class_weight="balanced")),
    ])


class WindowNLP(ClassifierMixin, BaseEstimator):
    """Pencere tabanlı NLP. Eğitim tam metinle yapılır; tahminde metin WIN karakterlik örtüşen pencerelere bölünür.
    Saldırı sınıfları için pencere olasılıklarının MAKSİMUMU, norm (c0) için MİNİMUMU alınır (en şüpheli pencere karar verir),
    sonra satır toplamı 1'e normalize edilir. Sezgisel bir birleştirmedir, kalibre olasılık değildir."""

    def __init__(self, C=10.0, win=WIN, step=STEP):
        self.C = C
        self.win = win
        self.step = step

    def fit(self, X, y):
        self.pipe_ = make_nlp(self.C).fit(list(X), np.asarray(y))
        self.classes_ = self.pipe_.classes_
        return self

    def _windows(self, t):
        n = len(t)
        if n <= self.win:
            return [t]
        starts = list(range(0, n - self.win + 1, self.step))
        if starts[-1] != n - self.win:
            starts.append(n - self.win)
        return [t[i:i + self.win] for i in starts]

    def predict_proba(self, X):
        wins, owner = [], []
        for k, t in enumerate(X):
            w = self._windows(str(t))
            wins += w
            owner += [k] * len(w)
        P = self.pipe_.predict_proba(wins)
        owner = np.asarray(owner)
        starts = np.r_[0, np.flatnonzero(np.diff(owner)) + 1]
        mx = np.maximum.reduceat(P, starts, axis=0)
        mn = np.minimum.reduceat(P, starts, axis=0)
        # cross_val_predict etiketleri 0..7 sayısına çevirir; "c0" her durumda sıralı listenin İLK sınıfıdır
        cl = [str(c) for c in self.classes_]
        i0 = cl.index("c0") if "c0" in cl else 0
        mx[:, i0] = mn[:, i0]
        return mx / mx.sum(axis=1, keepdims=True)

    def predict(self, X):
        return self.classes_[self.predict_proba(X).argmax(axis=1)]


def make_model(C=10.0):
    return WindowNLP(C=C)


def load_split():
    """Döner: tr, te, all_df (her biri 'payload','class','text','skel' + sayısal özellikler), FEATURES, classes"""
    insp = pd.read_csv(COMPLETE / "Complete_Dataset_inspection.csv", encoding="utf-8-sig", keep_default_na=False)
    insp["payload"] = insp["payload"].astype(str)
    if "split" not in insp.columns or "skel" not in insp.columns:
        raise SystemExit("HATA: Complete_Dataset_inspection.csv'de split/skel sütunu yok. Yeni prepare_dataset.py'yi çalıştır.")
    ref_tr = pd.read_csv(COMPLETE / "Complete_Dataset_train.csv")
    FEATURES = [c for c in ref_tr.columns if c != "class"]          # modelin eğitildiği sütun sırası
    missing = [c for c in FEATURES if c not in insp.columns]
    if missing:
        raise SystemExit(f"HATA: inceleme dosyasında eksik özellikler: {missing}. prepare_dataset.py'yi yeniden çalıştır.")

    tr = insp[insp["split"] == "train"].reset_index(drop=True)
    te = insp[insp["split"] == "test"].reset_index(drop=True)
    if (len(ref_tr) != len(tr) or not (ref_tr["class"].values == tr["class"].values).all()
            or not np.allclose(ref_tr[FEATURES].values, tr[FEATURES].values, atol=1e-3)):
        raise SystemExit("HATA: Complete_Dataset_inspection.csv'deki split, Complete_Dataset_train.csv ile uyuşmuyor. "
                         "prepare_dataset.py'yi yeniden çalıştır.")
    all_df = insp.reset_index(drop=True)
    for d in (tr, te, all_df):
        d["text"] = d["payload"].map(decode)
    classes = sorted(tr["class"].unique())
    print(f"Bölünme doğrulandı: Train {len(tr)}  Test {len(te)}  (Complete_Dataset_train.csv ile birebir aynı, grup bazlı)")
    return tr, te, all_df, FEATURES, classes