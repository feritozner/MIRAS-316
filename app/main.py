import asyncio
import base64
import json
import multiprocessing
import os
import secrets
import traceback
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from . import logstore
from .admin import PASS, router as admin_router
from .batcher import Batcher
from .config import store
from .engine import build_findings, init_worker, predict_chunk, select
from .parser import decode_body, parse_request, parse_ws_message
from .proxy import client_ip, forward, last_forwarded, request_parts
from .ratelimit import Buckets

WORKERS = int(os.getenv("WAF_WORKERS", str(max(1, min(4, (os.cpu_count() or 2) - 1)))))
MP = multiprocessing.get_context("spawn")
MAX_PENDING = 1000        # monitor modunda arka plan analiz kuyruğu sınırı
MAX_QUEUE = 2000          # model kuyruğunda bekleyen benzersiz değer sınırı
LOG_BODY_LIMIT = 16384    # olay kaydında saklanan gövde uzunluğu (bayt)
DECIDE_TOKEN = os.getenv("WAF_DECIDE_TOKEN", "")

req_rl = Buckets()    # IP başına istek hızı
model_rl = Buckets()  # IP başına + global model bütçesi


def _new_pool():
    return ProcessPoolExecutor(max_workers=WORKERS, initializer=init_worker, mp_context=MP)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logstore.start()
    if PASS == "admin":
        print("⚠️  Varsayılan yönetici şifresi kullanılıyor! WAF_ADMIN_PASS ortam değişkenini ayarlayın.")
    limits = httpx.Limits(max_connections=200, max_keepalive_connections=200, keepalive_expiry=30)
    app.state.clients = {
        True: httpx.AsyncClient(verify=True, follow_redirects=False, limits=limits),
        False: httpx.AsyncClient(verify=False, follow_redirects=False, limits=limits),
    }
    app.state.pool = _new_pool()
    app.state.batcher = Batcher(lambda: app.state.pool, predict_chunk, WORKERS)
    app.state.tasks = set()
    loop = asyncio.get_running_loop()
    await asyncio.gather(*[loop.run_in_executor(app.state.pool, int, 0) for _ in range(WORKERS)])
    yield
    app.state.pool.shutdown(wait=False, cancel_futures=True)
    for c in app.state.clients.values():
        await c.aclose()
    logstore.close()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(admin_router)  # catch-all'dan ÖNCE tanımlanmalı


# ---------------- yardımcılar ----------------
def _deny(code: int, msg: str, wait: float = 0, **extra):
    h = {"Retry-After": str(max(1, int(wait + 0.999)))} if code in (429, 503) else None
    return JSONResponse({"error": msg, **extra}, status_code=code, headers=h)


def _log_rejected(ip, method, path, label, body_skipped):
    """İncelemeye girmeden reddedilen istek (gövde çok büyük / parametre limiti) için olay kaydı."""
    return logstore.add({"ip": ip, "method": method, "path": path[:2000], "action": "blocked",
                         "scanned": 0, "body_skipped": body_skipped, "labels": [label], "findings": [],
                         "request": {"headers": [], "body": "", "truncated": False}})


async def _read_body(request: Request, limit: int):
    """Gövdeyi sınırlı okur -> (body, sınır_aşıldı_mı). Aşılırsa okumayı hemen keser."""
    cl = request.headers.get("content-length")
    if cl and cl.isdigit() and int(cl) > limit:   # başlık büyük diyorsa hiç okuma
        return b"", True
    buf = bytearray()
    async for chunk in request.stream():          # chunked istekler için de sınır geçerli
        buf += chunk
        if len(buf) > limit:
            return b"", True
    return bytes(buf), False


def _body_text(body: bytes, skipped: bool) -> str:
    if not body:
        return ""
    if skipped:
        return f"[gövde çok büyük: {len(body)} bayt, incelenmedi]"
    if b"\x00" in body[:1024]:
        return f"[binary veri: {len(body)} bayt]"
    return body[:LOG_BODY_LIMIT].decode("utf-8", errors="replace")


def _model_budget(ip: str, n: int, s):
    """n değerlik model maliyetini IP ve global kovadan düşer -> (ok, bekleme)."""
    cost = min(n, s.model_burst, s.global_model_burst)
    ok, wait = model_rl.take(ip, cost, s.model_rps, s.model_burst)
    if ok:
        ok, wait = model_rl.take("*", cost, s.global_model_rps, s.global_model_burst)
    return ok, wait


def _edge_ip(headers, remote, s):
    """nginx arkasında istemci IP'si: trust_xff açıksa X-Forwarded-For'un son değeri, değilse nginx'in gördüğü adres."""
    if s.trust_xff:
        ip = last_forwarded(",".join(v for k, v in headers if k.lower() == "x-forwarded-for"))
        if ip:
            return ip
    return remote


# ---------------- inceleme ----------------
async def _inspect(app, info, body, s):
    """Engellenecekse Response, aksi halde None döner."""
    method, ip, raw_path, qs, headers = info
    is_ws = method == "WS"
    if is_ws:
        if not s.inspect_websocket:
            return None
        max_bytes = s.ws_max_message_kb * 1024
        skipped = len(body) > max_bytes
        items = [] if skipped else parse_ws_message(body, s)
    else:
        max_bytes = s.max_body_kb * 1024
        body = decode_body(headers, body, max_bytes)
        skipped = len(body) > max_bytes
        items = parse_request(headers, raw_path, qs, None if skipped else body, s)
    line = raw_path + (f"?{qs}" if qs else "")
    block_mode = s.mode == "block"
    ws_extra = {"close_ws": s.ws_close_on_block} if is_ws else {}

    texts, over = select(items, s)
    if over or len(items) > s.max_items:  # çok fazla parametre / değer
        if block_mode:
            ev = _log_rejected(ip, method, line, "limit-exceeded", skipped)
            return _deny(413, "Too many parameters", event_id=ev["id"], **ws_extra)
        # monitor: seçilen ilk N değer incelenir, gerisi atlanır

    if texts and s.rate_limit_enabled:
        ok, wait = _model_budget(ip, len(texts), s)
        if not ok:
            return _deny(429, "Rate limit exceeded", wait, **ws_extra) if block_mode else None

    batcher = app.state.batcher
    if batcher.load() > MAX_QUEUE:
        return _deny(503, "WAF busy", 1, **ws_extra) if block_mode else None
    try:
        preds = await batcher.predict(texts)
    except asyncio.TimeoutError:
        return _deny(503, "WAF busy", 1, **ws_extra) if block_mode else None

    mask = set(s.mask_headers)
    hdrs = [(k, "***" if k.lower() in mask else v) for k, v in headers]
    ctx = {"line": line,
           "headers": {k.lower(): v for k, v in hdrs},
           "body": _body_text(body, skipped)}
    findings = build_findings(items, s, ctx, preds)

    labels = sorted({f["label"] for f in findings})
    matched_policy = len(labels) >= 2 or any(lb in s.block_labels for lb in labels)
    blocked = block_mode and matched_policy
    if s.auto_ban_enabled and matched_policy and ip and ip != "?":
        logstore.ban_ip(ip, s.auto_ban_minutes, reason="auto:" + ",".join(labels[:4]))
    action = "blocked" if blocked else ("detected" if findings else "allowed")
    ev = logstore.add({
        "ip": ip, "method": method, "path": line[:2000],
        "action": action, "scanned": len(texts), "body_skipped": skipped,
        "labels": labels,
        "findings": findings[:50],
        "request": {"headers": hdrs, "body": ctx["body"], "truncated": len(body) > LOG_BODY_LIMIT},
    }, keep_valid=s.log_valid)
    if blocked:
        return _deny(403, "Request blocked by WAF", event_id=ev["id"], **ws_extra)
    return None


async def _guarded_inspect(app, info, body, s):
    """_inspect'i hatalara karşı korur; model havuzu çökerse yeniden kurar ve 503 döner."""
    pool = app.state.pool
    try:
        return await _inspect(app, info, body, s)
    except BrokenProcessPool:
        print("[waf] model havuzu çöktü, yeniden başlatılıyor")
        if app.state.pool is pool:  # aynı anda tek kez yeniden kur
            app.state.pool = _new_pool()
            pool.shutdown(wait=False, cancel_futures=True)
        return _deny(503, "WAF busy", 1)
    except Exception:
        traceback.print_exc()
        return _deny(503, "WAF analysis error", 1)


async def _run_inspection(app, info, body, s):
    """block: analizi bekler, engellenecekse Response döner.
    monitor: analizi arka plana atar (istek gecikmez), her zaman None döner."""
    if s.mode == "block":
        return await _guarded_inspect(app, info, body, s)
    if len(app.state.tasks) < MAX_PENDING:
        t = asyncio.create_task(_guarded_inspect(app, info, body, s))
        app.state.tasks.add(t)
        t.add_done_callback(app.state.tasks.discard)
    return None


# ---------------- route'lar ----------------
@app.post("/_waf/decide")
async def decide(request: Request):
    """nginx/OpenResty karar isteği: 204 = ilet, diğer kodlar = engelle (cevap istemciye aynen döner)."""
    tok = request.headers.get("x-waf-token", "")
    if not DECIDE_TOKEN or not secrets.compare_digest(tok.encode(), DECIDE_TOKEN.encode()):
        return _deny(401, "Invalid decision token")
    s = store.get()
    if not s.enabled:
        return Response(status_code=204)
    try:
        d = json.loads((await request.body()).decode("utf-8", errors="replace"))
        headers = [(str(k), str(v)) for k, v in (d.get("headers") or [])]
        method = str(d.get("method") or "GET")
        raw_path, _, qs = str(d.get("uri") or "/").partition("?")
        body = base64.b64decode(d.get("body") or "")
        oversize = bool(d.get("oversize"))
        remote = str(d.get("ip") or "")
    except Exception:
        return _deny(400, "Bad decision request")

    ip = _edge_ip(headers, remote, s)
    is_ws = method == "WS"
    ws_extra = {"close_ws": s.ws_close_on_block} if is_ws else {}

    ban = logstore.is_banned(ip)
    if ban is not None:
        ev = _log_rejected(ip, method, raw_path, "ip-banned", False)
        return _deny(403, "IP address is banned", ban["remaining_sec"], event_id=ev["id"], **ws_extra)

    if is_ws and not s.inspect_websocket:
        return Response(status_code=204)

    if s.rate_limit_enabled:
        ok, wait = req_rl.take(ip, 1, s.rate_rps, s.rate_burst)
        if not ok:  # monitor: trafiği düşürme, analizi atla
            return _deny(429, "Rate limit exceeded", wait, **ws_extra) if s.mode == "block" else Response(status_code=204)

    max_kb = s.ws_max_message_kb if is_ws else s.max_body_kb
    if s.mode == "block" and s.block_oversize and (oversize or len(body) > max_kb * 1024):
        ev = _log_rejected(ip, method, raw_path, "body-too-large", True)
        return _deny(413, "WebSocket message too large" if is_ws else "Request body too large", event_id=ev["id"], **ws_extra)

    resp = await _run_inspection(request.app, (method, ip, raw_path, qs, headers), body, s)
    return resp if resp is not None else Response(status_code=204)


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"])
async def gateway(path: str, request: Request):
    """Eski (Python proxy) yol: incele ve target_url'e kendisi ilet. Karşılaştırma testleri için tutuluyor."""
    h = request.headers.get("x-waf-hop", "")
    if h.isdigit() and int(h) >= 3:  # target_url WAF'ın kendisini gösteriyorsa döngüyü kes
        return JSONResponse({"error": "Loop detected", "detail": "target_url WAF'ın kendisini gösteriyor olabilir"}, status_code=508)
    s = store.get()
    inspect = s.enabled
    ip = client_ip(request, s)

    if inspect:
        ban = logstore.is_banned(ip)
        if ban is not None:
            ev = _log_rejected(ip, request.method, request.url.path, "ip-banned", False)
            return _deny(403, "IP address is banned", ban["remaining_sec"], event_id=ev["id"])

    if inspect and s.rate_limit_enabled:
        ok, wait = req_rl.take(ip, 1, s.rate_rps, s.rate_burst)
        if not ok:
            if s.mode == "block":
                return _deny(429, "Rate limit exceeded", wait)
            inspect = False  # monitor: trafiği düşürme, sadece analizi atla

    if inspect and s.mode == "block" and s.block_oversize:
        body, too_big = await _read_body(request, s.max_body_kb * 1024)
        if too_big:
            ev = _log_rejected(ip, request.method, request.url.path, "body-too-large", True)
            return _deny(413, "Request body too large", event_id=ev["id"])
    else:
        body = await request.body()

    if inspect:
        raw_path, qs, headers = request_parts(request)
        resp = await _run_inspection(request.app, (request.method, ip, raw_path, qs, headers), body, s)
        if resp is not None:
            return resp

    try:
        return await forward(request, body, s, request.app.state.clients[s.verify_tls])
    except httpx.HTTPError as e:
        return JSONResponse({"error": "Upstream unreachable", "detail": type(e).__name__}, status_code=502)
