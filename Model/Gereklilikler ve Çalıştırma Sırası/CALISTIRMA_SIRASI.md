# MIRAS (`Model Create`) Kod Çalıştırma Sırası ve Bağımlılık Rehberi

Bu rehber, `Model Create/` klasöründeki tüm Python betiklerinin hangi sırayla çalıştırılacağını, hangi dosyaların hangi çıktılara bağımlı olduğunu ve her eğitim adımının ardından hangi tahmin veya değerlendirme betiklerinin çalıştırılabileceğini özetler.

---

## 1. Genel Akış ve Bağımlılık Diyagramı

```mermaid
flowchart TD
    S0["Adım 0 (İsteğe Bağlı)<br/>hatali_payload_ayikla.py / klasor_duzenle.py"]
    S1["Adım 1 (İsteğe Bağlı)<br/>Sentetik Üreteçler (sentetik_*_uret.py)"]
    S2["Adım 2 (ZORUNLU BAŞLANGIÇ)<br/>dataset_ayıklama_kodu.py"]
    DIAG["Teşhis (İsteğe Bağlı)<br/>teshis.py"]

    subgraph HAT_A["Hat A: Nihai Üretim Hattı (Önerilen)"]
        A1["egitim_model_ayri_ml.py<br/>(ayri_rf / et / gb)"]
        A2["Tahmin: tahmin_ortak.py<br/>veya tahmin3__2.py"]
    end

    subgraph HAT_B["Hat B: Tekil RF + NLP + Birleşik (Tez Kıyaslama)"]
        B1["Deneme_train.py<br/>(rf_model)"]
        B2["Egitim_nlp.py<br/>(nlp_model)"]
        B3["Egitim_birlesik.py<br/>(FUSION + STACK)"]
        B1T["Tahmin: tahmin.py"]
        B3T["Tahmin: tahmin2.py"]
        B3K["Kıyaslama: Karsilastirma.py"]
    end

    subgraph HAT_C["Hat C: Tek Paket Topluluk (Alternatif)"]
        C1["egitim_toplu_ml.py<br/>(topluluk_*.joblib)"]
        C2["Tahmin: tahmin3.py<br/>(model.py üzerinden)"]
    end

    TEZ["Adım 4: Tez Tabloları ve Grafikleri<br/>tez_degerlendirme.py"]

    S0 -.-> S1
    S1 -.-> S2
    S2 --> DIAG
    S2 --> A1
    S2 --> B1
    S2 --> B2
    S2 --> C1

    A1 --> A2
    A1 --> TEZ

    B1 --> B1T
    B1 --> B3
    B2 --> B3
    B3 --> B3T
    B3 --> B3K
    B3 -. "Varsa otomatik eklenir" .-> TEZ

    C1 --> C2
```

---

## 2. Adım Adım Çalıştırma Sırası

> [!NOTE]
> Tüm komutlar `Model Create` klasörü içinden çalıştırılmalıdır:
> ```powershell
> cd "C:\Users\Asus\Desktop\project_final_codes\MIRAS\Miras vNLP\Complete Dataset\Model Create"
> ```

### Adım 0 — Ön Hazırlık *(İsteğe Bağlı)*

Sadece klasör düzeni bozuksa veya yeni `hatalı_payloadlar.txt` dosyasını ham veriye dönüştürecekseniz çalıştırın:

```powershell
# Klasör yapısını yollar.py düzenine taşır (önce önizleme, sonra --uygula)
python klasor_duzenle.py
python klasor_duzenle.py --uygula

# hatalı_payloadlar.txt varsa %80 train / %20 dokunulmaz OOD test üretir
python hatali_payload_ayikla.py
```

---

### Adım 1 — Sentetik Veri Setlerini Üretme *(İsteğe Bağlı)*

`CSV/Sentetik/` içindeki dosyalar zaten mevcutsa **bu adımı atlayıp doğrudan Adım 2'ye geçebilirsiniz**. Sıfırdan yeniden üretmek isterseniz bu betikler birbirinden bağımsızdır (herhangi bir sırada çalışabilir):

```powershell
python sentetik_norm_uret.py                # -> Synthetic_Norm_Dataset.csv
python Synthetic_Normal_Payloads_v2_uret.py # -> Synthetic_Normal_Payloads_v2.csv
python sentetik_kisa_uret.py                # -> Synthetic_Short_Dataset.csv
python sentetik_uzun_uret.py                # -> Synthetic_Long_Dataset.csv
python sentetik_uzunv2_uret.py              # -> Synthetic_Uzunv2_Dataset.csv
python Synthetic_Prefix_Dataset_uret.py     # -> Synthetic_Prefix_Dataset.csv
python sentetik_ornek_uret.py               # -> Synthetic_Prefixv2_Dataset.csv
python sentetik_sqli_dataset_uret.py        # -> sentetik_sqli_dataset.csv
```

> [!TIP]
> **Ön koşul:** `CSV/Ham datasetler/` içinde 5 ham CSV dosyası (`payload_full.csv`, `Attack_Payload_Dataset.csv`, `Normal_Payload_Dataset.csv`, `benign_atomic_headers_dataset.csv`, `csic_atomic_benign.csv`) hazır olmalıdır.

---

### Adım 2 — Birleşik Veri Seti ve Öznitelik Üretimi *(ZORUNLU İLK ADIM)*

Tüm eğitim, teşhis ve değerlendirme betiklerinin ortak giriş noktasıdır:

```powershell
python dataset_ayıklama_kodu.py
```

**Ürettiği dosyalar (`CSV/Complete Dataset/`):**
- `Complete_Dataset.csv` / `.arff` (tüm 103.503 kayıt, 96 öznitelik + `class`)
- `Complete_Dataset_train.csv` / `.arff` (72.864 temel eğitim kaydı)
- `Complete_Dataset_test.csv` / `.arff` (30.639 saf gerçek test kaydı)
- `Complete_Dataset_inceleme.csv` (ham `payload`, `attack_type`, `source`, `skel`, `split` + öznitelikler)

**Adım 2'den hemen sonra çalıştırılabilir (Model eğitmeden veri kalitesi / ezber teşhisi):**

```powershell
python teshis.py
```
- Ablation (tüm özellikler / regexsiz / yalnızca regex), en yakın komşu sızıntı kontrolü, kaynak sondası ve `sonuclar/teshis_desen_kaynak.csv` raporunu üretir.

---

### Adım 3 — Model Eğitimi ve Tahmin Hatları

Adım 2 tamamlandıktan sonra ihtiyacınıza göre aşağıdaki **3 hattan** istediğinizi (veya tezin tamamını yeniden üretmek için **Hat A + Hat B**'yi) çalıştırabilirsiniz.

#### Hat A — Nihai Üretim Hattı: Ayrı RF / ET / GB + Çoğunluk Oyu *(Ana Hat)*

1. **Modelleri eğit (`egitim_ortak.py` ile +%30 mutasyon & +%30 regex-dropout dahil):**
   ```powershell
   python egitim_model_ayri_ml.py
   ```
   - **Çıktılar (`joblib/`):** `ayri_rf_{train,final}.joblib`, `ayri_et_{train,final}.joblib`, `ayri_gb_{train,final}.joblib`
   - **Çıktılar (`sonuclar/`):** `ayri_{rf,et,gb,oy}_confusion_matrix.png`, `ayri_{rf,et}_feature_importance.csv`

2. **Hemen ardından çalıştırılabilecek tahmin betikleri:**
   ```powershell
   # Önerilen kapsamlı tahmin betiği (tekil, toplu, CSV, regexsiz ezber testi)
   python tahmin_ortak.py "' OR 1=1--"
   python tahmin_ortak.py -v -r "<script>alert(1)</script>"
   python tahmin_ortak.py --csv girdi.csv
   python tahmin_ortak.py                        # etkileşimli mod

   # Alternatif (ayrı RF/ET/GB etkileşimli tahmin)
   python tahmin3__2.py "' OR 1=1--"
   ```

---

#### Hat B — Tekil RF + Karakter N-Gram NLP + FUSION & STACK *(Tez Kıyaslama Hattı)*

1. **Tekil RF ve NLP modellerini eğit** *(birbirinden bağımsız, sırası fark etmez)*:
   ```powershell
   python Deneme_train.py      # -> rf_model_{train,final}.joblib
   python Egitim_nlp.py        # -> nlp_model_{train,final}.joblib
   ```
   - `Deneme_train.py` biter bitmez tekil RF tahmini çalıştırılabilir:
     ```powershell
     python tahmin.py
     ```

2. **Birleşik modelleri (`FUSION` ve `STACK`) eğit** *(Ön koşul: `Deneme_train.py` **VE** `Egitim_nlp.py`)*:
   ```powershell
   python Egitim_birlesik.py   # -> birlesik_{train,final}.joblib
   ```

3. **Hemen ardından çalıştırılabilecek karşılaştırma ve tahmin betikleri:**
   ```powershell
   # RF vs NLP vs FUSION vs STACK test karşılaştırması ve hata analizi
   python Karsilastirma.py

   # 4 yöntemi aynı girdi üzerinde yan yana karşılaştırmalı tahmin
   python tahmin2.py "' OR 1=1--"
   python tahmin2.py --file payloadlar.txt
   python tahmin2.py
   ```

---

#### Hat C — Tek Dosya Topluluk Paketi *(Alternatif / Hızlı Hat)*

`egitim_ortak.py` genişletmesi olmadan üç ağaç modelini tek `topluluk_*.joblib` dosyasında eğitmek isterseniz:

```powershell
python egitim_toplu_ml.py     # -> topluluk_{train,final}.joblib
python tahmin3.py -v "' OR 1=1--"
```

---

### Adım 4 — Tez Değerlendirme, Tüm Tablolar ve 300 DPI Grafikler

Tüm modellerin test metriklerini, ikili (normal/saldırı) FPR/FNR tablolarını, regexsiz ablasyon sonuçlarını, Excel/LaTeX tablolarını ve karmaşıklık matrislerini üretir:

```powershell
python tez_degerlendirme.py
```

- **Zorunlu ön koşul:** `egitim_model_ayri_ml.py` (`ayri_{rf,et,gb}_train.joblib`)
- **İsteğe bağlı ek modeller:** Hat B çalıştırıldıysa (`rf_model_train`, `nlp_model_train`, `birlesik_train`) `NLP`, `FUSION` ve `STACK` otomatik olarak tablolara ve grafiklere eklenir.
- **Çıktı klasörü:** `sonuclar/tez/`

> [!IMPORTANT]
> `tez_degerlendirme.py` ve `Karsilastirma.py` veri sızıntısını önlemek için **yalnızca `*_train.joblib`** modellerini test eder. Canlı üretim tahmin betikleri (`tahmin_ortak.py`, `tahmin2.py`, `tahmin3.py`, `tahmin3__2.py`) ise varsayılan olarak tüm veriyle eğitilmiş `*_final.joblib` dosyalarını yükler (`PAYLOAD_MODEL_MODE=train` ortam değişkeniyle `train` sürümüne geçilebilir).

---

## 3. Hızlı Referans: "Hangisinden Sonra Ne Çalışır?"

| Önce Çalıştırılan Betik | Hemen Ardından Çalıştırılabilen Betikler |
| :--- | :--- |
| `dataset_ayıklama_kodu.py` | `teshis.py`, `egitim_model_ayri_ml.py`, `Deneme_train.py`, `Egitim_nlp.py`, `egitim_toplu_ml.py` |
| `egitim_model_ayri_ml.py` | `tahmin_ortak.py`, `tahmin3__2.py`, `tez_degerlendirme.py` *(4 model: RF, ET, GB, OY)* |
| `Deneme_train.py` | `tahmin.py` |
| `Deneme_train.py` + `Egitim_nlp.py` | `Egitim_birlesik.py` |
| `Egitim_birlesik.py` | `tahmin2.py`, `Karsilastirma.py` |
| `egitim_model_ayri_ml.py` + `Egitim_birlesik.py` | `tez_degerlendirme.py` *(7 modelin tamamı: RF, ET, GB, OY, NLP, FUSION, STACK)* |
| `egitim_toplu_ml.py` | `tahmin3.py` |

---

## 4. Tek Başına Çalıştırılmayan Yardımcı Modüller

| Dosya | Rolü |
| :--- | :--- |
| `yollar.py` | Klasör yollarını (`HAM`, `SENTETIK`, `COMPLETE`, `JOBLIB`, `SONUC`) sağlar. |
| `payload_features.py` | 5 katmanlı kod çözücü (`decode`) ve 96 öznitelik çıkarımı (`features`). |
| `gercek_metin.py` | `Normal_Payload_Dataset.csv` üzerinden sentetik üreteçlere düz metin havuzu sağlar. |
| `augment.py` | Eğitim zamanı mutasyon operatörleri (`SAFE_OPS`, `ATTACK_OPS`). |
| `egitim_ortak.py` | `Deneme_train.py` ve `egitim_model_ayri_ml.py` için ortak veri yükleme, +%30 mutasyon ve +%30 regex-dropout katmanı. |
| `nlp_ortak.py` | `WindowNLP` sınıfı ve ortak grup bölmesi doğrulaması (`load_split`). |
| `model.py` | `tahmin3.py` için `topluluk_*.joblib` yükleyici ve batch oylama motoru. |
| `test.py` | Eski sürümden kalma 6 satırlık özellik deneme parçacığı *(pipeline parçası değildir)*. |
