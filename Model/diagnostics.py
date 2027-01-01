"""
diagnostics.py - (YENİ) Ezber teşhisi. prepare_dataset.py'den SONRA çalıştır (Complete_Dataset_inspection.csv'yi okur, eğitim yapmaz/kaydetmez).

  1) ABLATION     : RF'yi (a) tüm özelliklerle, (b) regex skorları (n_*/r_*) ÇIKARILARAK, (c) YALNIZ regex skorlarıyla eğitir.
                    (b) çok düşükse model regex sayacını okuyor demektir. Varsa Missed_Payloads_test.csv (dokunulmaz OOD) da ölçülür.
  2) YAKIN KOMŞU  : her test örneğinin train'deki en benzer örneğe karakter n-gram cosine benzerliği.
                    %60-70'i 0.9 üstündeyse test hâlâ sızıntılı demektir.
  3) KAYNAK SONDASI: yalnız NORM örneklerle "bu hangi dosyadan geldi?" tahmini. Taban çizgisinden çok yüksekse model kaynak imzası öğrenebilir.
  4) DESEN x KAYNAK: her regex'in hangi kaynakta tuttuğu. Tek kaynakta (>=%90) tutan desen = kaynağa özgü imza adayı
                    (payload_features.py'de weak'e indir ya da sil). Çıktı: sonuclar/diagnostics_pattern_source.csv
"""
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score

from real_text import oku_ham
from payload_features import features, analyze, PATTERNS, RAW_PATTERNS, SCORE_COLS, RATIO_COLS, CLASS_MAP
from paths import COMPLETE, HAM, SONUC

warnings.filterwarnings("ignore")
SEED = 42

ins = pd.read_csv(COMPLETE / "Complete_Dataset_inspection.csv", encoding="utf-8-sig", keep_default_na=False)
ins["payload"] = ins["payload"].astype(str)
FEATURES = [c for c in pd.read_csv(COMPLETE / "Complete_Dataset_train.csv", nrows=1).columns if c != "class"]
RX = [c for c in SCORE_COLS + RATIO_COLS if c in FEATURES]
NON_RX = [c for c in FEATURES if c not in RX]
tr, te = ins[ins["split"] == "train"], ins[ins["split"] == "test"]
print(f"Train {len(tr)}  Test {len(te)}  Özellik {len(FEATURES)} (regex {len(RX)}, regexsiz {len(NON_RX)})")

# ---------- 1) ABLATION ----------
print("\n" + "=" * 70 + "\n1) ABLATION (RF, aynı hiperparametreler)\n" + "=" * 70)
ood = None
p = HAM / "Missed_Payloads_test.csv"
if p.exists():
    rows = [(a, CLASS_MAP[t]) for a, t, _ in oku_ham(p) if t in CLASS_MAP]
    if rows:
        ood = pd.DataFrame(rows, columns=["payload", "class"])
        ood_X = features(ood)
        print(f"OOD test (Missed_Payloads_test.csv): {len(ood)} örnek")
res = []
for ad, cols in (("tum_ozellikler", FEATURES), ("regexsiz (n_*/r_* yok)", NON_RX), ("yalniz_regex", RX)):
    rf = RandomForestClassifier(200, min_samples_leaf=2, class_weight="balanced_subsample", random_state=SEED, n_jobs=-1)
    rf.fit(tr[cols], tr["class"])
    pr = rf.predict(te[cols])
    r = {"model": ad, "test_acc": accuracy_score(te["class"], pr), "test_makroF1": f1_score(te["class"], pr, average="macro")}
    if ood is not None:
        r["OOD_acc"] = accuracy_score(ood["class"], rf.predict(ood_X[cols]))
    res.append(r)
print(pd.DataFrame(res).set_index("model").round(4).to_string())
print("Yorum: 'regexsiz' skoru 'tum_ozellikler'e yakınsa yapısal özellikler yeterli (ezber az); çok düşükse model regex skorlarına yaslanıyor.")

# ---------- 2) YAKIN KOMŞU ----------
print("\n" + "=" * 70 + "\n2) EN YAKIN KOMŞU BENZERLİĞİ (test -> train, char 2-4 gram cosine)\n" + "=" * 70)
vec = TfidfVectorizer(analyzer="char", ngram_range=(2, 4), min_df=2, max_features=200_000, dtype=np.float32)
Xt = vec.fit_transform(tr["payload"].str.lower())
samp = te.sample(min(3000, len(te)), random_state=SEED)
Xq = vec.transform(samp["payload"].str.lower())
best = np.zeros(len(samp), dtype=np.float32)
for i in range(0, Xq.shape[0], 100):
    best[i:i + 100] = (Xq[i:i + 100] @ Xt.T).max(axis=1).toarray().ravel()
samp = samp.assign(nn=best)
print(f"Ortalama {best.mean():.3f}  medyan {np.median(best):.3f}  | >0.9: %{(best > .9).mean() * 100:.1f}  >0.8: %{(best > .8).mean() * 100:.1f}")
print("Sınıf bazında >0.9 oranı:\n", samp.groupby("class")["nn"].apply(lambda s: round((s > .9).mean(), 3)).to_string())

# ---------- 3) KAYNAK SONDASI ----------
print("\n" + "=" * 70 + "\n3) KAYNAK SONDASI (yalnız NORM örnekler)\n" + "=" * 70)
nm = ins[ins["class"] == "c0"]
vc = nm["source"].value_counts()
kaynaklar = vc[vc >= 200].index.tolist()
if len(kaynaklar) >= 2:
    sub = pd.concat([nm[nm["source"] == s].sample(min(2000, int(vc[s])), random_state=SEED) for s in kaynaklar])
    base_acc = sub["source"].value_counts(normalize=True).max()
    acc = cross_val_score(RandomForestClassifier(100, random_state=SEED, n_jobs=-1), sub[FEATURES], sub["source"],
                          cv=StratifiedKFold(3, shuffle=True, random_state=SEED), scoring="accuracy").mean()
    print(f"Kaynaklar: {kaynaklar}\nTaban çizgisi (hep çoğunluk): {base_acc:.3f}   Sonda doğruluğu: {acc:.3f}")
    print("Sonda doğruluğu taban çizgisinden çok yüksekse norm örnekleri kaynağa göre ayırt ediliyor (kaynak imzası riski).")
else:
    print("Yeterli norm kaynağı yok.")

# ---------- 4) DESEN x KAYNAK ----------
print("\n" + "=" * 70 + "\n4) DESEN x KAYNAK (hangi regex yalnızca tek kaynakta tutuyor?)\n" + "=" * 70)
TUR = {"sqli": "sqli", "xss": "xss", "cmdi": "cmdi", "path": "path-traversal", "nosqli": "nosqli", "ssti": "ssti-csti", "xxe": "xxe"}
out = []
for t, at in TUR.items():
    sub = ins[ins["attack_type"] == at]
    if sub.empty:
        continue
    sub = sub.sample(min(3000, len(sub)), random_state=SEED)
    views = [analyze(x)[0] for x in sub["payload"]]
    srcs = sub["source"].values
    for tier, plist in PATTERNS[t].items():
        for cp, raw in zip(plist, RAW_PATTERNS[t][tier]):
            hit = np.array([any(cp.search(v) for v in vs) for vs in views])
            if hit.sum() == 0:
                continue
            vcn = pd.Series(srcs[hit]).value_counts()
            out.append({"tur": t, "katman": tier, "desen": raw[:60], "tutan": int(hit.sum()),
                        "ana_kaynak": vcn.index[0], "ana_kaynak_payi": round(vcn.iloc[0] / hit.sum(), 3)})
df = pd.DataFrame(out)
df.to_csv(SONUC / "diagnostics_pattern_source.csv", index=False, encoding="utf-8-sig")
sus = df[(df["tutan"] >= 10) & (df["ana_kaynak_payi"] >= 0.9)].sort_values("tutan", ascending=False)
print(f"{len(df)} desen ölçüldü; tek kaynakta >=%90 tutan ve >=10 eşleşmeli: {len(sus)}")
print(sus.head(40).to_string(index=False))
print("\nBitti. Tam tablo: sonuclar/diagnostics_pattern_source.csv")