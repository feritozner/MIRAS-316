import json
import threading
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from .labels import BENIGN, LABELS
from .rules import RULE_LABELS

CONFIG_PATH = Path(__file__).resolve().parent.parent / "data" / "config.json"


class Settings(BaseModel):
    model_config = ConfigDict(extra="ignore")

    enabled: bool = True
    mode: Literal["monitor", "block"] = "monitor"
    target_url: str = os.getenv("WAF_TARGET_URL", "http://127.0.0.1:8080")
    preserve_host: bool = False
    verify_tls: bool = True
    timeout_sec: float = Field(30, gt=0, le=300)
    trust_xff: bool = False

    inspect_path: bool = True
    inspect_query: bool = True
    inspect_headers: bool = True
    inspect_cookies: bool = True
    inspect_body: bool = True
    inspect_websocket: bool = True
    ws_max_message_kb: int = Field(64, ge=1, le=10240)
    ws_close_on_block: bool = True

    min_confidence: float = Field(0.5, ge=0, le=1)
    block_labels: list[str] = Field(default_factory=lambda: [l for l in LABELS if l != BENIGN])
    ignore_headers: list[str] = Field(default_factory=lambda: ["host", "content-length", "connection", "accept-encoding"])
    mask_headers: list[str] = Field(default_factory=lambda: ["authorization", "cookie", "set-cookie", "x-api-key"])
    max_body_kb: int = Field(1024, ge=1, le=102400)
    block_oversize: bool = True   # block modunda max_body_kb'yi aşan gövdeyi 413 ile reddet
    max_items: int = Field(200, ge=10, le=10000)

    # --- DoS koruması ---
    rate_limit_enabled: bool = True
    rate_rps: float = Field(20, gt=0)             # IP başına saniyedeki istek sayısı
    rate_burst: int = Field(40, ge=1)
    model_rps: float = Field(200, gt=0)           # IP başına saniyede modele gidebilecek değer sayısı
    model_burst: int = Field(400, ge=1)
    global_model_rps: float = Field(1000, gt=0)   # tüm IP'ler toplamı (dağıtık saldırıya karşı)
    global_model_burst: int = Field(2000, ge=1)
    max_model_values: int = Field(64, ge=1, le=1000)      # tek istekte modele gidebilecek benzersiz değer
    max_model_chars: int = Field(65536, ge=1024)          # tek istekte modele gidecek toplam karakter
    auto_ban_enabled: bool = False                        # saldırı tespit edilen IP'yi otomatik banla
    auto_ban_minutes: int = Field(15, ge=1, le=525600)    # otomatik ban süresi (dakika)
    log_valid: bool = False   # deneysel: valid istekleri bellekte (son 1000) tut, 5 dk'da bir sil
    rule_labels_migrated: bool = False   # eski config.json'lara yeni kural etiketlerini bir kez ekler

    @field_validator("block_labels")
    @classmethod
    def _labels(cls, v):
        v = [x.strip().lower() for x in v]
        bad = [x for x in v if x not in LABELS or x == BENIGN]
        if bad:
            raise ValueError(f"Geçersiz etiket: {', '.join(bad)}")
        return list(dict.fromkeys(v))

    @field_validator("target_url")
    @classmethod
    def _url(cls, v: str) -> str:
        v = v.strip().rstrip("/")
        if not v.startswith(("http://", "https://")):
            raise ValueError("target_url http:// veya https:// ile başlamalı")
        return v

    @field_validator("ignore_headers", "mask_headers")
    @classmethod
    def _lower(cls, v):
        return [x.strip().lower() for x in v if x.strip()]


class Store:
    def __init__(self):
        self._lock = threading.Lock()
        self._s = Settings()
        if CONFIG_PATH.exists():
            try:
                self._s = Settings(**json.loads(CONFIG_PATH.read_text()))
            except Exception as e:
                print(f"[waf] config.json okunamadı, varsayılan ayarlar kullanılıyor: {e}")
        if not self._s.rule_labels_migrated:   # tek seferlik geçiş
            self._s = self._s.model_copy(update={
                "rule_labels_migrated": True,
                "block_labels": list(dict.fromkeys([*self._s.block_labels, *RULE_LABELS]))})
        self._save()

    def get(self) -> Settings:
        return self._s

    def update(self, data: dict) -> Settings:
        with self._lock:
            merged = {**self._s.model_dump(), **data}
            self._s = Settings(**merged)  # doğrulama hatası burada fırlar
            self._save()
            return self._s

    def _save(self):
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(json.dumps(self._s.model_dump(), indent=2))


store = Store()
