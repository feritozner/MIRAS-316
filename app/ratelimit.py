import time


class Buckets:
    """Anahtar (IP) başına token bucket. Tek event loop'ta çalıştığı için kilit gerekmez."""

    def __init__(self, max_keys: int = 100_000):
        self.d: dict[str, tuple[float, float]] = {}
        self.max_keys = max_keys

    def take(self, key: str, cost: float, rate: float, burst: float):
        """-> (izin_verildi, beklenecek_saniye)"""
        now = time.monotonic()
        tokens, last = self.d.get(key, (burst, now))
        tokens = min(burst, tokens + (now - last) * rate)
        ok = tokens >= cost
        self.d[key] = (tokens - cost if ok else tokens, now)
        if len(self.d) > self.max_keys:
            self._gc(now, rate, burst)
        return ok, 0.0 if ok else (cost - tokens) / rate

    def _gc(self, now, rate, burst):
        # tamamen dolmuş (boşta) kovaları sil; hâlâ çoksa hepsini sıfırla (bellek saldırısına karşı)
        self.d = {k: v for k, v in self.d.items() if v[0] + (now - v[1]) * rate < burst}
        if len(self.d) > self.max_keys:
            self.d.clear()