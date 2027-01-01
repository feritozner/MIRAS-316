"""
prepare_dataset.py  (v2: grup bazlı bölme, yakın kopya budama, kaynak izleme)

DEĞİŞENLER (eski sürüme göre):
  - load(): BOM'lu dosyaları okur (utf-8-sig) ve her satıra "source" (dosya adı) ekler
  - Missed_Payloads_train.csv varsa SOURCES'a eklenir
  - Yakın kopya budama: GERÇEK saldırılarda aynı "iskelet"ten en fazla CAP örnek kalır (norm ve sentetikler budanmaz)
  - Bölme: rastgele train_test_split yerine StratifiedGroupKFold (grup = iskelet). Aynı şablonun kopyaları
    asla hem train'e hem test'e düşmez. SENTETİK satırlar HEP train'dedir (test yalnızca gerçek veri).
  - Complete_Dataset_inspection.csv'ye source, skel ve split sütunları yazılır (nlp_common.py ve eğitim betikleri kullanır)
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from paths import CSV, HAM, SENTETIK, COMPLETE
from payload_features import features, decode, SCORE_COLS, CLASS_MAP, CLASSES

# Hepsi aynı 4 sütunlu yapıda: "payload","length","attack_type","label"
SOURCES = [
    HAM / "payload_full.csv",             # eski veri (norm + 5 saldırı türü)
    HAM / "Attack_Payload_Dataset.csv",   # yeni veri (norm yok)
    HAM / "Normal_Payload_Dataset.csv",   # yeni norm verisi
    HAM / "benign_atomic_headers_dataset.csv",
    HAM / "csic_atomic_benign.csv",
    HAM / "Missed_Payloads_train.csv",    # extract_missed_payloads.py üretir (test kısmı eğitime GİRMEZ)
    SENTETIK / "Synthetic_Norm_Dataset.csv",
    SENTETIK / "Synthetic_Long_Dataset.csv",
    SENTETIK / "Synthetic_Normal_Payloads_v2.csv",
    SENTETIK / "Synthetic_Prefix_Dataset.csv",
    SENTETIK / "Synthetic_SQLi_Dataset.csv",
    SENTETIK / "Synthetic_Long_v2_Dataset.csv",
    SENTETIK / "Synthetic_Prefix_v2_Dataset.csv",
    SENTETIK / "Synthetic_Short_Dataset.csv",
]

SEED = 42
N_SPLITS = 3           # 3 parça -> test ~%33 (nlp_common.py artık bölmeyi KENDİ yapmaz, Complete_Dataset_inspection.csv'deki split'i okur)
CAP = 8                # gerçek saldırılarda aynı iskeletten en çok kaç örnek kalsın
MIN_WARN = 50          # bu sayının altındaki sınıflar için uyarı ver

SENT_FILES = {p.name for p in SOURCES if p.parent == SENTETIK}


# ---------- 1) Sağlam okuma ----------
def load(path):
    rows, bad = [], 0
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        lines = f.read().splitlines()
    start = 1 if lines and lines[0].lower().lstrip('"').startswith("payload") else 0
    for ln in lines[start:]:
        if not ln.strip():
            continue
        parts = ln.rsplit(",", 3)
        if len(parts) != 4:
            bad += 1
            continue
        payload, length, atype, label = parts
        payload = payload.strip()
        if payload.startswith('"') and payload.endswith('"') and len(payload) >= 2:
            payload = payload[1:-1].replace('""', '"')
        rows.append((payload, atype.strip().strip('"').lower(), label.strip().strip('"').lower()))
    print(f"{path}: {len(lines)-start} satır, okunan {len(rows)}, atlanan {bad}")
    df = pd.DataFrame(rows, columns=["payload", "attack_type", "label"])
    df["source"] = Path(path).name
    return df


def write_arff(df, path, relation="payload"):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"@relation {relation}\n\n")
        for c in df.columns[:-1]:
            f.write(f"@attribute {c} numeric\n")
        f.write("@attribute class {" + ",".join(CLASSES) + "}\n\n@data\n")
        df.to_csv(f, header=False, index=False, lineterminator="\n")


def skeleton(p, norm):
    """Yakın kopyaları aynı gruba toplayan iskelet.
    norm   : cümleler ezilmesin diye yalnızca rakamlar normalize edilir, ilk 40 karakter
    saldırı: rakamlar -> 0, 3+ harfli kelimeler -> w (dolgu/önek farkları yok sayılır), ilk 80 karakter"""
    s = re.sub(r"\d+", "0", decode(p))
    if norm:
        return s[:40]
    s = re.sub(r"[a-zçğıöşü]{3,}", "w", s)
    return re.sub(r"\s+", " ", s)[:80]


# ---------- 2) Çalıştır ----------
frames = []
for p in SOURCES:
    if p.exists():
        frames.append(load(p))
    else:
        print(f"UYARI: {p} bulunamadı, atlandı.")
raw_df = pd.concat(frames, ignore_index=True)

empty = raw_df["payload"].str.strip() == ""
if empty.any():
    print(f"{empty.sum()} boş payload atıldı.")
    raw_df = raw_df[~empty]

# Çelişkili etiketler (aynı payload, farklı tür) -> tamamen at
nun = raw_df.groupby("payload")["attack_type"].transform("nunique")
if (nun > 1).any():
    print(f"UYARI: {(nun > 1).sum()} satır çelişkili etiketli, atıldı.")
    raw_df = raw_df[nun == 1]

n0 = len(raw_df)
raw_df = raw_df.drop_duplicates(subset="payload").reset_index(drop=True)
print(f"Tekrarlı {n0 - len(raw_df)} satır atıldı, kalan {len(raw_df)}")

unknown = ~raw_df["attack_type"].isin(CLASS_MAP)
if unknown.any():
    print("UYARI: tanınmayan attack_type atıldı:", raw_df.loc[unknown, "attack_type"].value_counts().to_dict())
    raw_df = raw_df[~unknown]

# Karıştır (budama ilk gelen kaynağa kayırmasın), sonra iskeletleri hesapla
raw_df = raw_df.sample(frac=1, random_state=SEED).reset_index(drop=True)
is_norm = raw_df["attack_type"].eq("norm")
raw_df["skel"] = [skeleton(p, n) for p, n in zip(raw_df["payload"], is_norm)]
is_syn = raw_df["source"].isin(SENT_FILES)

# Yakın kopya budama: yalnızca GERÇEK saldırılar (>4 karakter)
sal = (~is_norm) & (~is_syn) & (raw_df["payload"].str.len() > 4)
cc = raw_df[sal].groupby(["attack_type", "skel"]).cumcount()
keep = pd.Series(True, index=raw_df.index)
keep.loc[cc.index] = cc < CAP
print(f"Yakın kopya budama (CAP={CAP}): {(~keep).sum()} gerçek saldırı satırı atıldı, kalan {keep.sum()}")
raw_df = raw_df[keep].reset_index(drop=True)
is_syn = raw_df["source"].isin(SENT_FILES).values

feat = features(raw_df)
feat["class"] = raw_df["attack_type"].map(CLASS_MAP)      # sınıf sütunu SON sütun
cnt = feat["class"].value_counts()
print("\nSınıf dağılımı:\n", raw_df["attack_type"].value_counts())
print("\nKaynak dağılımı:\n", raw_df["source"].value_counts())
for k, v in cnt.items():
    if v < MIN_WARN:
        print(f"UYARI: {k} sınıfında yalnızca {v} örnek var; model bu sınıfı zor öğrenir, daha fazla veri bulmayı düşün.")
if cnt.min() < 2:
    raise SystemExit(f"HATA: 2'den az örnekli sınıf var, bölünemez: {cnt[cnt < 2].index.tolist()}")

# ---------- 3) GRUP BAZLI BÖLME ----------
real_idx = np.flatnonzero(~is_syn)
sgkf = StratifiedGroupKFold(n_splits=N_SPLITS, shuffle=True, random_state=SEED)
tr_r, te_r = next(sgkf.split(real_idx, feat["class"].values[real_idx], raw_df["skel"].values[real_idx]))
te_idx = np.sort(real_idx[te_r])
tr_idx = np.sort(np.concatenate([real_idx[tr_r], np.flatnonzero(is_syn)]))      # sentetik HEP train'de (sıralı: nlp_common doğrulaması için şart)

split = np.array(["train"] * len(feat), dtype=object)
split[te_idx] = "test"
tr = feat.iloc[tr_idx].reset_index(drop=True)
te = feat.iloc[te_idx].reset_index(drop=True)

for k in sorted(cnt.index):
    if (te["class"] == k).sum() == 0 or (tr["class"] == k).sum() == 0:
        print(f"UYARI: {k} sınıfı train ya da test'te hiç yok; grup bölmesi bu sınıf için çalışmadı.")
print(f"\nTest kaynak dağılımı:\n{raw_df.iloc[te_idx]['source'].value_counts()}")

# 3 CSV + 3 ARFF: tamamı, train, test
for name, d in [("", feat), ("_train", tr), ("_test", te)]:
    d.to_csv(COMPLETE / f"Complete_Dataset{name}.csv", index=False)
    write_arff(d, COMPLETE / f"Complete_Dataset{name}.arff", f"Complete_Dataset{name}")
print(f"\nTamamı: {len(feat)}  Train: {len(tr)}  Test: {len(te)}  (sentetik train'de: {int(is_syn.sum())})")

# Hata analizi / NLP / eğitim betikleri için ham payload'lı tablo (source, skel, split dahil)
ins = pd.concat([raw_df[["payload", "attack_type", "source", "skel"]], feat], axis=1)
ins["split"] = split
ins.to_csv(COMPLETE / "Complete_Dataset_inspection.csv", index=False, encoding="utf-8-sig")

# Kapsama kontrolü: hiçbir deseni tutmayan saldırı oranı (düşük olmalı)
tmp = feat.copy()
tmp["tur"] = raw_df["attack_type"].values
miss = tmp[SCORE_COLS].eq(0).all(axis=1).groupby(tmp["tur"]).mean().round(3)
print("\nHiçbir deseni tutmayan oran (norm hariç düşük olmalı):\n", miss)
print("\nTür başına ortalama skorlar:")
print(tmp.groupby("tur")[SCORE_COLS].mean().round(2))
print("\nBitti.")