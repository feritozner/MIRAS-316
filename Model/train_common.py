"""
train_common.py - (YENİ) train_rf.py ve train_separate_ml.py'nin ORTAK veri hazırlığı
  1) Train / test / tümü sayısal özellikleri okur (Complete_Dataset*.csv)
  2) Her satırın GRUBUNU (skel) Complete_Dataset_inspection.csv'den alır -> iç CV'de aynı iskeletin kopyaları aynı fold'a düşer
  3) AUGMENTATION: gerçek (sentetik olmayan) satırların %AUG_FRAC'ı mutasyona uğratılıp eğitime eklenir
  4) REGEX DROPOUT: satırların %DROP_FRAC'ı n_*/r_* sütunları SIFIRLANMIŞ halde de eklenir
     (model yalnızca regex skoruna bakmayı bırakıp yapısal özelliklere de güvenmek zorunda kalır)
  5) test_ikili(): testi hem normal hem "regex sütunları sıfır" haliyle raporlar; fark küçüldükçe ezber azalmıştır
"""
import random

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

from augment import mutate
from payload_features import features, SCORE_COLS, RATIO_COLS
from paths import COMPLETE

SEED = 42
AUG_FRAC = 0.30
DROP_FRAC = 0.30
SENT_ONEKLER = ("synthetic", "sentetik")


def _read(name):
    d = pd.read_csv(COMPLETE / f"{name}.csv")
    return d.drop(columns="class"), d["class"]


def _inceleme():
    ins = pd.read_csv(COMPLETE / "Complete_Dataset_inspection.csv", encoding="utf-8-sig", keep_default_na=False)
    ins["payload"] = ins["payload"].astype(str)
    return ins


def regex_cols(X):
    return [c for c in SCORE_COLS + RATIO_COLS if c in X.columns]


def genislet(X, y, g, ins_part, aug_frac=AUG_FRAC, drop_frac=DROP_FRAC, seed=SEED):
    """X, y, g ile ins_part (aynı sıra, aynı uzunluk) -> augmentation + regex dropout eklenmiş (X, y, g)"""
    X = X.reset_index(drop=True)
    y = y.reset_index(drop=True)
    g = np.asarray(g)
    ins_part = ins_part.reset_index(drop=True)

    # --- augmentation (yalnızca gerçek veri, 4 karakterden uzun) ---
    gercek = (~ins_part["source"].str.lower().str.startswith(SENT_ONEKLER)) & (ins_part["payload"].str.len() > 4)
    sub = ins_part[gercek].sample(frac=aug_frac, random_state=seed)
    rng = random.Random(seed)
    aug = pd.DataFrame({"payload": [mutate(p, rng, c != "c0") for p, c in zip(sub["payload"], sub["class"])]})
    X_aug = features(aug)[X.columns].reset_index(drop=True)
    X = pd.concat([X, X_aug], ignore_index=True)
    y = pd.concat([y, sub["class"].reset_index(drop=True)], ignore_index=True)
    g = np.concatenate([g, g[sub.index.values]])

    # --- regex dropout ---
    rx = regex_cols(X)
    idx = X.sample(frac=drop_frac, random_state=seed).index
    X_d = X.loc[idx].copy()
    X_d[rx] = 0
    X = pd.concat([X, X_d], ignore_index=True)
    y = pd.concat([y, y.loc[idx]], ignore_index=True)
    g = np.concatenate([g, g[idx.values]])
    return X, y, g


def veri_yukle(aug_frac=AUG_FRAC, drop_frac=DROP_FRAC):
    """Döner: sözlük  X_tr,y_tr,g_tr (genişletilmiş) | X_te,y_te,X_te_off | X_all,y_all,g_all (genişletilmiş) | rx"""
    X_tr0, y_tr0 = _read("Complete_Dataset_train")
    X_te, y_te = _read("Complete_Dataset_test")
    X_all0, y_all0 = _read("Complete_Dataset")
    ins = _inceleme()
    ins_tr = ins[ins["split"] == "train"].reset_index(drop=True)
    ins_te = ins[ins["split"] == "test"].reset_index(drop=True)
    assert len(ins_tr) == len(X_tr0) and (ins_tr["class"].values == y_tr0.values).all(), \
        "Complete_Dataset_inspection.csv ile Complete_Dataset_train.csv uyuşmuyor; prepare_dataset.py'yi yeniden çalıştır."
    assert len(ins_te) == len(X_te) and len(ins) == len(X_all0), "Complete_Dataset_inspection.csv satır sayıları uyuşmuyor."

    X_tr, y_tr, g_tr = genislet(X_tr0, y_tr0, ins_tr["skel"].values, ins_tr, aug_frac, drop_frac)
    X_all, y_all, g_all = genislet(X_all0, y_all0, ins["skel"].values, ins, aug_frac, drop_frac)
    rx = regex_cols(X_te)
    X_te_off = X_te.copy()
    X_te_off[rx] = 0
    print(f"Genişletilmiş train: {len(X_tr0)} -> {len(X_tr)}  | tümü: {len(X_all0)} -> {len(X_all)}  | regex sütunu: {len(rx)}")
    return dict(X_tr=X_tr, y_tr=y_tr, g_tr=g_tr, X_te=X_te, y_te=y_te, X_te_off=X_te_off,
                X_all=X_all, y_all=y_all, g_all=g_all, rx=rx)


def test_ikili(tahmin, d, ad=""):
    """tahmin(X) -> etiket dizisi.  Testi normal ve regex-sıfır haliyle raporlar."""
    for etiket, X in (("normal test", d["X_te"]), ("regex sütunları SIFIR", d["X_te_off"])):
        p = tahmin(X)
        print(f"  [{ad} | {etiket:<22}] accuracy={accuracy_score(d['y_te'], p):.4f}  makro F1={f1_score(d['y_te'], p, average='macro'):.4f}")