import json
import re
import signal
from functools import lru_cache
from urllib.parse import quote, quote_plus

from .labels import BENIGN
from .rules import check as _rule_check

MAX_LEN = 8192
_SAFE = re.compile(r"[A-Za-z0-9_\-]{1,64}|[0-9.:]{1,45}")


# ---------------- worker süreç tarafı ----------------
# model.py yalnızca burada (worker içinde) import edilir; ana süreç modeli belleğe yüklemez.
def init_worker():
    signal.signal(signal.SIGINT, signal.SIG_IGN)  # Ctrl+C gürültüsünü kapat
    from .model import warmup
    warmup()


def predict_chunk(texts):
    from .model import predict_batch
    return predict_batch(texts)


# ---------------- ana süreç tarafı ----------------
def select(items, s):
    """Modele gidecek benzersiz, güvenli-olmayan değerleri seçer -> (metinler, sınır_aşıldı_mı)"""
    uniq = dict.fromkeys(it.value[:MAX_LEN] for it in items if it.value)
    out, chars, over = [], 0, False
    for t in uniq:
        if _SAFE.fullmatch(t):
            continue
        if len(out) >= s.max_model_values or chars + len(t) > s.max_model_chars:
            over = True
            break
        out.append(t)
        chars += len(t)
    return out, over


def _masked(item, s) -> bool:
    mask = set(s.mask_headers)
    return (item.where == "header" and item.key.lower() in mask) or (item.where == "cookie" and "cookie" in mask)


def locate(hay, needle):
    if not hay or not needle:
        return []
    variants = {needle, quote(needle, safe=""), quote_plus(needle),
                json.dumps(needle)[1:-1], json.dumps(needle, ensure_ascii=False)[1:-1]}
    spans = []
    for v in sorted(variants, key=len, reverse=True):
        i = hay.find(v)
        while i != -1 and len(spans) < 5:
            if not any(a < i + len(v) and i < b for a, b in spans):
                spans.append([i, i + len(v)])
            i = hay.find(v, i + len(v))
    return sorted(spans)


def _region(it, ctx):
    if it.where in ("path", "query"):
        return "line", ctx["line"]
    if it.where in ("header", "cookie"):
        name = "cookie" if it.where == "cookie" else it.key.lower()
        return f"header:{name}", ctx["headers"].get(name, "")
    return "body", ctx["body"]


@lru_cache(maxsize=20000)
def _rule_cached(text, where):
    return tuple(_rule_check(text, where))


def rule_check(text, where):
    """Kısa değerler önbelleğe alınır (uzunlar bellek şişirmesin diye alınmaz)."""
    return _rule_cached(text, where) if len(text) <= 512 else _rule_check(text, where)


def build_findings(items, s, ctx, preds):
    """Model tahmini ile kural motoru birleştirilir (aynı değer+etiket için yüksek güven kalır).
    Modele gitmeyen (güvenli / limit dışı) değerler için de kurallar çalışır."""
    findings = []
    for it in items:
        if not it.value:
            continue
        text = it.value[:MAX_LEN]
        hits = {}
        for lb, cf in preds.get(text, ()):
            if lb != BENIGN and cf > hits.get(lb, 0):
                hits[lb] = cf
        for lb, cf in rule_check(text, it.where):
            if cf > hits.get(lb, 0):
                hits[lb] = cf
        region = None
        for lb, cf in hits.items():
            if cf < s.min_confidence:
                continue
            if region is None:
                masked = _masked(it, s)
                region, hay = _region(it, ctx)
            findings.append({
                "where": it.where, "path": it.path, "region": region,
                "text": "***" if masked else text[:200],
                "label": lb, "confidence": cf,
                "spans": [[0, 3]] if masked else locate(hay, text),
            })
    return findings
