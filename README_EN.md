<div align="center">

# 🛡️ MIRAS
### **M**akine Öğrenmesi **İ**le **R**isk ve **A**nomali **S**istemi
*(Machine Learning-Based Risk and Anomaly System)*

**Next-Generation Web Application Firewall (WAF) Powered by an Ensemble ML Engine & Deterministic Rules**

[**🇹🇷 Türkçe**](README.md) · [**🇬🇧 English**](README_EN.md) · [**📄 License: PolyForm Noncommercial 1.0.0**](LICENSE)

</div>

---

## 📌 About the Project

**MIRAS (Makine Öğrenmesi İle Risk ve Anomali Sistemi — Machine Learning-Based Risk and Anomaly System)** is a real-time, hybrid **Web Application Firewall (WAF)** and **Security Operations Center (SOC)** platform designed to protect web applications and APIs against modern cyber attacks.

Traditional WAFs rely solely on static signatures and regular expressions, making them vulnerable to multi-layer encoding, comment stuffing, and polyglot payloads. **MIRAS** decodes incoming HTTP and WebSocket traffic through a multi-layer deobfuscation pipeline, extracts structural and statistical features, and combines a **three-model Machine Learning Ensemble** with a **deterministic rule engine** to detect and block attacks in real time.

---

## 🖼️ Screenshots

### 1. Secure Sign-In & Security Overview (SOC Dashboard)
| Secure Sign-In Screen | Security Overview & Live Telemetry |
| :---: | :---: |
| ![Secure Sign-In Screen](assets/login_page.png) | ![Security Overview](assets/dashboard.png) |

### 2. Request Inspection, All Requests & Investigation List
| Event Analysis with Payload Highlighting | All Requests & Multi-Attack Detection | Investigation List (Starred Events) |
| :---: | :---: | :---: |
| ![Event Analysis](assets/dashboard2.png) | ![All Requests](assets/all_request_panel.png) | ![Investigation List](assets/analyze_panel.png) |

### 3. Live Threat Graph & Audit Logs (IP Ban Management)
| Interactive Threat Graph & Source Inspector / Ban Panel | Audit Logs & IP Reputation History |
| :---: | :---: |
| ![Threat Monitoring and IP Ban](assets/Thread_inspect.png) | ![Audit Logs](assets/audit_logs.png) |

### 4. WAF Configuration & Policy Management
| General Policy & Protected Application | Inspection Scope & Blocking Labels | Header Policies, DoS & Automatic IP Ban |
| :---: | :---: | :---: |
| ![WAF Configuration 1](assets/settings_1.png) | ![WAF Configuration 2](assets/settings_2.png) | ![WAF Configuration 3](assets/settings_3.png) |

---

## ⚙️ How MIRAS Works (System Architecture)

```mermaid
flowchart LR
    C["Client (HTTP / WebSocket)"] --> G["Gateway (OpenResty / Nginx + Lua)"]
    G -- "1. Decision Request (/_waf/decide)" --> W["MIRAS WAF Engine (FastAPI)"]
    W -- "2. Universal Parsing & 5-Layer Decoding" --> P["Universal Parser"]
    P -- "3. Micro-Batch & LRU Cache" --> E["Hybrid Analysis Engine (Ensemble ML + Rules)"]
    E -- "204 Allow / 403 Block" --> G
    G -- "Clean Traffic" --> A["Protected Application (Upstream)"]
```

MIRAS processes every request in **4 stages**:

1. **High-Throughput Edge Gateway (`gateway` – OpenResty / Nginx + Lua):**
   - Receives all incoming HTTP and WebSocket traffic.
   - Intercepts HTTP requests via `waf.lua` and live WebSocket frames via `ws.lua`, querying the internal MIRAS decision service (`/_waf/decide`).
2. **Universal Request Parser (`parser.py`):**
   - Extracts all parameter keys and values regardless of where they appear:
     - **URL Path & Query Parameters**
     - **HTTP Headers & Cookies**
     - **HTTP Body:** JSON, XML/SOAP, `x-www-form-urlencoded`, `multipart/form-data` (filenames, field names, content), and plain text
     - **Live WebSocket Frames:** JSON, Socket.IO (`42[...]`), XML, and plain text
3. **Multi-Layer Decoding & Feature Extraction (`payload_features.py`):**
   - Automatically unwraps up to **5 layers** of obfuscation until the payload stabilizes:
     - URL / Percent encoding (`%3c`, double/triple `%253c`), `%uXXXX`, HTML entities (`&lt;`, `&#x3c;`), Unicode NFKC, `\xNN`, `\uNNNN`, `0x` hex, `CHAR()` / `String.fromCharCode()`, UTF-7, and context-aware Base64.
   - Applies a **Focus Window** on long inputs so padding cannot dilute attack signals, and computes 80+ structural/statistical features (Shannon entropy, token-class bigrams, quote/parenthesis balance, case flips, and context-sensitive pattern scores).
4. **Hybrid Decision Engine (`model.py`, `rules.py`, `engine.py`, `batcher.py`):**
   - **ML Ensemble:** Combines **Random Forest (RF)**, **Extra Trees (ET)**, and **Gradient Boosting (GB)**.
   - **Multi-Attack (Polyglot) Protection:** Attack confidence is computed from total attack probability (`1 - P(norm)`) rather than a single split class probability. Even when an attacker stuffs multiple attack types into one payload (e.g., SQLi + Path Traversal + SSTI inside comments), confidence stays high and all detected attack categories are attached to the event.
   - **Rule Engine:** Deterministically detects protocol-level attacks (SSRF, cloud metadata probing, decimal/octal IP obfuscation, LDAP Injection, Prototype Pollution, CRLF / HTTP Response Splitting).
   - **Performance:** Safe alphanumeric values skip the ML model; remaining values are deduplicated through a **50,000-entry LRU cache** and **Micro-Batching (`Batcher`)** across a multi-process worker pool (`ProcessPoolExecutor`).

---

## ✨ Key Features

- **11+ Attack Categories Detected:**
  - **ML Ensemble:** `sqli` (SQL Injection), `xss` (Cross-Site Scripting), `cmdi` (Command Injection), `path-traversal` (LFI / RFI / Path Traversal), `xxe` (XML External Entity), `ssti-csti` (Template Injection), `nosqli` (NoSQL Injection)
  - **Rule Engine:** `ssrf` (Server-Side Request Forgery), `ldapi` (LDAP Injection), `proto-pollution` (Prototype Pollution), `crlf` (Header Injection / Response Splitting)
- **Live WebSocket Frame Inspection:** Inspects both the initial HTTP Upgrade handshake and every client-to-server WebSocket frame in real time; either drops malicious frames or terminates the connection with WebSocket code `1008 (Policy Violation)`.
- **Monitor & Block Modes:**
  - **Monitor Mode:** Zero-latency asynchronous background inspection for safe production observation.
  - **Block Mode:** Synchronous inspection that rejects malicious requests with `403 Forbidden`.
- **Automatic & Manual IP Banning:**
  - Automatically bans attacking IP addresses for a configurable duration in minutes (`auto_ban_enabled`, `auto_ban_minutes`).
  - Banned IPs are rejected in `O(1)` time from an in-memory lookup table backed by SQLite persistence.
- **Interactive Threat Graph:**
  - Visualizes all attacking IP sources around the central MIRAS WAF hub on a zoomable, pannable radial network graph.
  - Clicking any IP node opens its attack distribution, captured payloads, and one-click ban controls in the side inspector.
- **Audit Logs & IP Reputation History:**
  - Filter and manage actively banned IPs, unbanned attacking IPs, and previously unbanned / expired IP history in one unified view.
- **DoS & Model Budget Protection:** Per-IP request rate limiting, per-IP model budget, global model budget (`Token Bucket`), and oversize body rejection (`413`).
- **Bilingual (TR / EN) SOC Console:** Instant Turkish ↔ English switching and an auto-expanding left sidebar that slides open on mouse hover.

---

## 🚀 Installation & Usage

### Prerequisites
- **Docker** and **Docker Compose**

### 1. Configure Environment Variables (`.env`)
Copy `.env.example` to `.env` in the project root directory and update the values (or create a new `.env` file):

```env
WAF_ADMIN_USER=admin
WAF_ADMIN_PASS=StrongPassword123!
WAF_DECIDE_TOKEN=shared_secret_between_gateway_and_waf
WAF_UPSTREAM=host.docker.internal:5000
```

| Variable | Description |
|---|---|
| `WAF_ADMIN_USER` | Admin console username |
| `WAF_ADMIN_PASS` | Admin console password |
| `WAF_DECIDE_TOKEN` | Shared secret protecting `/_waf/decide` between `gateway` and `waf` |
| `WAF_UPSTREAM` | Target application host and port to protect (default: `host.docker.internal:5000`) |
| `WAF_PUBLIC_PORT` | (Optional) Public HTTP port exposed by the gateway (default: `80`) |

### 2. Build and Start with Docker Compose

```powershell
# Build images and start services in the background
docker compose up -d --build

# Check service health (waf should become "healthy")
docker compose ps

# Follow live logs
docker compose logs -f
```

### 3. Accessing the WAF & Admin Console

- **Protected Application Traffic (via WAF):** `http://localhost/` (or `ws://localhost/...`)
- **MIRAS SOC Admin Console:** `http://localhost/__waf__/`
  - Sign in with `WAF_ADMIN_USER` and `WAF_ADMIN_PASS`.
  - Use the **WAF Configuration** tab to switch between *Monitor* and *Block* modes, adjust confidence thresholds, configure WebSocket frame inspection, and enable **Automatic IP Banning**.

### 4. Quick Test Commands

```powershell
# Benign request (Forwarded to upstream application)
curl.exe -i "http://localhost/?page=1"

# SQL Injection test (Returns 403 Forbidden in Block mode)
curl.exe -i "http://localhost/?id=1'%20OR%20'1'='1'%20--"

# Multi-attack / Polyglot test (SQLi + Path Traversal + SSTI -> Detected with all 3 labels and blocked)
curl.exe -i "http://localhost/?q=asd'%20or%20'1'='1'%20--%20/../../../../../etc/passwd%20--%20{{7*7}}"
```

---

## 🔒 SSL / HTTPS Certificate Setup

In the MIRAS architecture, external traffic is handled by **`gateway` (OpenResty / Nginx)**. Therefore, SSL/TLS termination is configured on `gateway`, while the internal `waf` (FastAPI) service continues to run over HTTP inside the Docker network.

To serve traffic over **HTTPS (`443`)**, follow these 3 steps:

### 1. Place Your Certificate Files
Put your SSL certificate (`fullchain.pem`) and private key (`privkey.pem`) inside `gateway/certs/`:

```text
gateway/
└── certs/
    ├── fullchain.pem
    └── privkey.pem
```

### 2. Expose Port `443` and Mount the Certificates in `docker-compose.yml`
Update the `gateway` service in `docker-compose.yml` to expose port `443` and mount `./gateway/certs`:

```yaml
  gateway:
    build: ./gateway
    ports:
      - "${WAF_PUBLIC_PORT:-80}:80"
      - "443:443"
    volumes:
      - ./gateway/certs:/etc/nginx/certs:ro
```

### 3. Add SSL Directives to `gateway/nginx.conf.template`
Add `listen 443 ssl` and the certificate paths to the `server` block in `gateway/nginx.conf.template`:

```nginx
    server {
        listen 80 backlog=4096 reuseport;
        listen 443 ssl backlog=4096 reuseport;
        http2 on;

        ssl_certificate     /etc/nginx/certs/fullchain.pem;
        ssl_certificate_key /etc/nginx/certs/privkey.pem;
        ssl_protocols       TLSv1.2 TLSv1.3;
```

*(Optional: To redirect all HTTP port `80` traffic to HTTPS automatically, add a separate `server { listen 80; return 301 https://$host$request_uri; }` block.)*

Rebuild and restart the `gateway` container:

```powershell
docker compose up -d --build gateway
```

> **Note:** Because `gateway` forwards `X-Forwarded-Proto $scheme`, the admin console session cookie (`waf_session`) is automatically issued with the `Secure` attribute when accessed over HTTPS.

---

## 📁 Project Structure

```text
Proxy/
├── app/
│   ├── main.py              # FastAPI application, /_waf/decide endpoint, and inspection pipeline
│   ├── admin.py             # Admin console auth, events, threats, bans, and audit APIs
│   ├── config.py            # Dynamic WAF configuration model & persistence (data/config.json)
│   ├── parser.py            # Universal HTTP (JSON/XML/Form/Multipart) & WebSocket frame parser
│   ├── payload_features.py  # 5-layer decoder and 80+ structural/statistical feature extractor
│   ├── model.py             # RF + ExtraTrees + GradBoost ensemble & multi-attack voting
│   ├── rules.py             # Deterministic rule checks (SSRF, LDAPi, Prototype Pollution, CRLF)
│   ├── engine.py            # Combines ML + rule findings and locates payload highlight spans
│   ├── batcher.py           # Async micro-batcher and 50,000-entry LRU prediction cache
│   ├── logstore.py          # SQLite WAL event/ban store and in-memory ban/valid cache
│   ├── ratelimit.py         # Token Bucket rate limiter
│   ├── proxy.py             # Client IP extraction and direct Python proxy helpers
│   ├── labels.py            # Attack category constants
│   └── static/              # Bilingual (TR/EN) SOC admin console (HTML, CSS, JS)
├── gateway/
│   ├── Dockerfile           # OpenResty (Nginx + Lua) gateway image
│   ├── nginx.conf.template  # Nginx reverse proxy & WebSocket routing template
│   ├── waf.lua              # Lua access handler querying /_waf/decide for HTTP requests
│   └── ws.lua               # Bidirectional Lua WebSocket bridge inspecting live frames
├── assets/                  # SOC admin console screenshots
├── data/                    # Persisted WAF settings (config.json) and SQLite database
├── Dockerfile               # MIRAS WAF (Python / FastAPI) container definition
├── docker-compose.yml       # Multi-container orchestration (waf + gateway)
├── requirements.txt         # Python dependencies
└── run.py                   # Uvicorn server entrypoint
```

---

## 📄 License & Third-Party Notices

Copyright © 2026-2027 **Ferit Özner** and **Efe Topçu**.

The original source code (`app/`, `gateway/`, `Model/*.py`), SOC web console (`app/static/`), author-created synthetic data generators and synthetic datasets (`Model/CSV/Sentetik/`), and trained model artifacts (`*.joblib`) of MIRAS are licensed under the [**PolyForm Noncommercial License 1.0.0**](LICENSE) (`PolyForm-Noncommercial-1.0.0`):

- **Permitted Uses:** Free to use, study, modify, and redistribute for noncommercial purposes—including personal study, academic research, education, charitable organizations, and public-interest testing.
- **Restrictions:** Selling the software, offering it as a commercial product or hosted/managed service (SaaS / Managed WAF), or using it in commercial business operations is **strictly prohibited** without a separate commercial license from the copyright holders.
- **Third-Party Datasets & Open-Source Attributions:** Third-party benchmark and raw payload datasets under `Model/CSV/` and `Model/WEKA/` (*CSIC 2010 HTTP Dataset*, *HttpParamsDataset*, *PayloadsAllTheThings*, *SecLists*, *FuzzDB*) are **excluded** from the PolyForm Noncommercial License claim and remain governed by their respective upstream licenses and citation terms. See [**THIRD_PARTY_NOTICES.md**](THIRD_PARTY_NOTICES.md) for full dataset citations and open-source dependency notices.
