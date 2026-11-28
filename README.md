<div align="center">

# 🛡️ MIRAS
### **M**akine Öğrenmesi **İ**le **R**isk ve **A**nomali **S**istemi

**Makine Öğrenmesi Topluluğu ve Kural Motoru Destekli Yeni Nesil Web Uygulama Güvenlik Duvarı (WAF)**

[**🇹🇷 Türkçe**](README.md) · [**🇬🇧 English**](README_EN.md)

</div>

---

## 📌 Proje Hakkında

**MIRAS (Makine Öğrenmesi İle Risk ve Anomali Sistemi)**, web uygulamalarını ve API'leri siber saldırılara karşı gerçek zamanlı korumak için geliştirilmiş hibrit bir **Web Uygulama Güvenlik Duvarı (WAF)** ve **Güvenlik Operasyon Merkezi (SOC)** platformudur.

Klasik WAF sistemleri yalnızca sabit imza ve regex kurallarına güvendiği için karmaşık kodlama (encoding), yorum satırı dolgusu (comment stuffing) veya çoklu saldırı (polyglot) teknikleriyle atlatılabilir. **MIRAS**, gelen HTTP ve WebSocket trafiğini önce çok katmanlı bir kod çözücüden geçirir, yapısal/istatistiksel özelliklerini çıkarır ve **üç farklı makine öğrenmesi modelinden oluşan bir topluluk (Ensemble ML)** ile **deterministik kural motorunu** birleştirerek karar verir.

---

## 🖼️ Ekran Görüntüleri

> Aşağıdaki alanlara proje ekran görüntülerinizi (`docs/screenshots/` klasörüne ekleyerek) yerleştirebilirsiniz.

### 1. Güvenli Giriş & Genel Bakış (SOC Dashboard)
| Güvenli Giriş Ekranı | Güvenlik Genel Bakışı (Dashboard) |
| :---: | :---: |
| ![Giriş Ekranı](docs/screenshots/login.png) | ![Genel Bakış](docs/screenshots/dashboard.png) |

### 2. Canlı Tehdit İzleme Grafiği & IP İnceleme / Ban Paneli
| İnteraktif Tehdit Grafiği (Threat Graph) | IP Saldırı Detayı ve Banlama Paneli |
| :---: | :---: |
| ![Tehdit Grafiği](docs/screenshots/threat-graph.png) | ![IP Detay ve Ban](docs/screenshots/ip-inspector.png) |

### 3. İstek Analizi, Denetim Kayıtları & WAF Yapılandırması
| Payload Vurgulamalı İstek Detayı | Denetim Kayıtları (IP Ban Geçmişi) | WAF Yapılandırması |
| :---: | :---: | :---: |
| ![İstek Detayı](docs/screenshots/request-detail.png) | ![Denetim Kayıtları](docs/screenshots/audit-logs.png) | ![WAF Yapılandırması](docs/screenshots/configuration.png) |

---

## ⚙️ MIRAS Nasıl Çalışır? (Sistem Mimarisi)

```mermaid
flowchart LR
    C["İstemci (HTTP / WebSocket)"] --> G["Gateway (OpenResty / Nginx + Lua)"]
    G -- "1. Karar İsteği (/_waf/decide)" --> W["MIRAS WAF Motoru (FastAPI)"]
    W -- "2. Ayrıştırma & 5 Katmanlı Çözümleme" --> P["Evrensel Parser"]
    P -- "3. Mikro-Batch & LRU Önbellek" --> E["Hibrit Analiz Motoru (ML Topluluğu + Kurallar)"]
    E -- "204 İzin Ver / 403 Engelle" --> G
    G -- "Temiz Trafik" --> A["Korunan Uygulama (Upstream)"]
```

MIRAS bir isteği **4 aşamada** işler:

1. **Yüksek Hızlı Ağ Geçidi (`gateway` – OpenResty / Nginx + Lua):**
   - Dış dünyadan gelen tüm HTTP ve WebSocket trafiğini karşılar.
   - HTTP isteklerini `waf.lua` ile, canlı WebSocket bağlantılarını ve içinden akan her mesaj çerçevesini (frame) `ws.lua` ile yakalayıp iç ağdaki MIRAS motoruna (`/_waf/decide`) sorar.
2. **Evrensel İstek Ayrıştırıcı (`parser.py`):**
   - İsteğin neresinde olursa olsun tüm parametreleri (anahtar adları dahil) çıkarır:
     - **URL Path & Query Parametreleri**
     - **HTTP Header'ları ve Cookie'ler**
     - **HTTP Gövdesi:** JSON, XML/SOAP, `x-www-form-urlencoded`, `multipart/form-data` (dosya adı, alan adı, içerik) ve düz metin
     - **Canlı WebSocket Mesajları:** JSON, Socket.IO (`42[...]`), XML ve düz metin
3. **Katmanlı Kod Çözme ve Özellik Çıkarımı (`payload_features.py`):**
   - Saldırganların gizleme (obfuscation) tekniklerini boşa çıkarmak için girdi değişmeyene kadar **5 katmana kadar** otomatik çözülür:
     - URL / Percent (`%3c`, çift/üçlü `%253c`), `%uXXXX`, HTML Entity (`&lt;`, `&#x3c;`), Unicode NFKC, `\xNN`, `\uNNNN`, `0x` Hex, `CHAR()` / `String.fromCharCode()`, UTF-7 ve bağlam duyarlı Base64.
   - Uzun metinlerin içine gizlenmiş saldırıların seyrelmesini önlemek için **Odak Penceresi (Focus Window)** kullanılır ve 80'den fazla yapısal/istatistiksel özellik (entropi, token bigram imzaları, parantez/tırnak dengesi, büyük/küçük harf geçişleri ve bağlamlı desen skorları) çıkarılır.
4. **Hibrit Karar Motoru (`model.py`, `rules.py`, `engine.py`, `batcher.py`):**
   - **ML Topluluğu (Ensemble):** **Random Forest (RF)**, **Extra Trees (ET)** ve **Gradient Boosting (GB)** modelleri birlikte çalışır.
   - **Çoklu Saldırı (Polyglot) Koruması:** Saldırı güveni tek bir sınıfın olasılığından değil, toplam saldırı olasılığından (`1 - P(norm)`) hesaplanır. Böylece aynı parametreye birden fazla saldırı türü (örneğin SQLi + yorum satırında Path Traversal + SSTI) gömülse bile güven skoru düşmez ve tespit edilen tüm saldırı etiketleri (`sqli`, `path-traversal`, `ssti-csti`) olaya eklenip engellenir.
   - **Kural Motoru:** Model gerektirmeyen protokol saldırılarını (SSRF, bulut metadata erişimi, onluk/sekizlik IP gizlemeleri, LDAP Injection, Prototype Pollution, CRLF / HTTP Response Splitting) anında yakalar.
   - **Performans:** Güvenli alfanümerik değerler modele gitmez; diğer değerler **50.000 elemanlık LRU önbellek** ve **Mikro-Batching (`Batcher`)** ile çok çekirdekli worker havuzunda (`ProcessPoolExecutor`) toplu işlenir.

---

## ✨ Temel Özellikler

- **11+ Saldırı Türü Tespiti:**
  - **ML Topluluğu:** `sqli` (SQL Injection), `xss` (Cross-Site Scripting), `cmdi` (Command Injection), `path-traversal` (LFI / RFI / Path Traversal), `xxe` (XML External Entity), `ssti-csti` (Template Injection), `nosqli` (NoSQL Injection)
  - **Kural Motoru:** `ssrf` (Server-Side Request Forgery), `ldapi` (LDAP Injection), `proto-pollution` (Prototype Pollution), `crlf` (Header Injection / Response Splitting)
- **Canlı WebSocket Koruması:** Yalnızca ilk el sıkışmayı (handshake) değil, açık WebSocket tünelinden akan her mesajı (frame) gerçek zamanlı inceler; saldırı tespitinde mesajı düşürür veya bağlantıyı `1008 Policy Violation` koduyla kapatır.
- **İzleme (Monitor) ve Engelleme (Block) Modları:**
  - **İzleme Modu:** Trafiği hiç geciktirmeden geçirir, analizi arka planda yapıp şüpheli istekleri loglar.
  - **Engelleme Modu:** Saldırıları `403 Forbidden` ile durdurur.
- **Otomatik ve Manuel IP Banlama:**
  - Saldırı tespit edilen IP adreslerini ayarlanan dakika boyunca otomatik olarak banlayabilir (`auto_ban_enabled`, `auto_ban_minutes`).
  - Banlı IP'ler model veya kural motorunu yormadan doğrudan bellekteki `O(1)` tablodan `403` ile reddedilir.
- **İnteraktif Tehdit İzleme Grafiği (Threat Graph):**
  - Saldırı yapan tüm IP kaynaklarını merkezdeki MIRAS WAF düğümü etrafında canlı bir ağ grafiği olarak görselleştirir.
  - Grafikte herhangi bir IP düğümüne tıklandığında o IP'nin denediği saldırı türleri, yakalanan payload'ları ve hızlı banlama kontrolleri sağ panelde açılır.
- **Denetim Kayıtları (Audit Logs):**
  - Aktif banlı IP'leri, saldırı yapan fakat henüz banlanmamış IP'leri ve ban süresi dolmuş / banı kaldırılmış IP geçmişini tek ekrandan filtreleme ve yönetme imkanı sunar.
- **DoS ve Model Bütçesi Koruması:** IP başına istek hızı, IP başına model bütçesi ve global model bütçesi (`Token Bucket`) ile aşırı büyük gövde (`413`) koruması içerir.
- **Çift Dilli (TR / EN) SOC Paneli:** Tek tıkla Türkçe ve İngilizce arasında geçiş yapılabilen, fareyi sol kenara götürünce otomatik açılan daraltılabilir menülü modern arayüz.

---

## 🚀 Kurulum ve Çalıştırma

### Gereksinimler
- **Docker** ve **Docker Compose**

### 1. Ortam Değişkenlerini (`.env`) Ayarlayın
Proje kök dizininde bir `.env` dosyası oluşturun (veya mevcut dosyayı düzenleyin):

```env
WAF_ADMIN_USER=admin
WAF_ADMIN_PASS=GucluBirSifre123!
WAF_DECIDE_TOKEN=gateway_ile_waf_arasindaki_gizli_anahtar
WAF_UPSTREAM=host.docker.internal:5000
```

| Değişken | Açıklama |
|---|---|
| `WAF_ADMIN_USER` | Yönetim paneli kullanıcı adı |
| `WAF_ADMIN_PASS` | Yönetim paneli şifresi |
| `WAF_DECIDE_TOKEN` | `gateway` (OpenResty) ile `waf` (FastAPI) arasındaki `/_waf/decide` iletişimini koruyan gizli anahtar |
| `WAF_UPSTREAM` | Korunacak hedef uygulamanın adresi ve portu (varsayılan: `host.docker.internal:5000`) |
| `WAF_PUBLIC_PORT` | (İsteğe bağlı) WAF'ın dışarıya açılacağı HTTP portu (varsayılan: `80`) |

### 2. Docker Compose ile Başlatın

```powershell
# İmajları derleyip arka planda başlatın
docker compose up -d --build

# Konteyner durumlarını kontrol edin (waf "healthy" olmalı)
docker compose ps

# Canlı logları izleyin
docker compose logs -f
```

### 3. Kullanım ve Erişim Adresleri

- **Korunan Uygulama Trafiği (WAF Üzerinden):** `http://localhost/` (veya `ws://localhost/...`)
- **MIRAS SOC Yönetim Paneli:** `http://localhost/__waf__/`
  - `.env` dosyasındaki `WAF_ADMIN_USER` ve `WAF_ADMIN_PASS` bilgilerinizle giriş yapın.
  - **WAF Yapılandırması** sekmesinden çalışma modunu (*İzleme* / *Engelleme*), güven eşiğini, WebSocket inceleme ayarlarını ve **Otomatik IP Ban** süresini anlık olarak değiştirebilirsiniz.

### 4. Hızlı Test Komutları

```powershell
# Normal istek (Hedef uygulamaya iletilir)
curl.exe -i "http://localhost/?page=1"

# SQL Injection testi (Engelleme modunda 403 Forbidden döner)
curl.exe -i "http://localhost/?id=1'%20OR%20'1'='1'%20--"

# Çoklu saldırı (Polyglot: SQLi + Path Traversal + SSTI -> 3 etiketle yakalanır ve 403 döner)
curl.exe -i "http://localhost/?q=asd'%20or%20'1'='1'%20--%20/../../../../../etc/passwd%20--%20{{7*7}}"
```

---

## 🔒 SSL / HTTPS Sertifika Ayarları

MIRAS mimarisinde dış trafiği **`gateway` (OpenResty / Nginx)** karşıladığı için SSL/TLS sonlandırma (TLS Termination) işlemi `gateway` üzerinde yapılır; arkadaki `waf` (FastAPI) servisi iç ağda HTTP üzerinden çalışmaya devam eder.

Sistemi **HTTPS (`443`)** sunucusu olarak açmak için aşağıdaki 3 adımı uygulayın:

### 1. Sertifika Dosyalarını Yerleştirin
SSL sertifikanızı (`fullchain.pem`) ve özel anahtarınızı (`privkey.pem`) `gateway/certs/` klasörüne koyun:

```text
gateway/
└── certs/
    ├── fullchain.pem
    └── privkey.pem
```

### 2. `docker-compose.yml` Dosyasına `443` Portunu ve Sertifika Klasörünü Ekleyin
`docker-compose.yml` içindeki `gateway` servisine `443:443` portunu ve `volumes` tanımını ekleyin:

```yaml
  gateway:
    build: ./gateway
    ports:
      - "${WAF_PUBLIC_PORT:-80}:80"
      - "443:443"
    volumes:
      - ./gateway/certs:/etc/nginx/certs:ro
```

### 3. `gateway/nginx.conf.template` İçine SSL Yapılandırmasını Ekleyin
`gateway/nginx.conf.template` dosyasındaki `server` bloğuna `listen 443 ssl` ve sertifika yollarını ekleyin:

```nginx
    server {
        listen 80 backlog=4096 reuseport;
        listen 443 ssl backlog=4096 reuseport;
        http2 on;

        ssl_certificate     /etc/nginx/certs/fullchain.pem;
        ssl_certificate_key /etc/nginx/certs/privkey.pem;
        ssl_protocols       TLSv1.2 TLSv1.3;
```

*(İsteğe bağlı: Tüm HTTP `80` trafiğini otomatik olarak HTTPS'e yönlendirmek isterseniz `80` portu için ayrı bir `server { listen 80; return 301 https://$host$request_uri; }` bloğu tanımlayabilirsiniz.)*

Ardından `gateway` servisini yeniden başlatın:

```powershell
docker compose up -d --build gateway
```

> **Not:** `gateway` zaten `X-Forwarded-Proto $scheme` başlığını ilettiği için, HTTPS üzerinden giriş yapıldığında yönetim paneli oturum çerezi (`waf_session`) otomatik olarak `Secure` bayrağıyla oluşturulur.

---

## 📁 Proje Klasör Yapısı

```text
Proxy/
├── app/
│   ├── main.py              # FastAPI uygulaması, /_waf/decide ve inceleme akışı
│   ├── admin.py             # Yönetim paneli oturum, olay, tehdit, ban ve denetim API'leri
│   ├── config.py            # Dinamik WAF ayarları (data/config.json)
│   ├── parser.py            # HTTP (JSON/XML/Form/Multipart) ve WebSocket mesaj ayrıştırıcı
│   ├── payload_features.py  # 5 katmanlı kod çözücü ve 80+ yapısal/istatistiksel özellik çıkarıcı
│   ├── model.py             # RF + ExtraTrees + GradBoost topluluk modeli ve çoklu saldırı oylaması
│   ├── rules.py             # Kural tabanlı tespitler (SSRF, LDAPi, Prototype Pollution, CRLF)
│   ├── engine.py            # Model + kural sonuçlarını birleştirme ve konum/span bulucu
│   ├── batcher.py           # Asenkron mikro-batching ve 50.000 elemanlık LRU tahmin önbelleği
│   ├── logstore.py          # SQLite WAL olay/ban veritabanı ve bellek içi ban/valid önbelleği
│   ├── ratelimit.py         # Token Bucket hız sınırlayıcı
│   ├── proxy.py             # İstemci IP çözümleme ve doğrudan Python proxy yardımcıları
│   ├── labels.py            # Saldırı etiketi sabitleri
│   └── static/              # Çift dilli (TR/EN) SOC yönetim paneli (HTML, CSS, JS)
├── gateway/
│   ├── Dockerfile           # OpenResty (Nginx + Lua) ağ geçidi imajı
│   ├── nginx.conf.template  # Nginx ters proxy ve WebSocket yönlendirme şablonu
│   ├── waf.lua              # HTTP isteklerini /_waf/decide üzerinden denetleyen Lua modülü
│   └── ws.lua               # Canlı WebSocket frame'lerini denetleyen çift yönlü Lua köprüsü
├── data/                    # Kalıcı WAF yapılandırması (config.json) ve SQLite veritabanı
├── Dockerfile               # MIRAS WAF (Python / FastAPI) konteyner tanımı
├── docker-compose.yml       # Çoklu servis orkestrasyonu (waf + gateway)
├── requirements.txt         # Python bağımlılıkları
└── run.py                   # Uvicorn sunucu başlatıcı
```
