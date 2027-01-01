# Third-Party Notices & Dataset Attributions / Üçüncü Taraf Bildirimleri ve Veri Seti Atıfları

## 🇹🇷 Türkçe Özet

**MIRAS** yazılımının kaynak kodları (`app/`, `gateway/`, `Model/*.py`), arayüz tasarımları (`app/static/`), yazarlar tarafından geliştirilen sentetik veri üreteçleri (`Model/CSV/Sentetik/`) ve eğitilmiş model ağırlıkları (`*.joblib`), **Ferit Özner** ve **Efe Topçu** mülkiyetindedir ve [LICENSE](LICENSE) dosyasındaki **PolyForm Noncommercial License 1.0.0** koşulları altında lisanslanmıştır.

Buna karşılık, `Model/CSV/` ve `Model/WEKA/` dizinlerinde akademik araştırma, model eğitimi ve tekrarlanabilirlik (reproducibility) amacıyla yer alan **üçüncü taraf ham veri setleri** yazarların telif iddiası kapsamında **değildir**. Söz konusu veri setleri aşağıda listelenen kendi orijinal kaynaklarının, yazarlarının ve lisanslarının koşullarına tabidir.

---

## 🇬🇧 English Summary

The original source code (`app/`, `gateway/`, `Model/*.py`), SOC web interface (`app/static/`), author-created synthetic data generators and synthetic datasets (`Model/CSV/Sentetik/`), and trained model artifacts (`*.joblib`) of **MIRAS** are copyright © 2026-2027 **Ferit Özner** and **Efe Topçu**, licensed under the **PolyForm Noncommercial License 1.0.0** (see [LICENSE](LICENSE)).

Third-party benchmark and raw payload datasets located under `Model/CSV/` and `Model/WEKA/` are **excluded** from the PolyForm Noncommercial License claim over MIRAS. Those datasets remain the property of their respective authors/curators under their original licenses and terms listed below, and are included solely for academic research, benchmarking, and reproducibility.

---

## 1. Third-Party Datasets (`Model/CSV/` & `Model/WEKA/`)

| File(s) in Repository | Upstream Source / Project | Original License / Terms | Attribution & Reference |
| :--- | :--- | :--- | :--- |
| `csic_atomic_benign.csv`<br/>`Normal_Payload_Dataset.csv` *(derived subsets)* | **CSIC 2010 HTTP Dataset** | Academic Research Dataset *(Citation Required)* | Carmen Torrano-Giménez, Alejandro Pérez-Villegas, Gonzalo Álvarez Marañón — *Instituto de Tecnologías Físicas y de la Información (ITEFI), Consejo Superior de Investigaciones Científicas (CSIC)*, Spain. |
| `payload_full.csv` | **HttpParamsDataset** (`Morzeux/HttpParamsDataset`) | Public Research Compilation *(derived from CSIC 2010 & public security wordlists)* | Curated by **Morzeux** (`https://github.com/Morzeux/HttpParamsDataset`), incorporating benign parameters from CSIC 2010 and categorized attack payloads. |
| `Attack_Payload_Dataset.csv` *(aggregated attack samples)* | **PayloadsAllTheThings**<br/>**SecLists**<br/>**FuzzDB** | **MIT License** *(PayloadsAllTheThings)*<br/>**MIT License** *(SecLists)*<br/>**BSD / MPL-1.1** *(FuzzDB)* | • **PayloadsAllTheThings** — Copyright © Swissky (`https://github.com/swisskyrepo/PayloadsAllTheThings`)<br/>• **SecLists** — Copyright © Daniel Miessler & contributors (`https://github.com/danielmiessler/SecLists`)<br/>• **FuzzDB** — Copyright © Adam Muntner & FuzzDB contributors (`https://github.com/fuzzdb-project/fuzzdb`) |

> **Note on Derived Feature Matrices (`Complete_Dataset*.csv` / `*.arff`):**
> `Complete_Dataset.csv`, `Complete_Dataset_train.csv`, `Complete_Dataset_test.csv`, and their `.arff` counterparts contain numerical statistical feature vectors extracted via `payload_features.py`. `Complete_Dataset_inspection.csv` additionally retains raw payload strings from the upstream sources listed above for diagnostic inspection and therefore remains subject to the respective upstream dataset terms for those third-party rows.

### Academic Citation for CSIC 2010
If you use the CSIC-derived portions in academic work, please cite the original authors:
> Torrano-Giménez, C., Pérez-Villegas, A., & Álvarez, G. (2010). *An anomaly-based approach for intrusion detection in web traffic*. Journal of Information Assurance and Security, 5(4), 446–454. (CSIC 2010 HTTP Dataset, Spanish National Research Council).

---

## 2. Open-Source Software Dependencies (Not Bundled in Source Tree)

MIRAS installs or links to the following open-source libraries at build/runtime via `pip`, `Docker`, `opm`, or CDN. None of their source trees are vendored inside this repository, and each remains governed by its own permissive open-source license:

| Component | License | Usage in MIRAS |
| :--- | :--- | :--- |
| **OpenResty** (`nginx`, `LuaJIT`, `lua-resty-websocket`, `lua-cjson`) | BSD-2-Clause / MIT | Edge reverse proxy and live WebSocket frame gateway (`gateway/Dockerfile`) |
| **ledgetech/lua-resty-http** | BSD-2-Clause | Internal HTTP subrequest client from OpenResty to `/_waf/decide` |
| **FastAPI** & **Pydantic** | MIT | WAF decision engine API, admin console backend, and configuration validation |
| **Uvicorn** & **HTTPX** | BSD-3-Clause | ASGI server and asynchronous upstream HTTP client |
| **scikit-learn**, **NumPy**, **Pandas**, **SciPy**, **Joblib**, **threadpoolctl** | BSD-3-Clause | Ensemble ML training, feature vectorization, and worker inference |
| **defusedxml** | Python Software Foundation (PSF-2.0) | Safe XML/SOAP request body parsing |
| **python-dotenv** | BSD-3-Clause | Environment configuration loading |
| **Matplotlib**, **Jinja2**, **openpyxl** *(optional training/evaluation tools)* | Matplotlib (BSD-compatible) / BSD-3-Clause / MIT | Offline model evaluation charts and thesis tables (`Model/`) |
| **Inter** & **DM Mono** *(via Google Fonts CDN)* | SIL Open Font License 1.1 | Typography referenced via stylesheet link in `app/static/index.html` |
