# MIRAS (`Model Create`) Gerekli Kütüphaneler (`requirements.md`)

Bu doküman, `Model Create/` klasöründeki tüm veri hazırlama, model eğitimi, teşhis, değerlendirme ve tahmin betiklerinin çalışması için gereken Python sürümü ve üçüncü parti kütüphaneleri listeler.

---

## 1. Python Sürümü

- **Önerilen:** Python **3.10 – 3.14** (64-bit)
- **Not:** `scikit-learn` ile kaydedilen `.joblib` modelleri, eğitildikleri `scikit-learn` ve `numpy` sürümüne duyarlıdır. Farklı bir bilgisayarda veya sanal ortamda sürüm uyuşmazlığı alınırsa, modelleri yeni ortamda yeniden eğitmeniz önerilir (bkz. `CALISTIRMA_SIRASI.md`).

---

## 2. Hızlı Kurulum

### Tüm Paketleri Tek Komutla Kurma *(Önerilen)*

```powershell
pip install numpy pandas scikit-learn joblib matplotlib threadpoolctl openpyxl jinja2
```

### Yalnızca Zorunlu Çekirdek Paketleri Kurma *(Excel/LaTeX çıktısı hariç)*

```powershell
pip install numpy pandas scikit-learn joblib matplotlib threadpoolctl
```

### Sanal Ortam (`venv`) ile Temiz Kurulum

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install numpy pandas scikit-learn joblib matplotlib threadpoolctl openpyxl jinja2
```

---

## 3. `requirements.txt` İle Kurulum

Aynı klasörde yer alan `requirements.txt` dosyasını doğrudan aşağıdaki komutla kurabilirsiniz:

```powershell
pip install -r requirements.txt
```

`requirements.txt` içeriği:

```txt
# Çekirdek veri işleme ve makine öğrenmesi
numpy>=1.26
pandas>=2.1
scikit-learn>=1.4
joblib>=1.3
matplotlib>=3.8
threadpoolctl>=3.2

# İsteğe bağlı: tez_degerlendirme.py için Excel (.xlsx) ve LaTeX (.tex) çıktıları
openpyxl>=3.1
jinja2>=3.1
```

---

## 4. Kütüphane Bazlı Kullanım Haritası

### Zorunlu Kütüphaneler

| Kütüphane | Kullanım Amacı | Kullanan Başlıca Betikler |
| :--- | :--- | :--- |
| **`numpy`** | Sayısal dizi/matris işlemleri, çoğunluk oyu (`oy_ver`), olasılık birleştirme ve pencere özetleme | `dataset_ayıklama_kodu.py`, `egitim_*.py`, `Deneme_train.py`, `Egitim_*.py`, `nlp_ortak.py`, `Karsilastirma.py`, `tez_degerlendirme.py`, `tahmin*.py`, `model.py`, `teshis.py` |
| **`pandas`** | CSV okuma/yazma, 96 öznitelikli veri çerçeveleri, hata/metrik tabloları | `payload_features.py`, `dataset_ayıklama_kodu.py`, `sentetik_sqli_dataset_uret.py`, `egitim_*.py`, `Deneme_train.py`, `Egitim_*.py`, `Karsilastirma.py`, `tez_degerlendirme.py`, `tahmin*.py`, `teshis.py` |
| **`scikit-learn`** | `RandomForestClassifier`, `ExtraTreesClassifier`, `HistGradientBoostingClassifier`, `LogisticRegression`, `TfidfVectorizer`, `StratifiedGroupKFold`, `GridSearchCV`, `cross_val_predict` ve metrikler | `dataset_ayıklama_kodu.py`, `egitim_*.py`, `Deneme_train.py`, `Egitim_*.py`, `nlp_ortak.py`, `Karsilastirma.py`, `tez_degerlendirme.py`, `teshis.py` |
| **`joblib`** | Eğitilmiş modellerin `joblib/` altına serileştirilmesi (`.joblib`) ve `mmap_mode` ile yüklenmesi | `Deneme_train.py`, `egitim_model_ayri_ml.py`, `egitim_toplu_ml.py`, `Egitim_nlp.py`, `Egitim_birlesik.py`, `Karsilastirma.py`, `tez_degerlendirme.py`, `tahmin*.py`, `model.py` |
| **`matplotlib`** | Karmaşıklık matrisleri ve 300 DPI tez değerlendirme grafiklerinin (`Agg` arka ucuyla) kaydedilmesi | `Deneme_train.py`, `egitim_model_ayri_ml.py`, `egitim_toplu_ml.py`, `Egitim_nlp.py`, `Egitim_birlesik.py`, `Karsilastirma.py`, `tez_degerlendirme.py` |
| **`threadpoolctl`** | `model.py` içinde BLAS/OpenMP iş parçacığı sayısını `1`'e sabitleme *(paralellik süreç havuzundan yönetilir)* | `model.py` (`tahmin3.py` tarafından import edilir) |

> **Not:** `scipy` paketi doğrudan import edilmese de `scikit-learn` tarafından arka planda (özellikle `TfidfVectorizer` seyrek matrisleri için) otomatik olarak kurulur ve kullanılır.

### İsteğe Bağlı Kütüphaneler *(Tez Raporlama)*

| Kütüphane | Kullanım Amacı | Kurulu Değilse Ne Olur? |
| :--- | :--- | :--- |
| **`openpyxl`** | `tez_degerlendirme.py` betiğinin çok sekmeli `sonuclar/tez/tez_sonuclar.xlsx` dosyasını üretmesi | Hata vermez; Excel atlanır, tüm `.csv` tabloları normal şekilde üretilir. |
| **`jinja2`** | `tez_degerlendirme.py` betiğinin `DataFrame.to_latex()` ile `sonuclar/tez/tez_tablo_*.tex` dosyalarını üretmesi | Hata vermez; LaTeX tabloları atlanır, `.csv` ve grafikler normal şekilde üretilir. |

---

## 5. Ek Kurulum Gerektirmeyen Standart Python Modülleri

Aşağıdaki modüller Python'un standart kütüphanesiyle hazır gelir (`pip` kurulumu gerekmez):

`base64`, `binascii`, `collections`, `csv`, `fnmatch`, `functools`, `html`, `itertools`, `math`, `os`, `pathlib`, `random`, `re`, `shutil`, `string`, `sys`, `time`, `unicodedata`, `urllib.parse`, `warnings`, `zlib`.
