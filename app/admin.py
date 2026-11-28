import os
import secrets
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import ValidationError

from . import logstore
from .config import store
from .labels import LABELS
from .proxy import last_forwarded

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

ADMIN_PREFIX = "/__waf__"
USER = os.getenv("WAF_ADMIN_USER")
PASS = os.getenv("WAF_ADMIN_PASS")
if not USER or not PASS:
    raise RuntimeError("WAF_ADMIN_USER ve WAF_ADMIN_PASS .env dosyasında tanımlı olmalı.")

STATIC = Path(__file__).parent / "static"
PUBLIC_ASSETS = {"login.css", "login.js"}    # giriş sayfası oturumsuz açılır
SECURE_ASSETS = {"styles.css", "app.js"}     # panel dosyaları oturum ister
PAGE_HEADERS = {"Cache-Control": "no-store", "X-Frame-Options": "DENY"}
COOKIE = "waf_session"
TTL = 8 * 3600
_sessions: dict[str, float] = {}
_fails: dict[str, tuple[int, float]] = {}


def _admin_ip(request: Request) -> str:
    """Panel nginx arkasında çalışır; nginx'in eklediği X-Forwarded-For son değeri gerçek istemci IP'sidir."""
    return last_forwarded(request.headers.get("x-forwarded-for", "")) or (request.client.host if request.client else "?")


def auth(request: Request):
    tok = request.cookies.get(COOKIE)
    if not tok or _sessions.get(tok, 0) < time.time():
        _sessions.pop(tok, None)
        if request.url.path.startswith(ADMIN_PREFIX + "/api"):
            raise HTTPException(401, "Oturum gerekli")
        raise HTTPException(307, headers={"Location": ADMIN_PREFIX + "/login"})


router = APIRouter(prefix=ADMIN_PREFIX)          # herkese açık: login/logout/asset
secure = APIRouter(dependencies=[Depends(auth)])  # oturum gerektiren her şey


# ---------------- oturum ----------------
@router.get("/login")
def login_page():
    return FileResponse(STATIC / "login.html", headers=PAGE_HEADERS)


@router.post("/login")
def login(data: dict, request: Request):
    ip = _admin_ip(request)
    n, until = _fails.get(ip, (0, 0))
    if until > time.time():
        raise HTTPException(429, "Çok fazla deneme. Lütfen biraz bekleyin.")
    ok = (secrets.compare_digest(str(data.get("username", "")).encode(), USER.encode())
          & secrets.compare_digest(str(data.get("password", "")).encode(), PASS.encode()))
    if not ok:
        n += 1
        _fails[ip] = (0, time.time() + 60) if n >= 5 else (n, 0)
        raise HTTPException(401, "Kullanıcı adı veya şifre hatalı")
    _fails.pop(ip, None)
    now = time.time()
    for k in [k for k, v in _sessions.items() if v < now]:
        _sessions.pop(k, None)
    tok = secrets.token_urlsafe(32)
    _sessions[tok] = now + TTL
    resp = JSONResponse({"ok": True})
    resp.set_cookie(COOKIE, tok, max_age=TTL, httponly=True, samesite="strict",
                    secure=request.url.scheme == "https", path=ADMIN_PREFIX)
    return resp


@router.post("/logout")
def logout(request: Request):
    _sessions.pop(request.cookies.get(COOKIE), None)
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(COOKIE, path=ADMIN_PREFIX)
    return resp


# ---------------- statik dosyalar ----------------
@router.get("/assets/{name}")
def asset(name: str, request: Request):
    if name in SECURE_ASSETS:
        auth(request)
    elif name not in PUBLIC_ASSETS:
        raise HTTPException(404)
    return FileResponse(STATIC / name)


@router.get("", dependencies=[Depends(auth)])
@router.get("/", dependencies=[Depends(auth)])
def ui():
    return FileResponse(STATIC / "index.html", headers=PAGE_HEADERS)


# ---------------- API ----------------
@secure.get("/api/config")
def get_config():
    return {"settings": store.get().model_dump(), "labels": LABELS}


@secure.put("/api/config")
def put_config(data: dict):
    try:
        return {"settings": store.update(data).model_dump()}
    except ValidationError as e:
        raise HTTPException(422, "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors()))


@secure.get("/api/events")
def events(page: int = Query(1, ge=1), size: int = Query(25, ge=1, le=200),
           suspicious: bool = False, action: str = "", ip: str = "", label: str = "",
           q: str = "", date_from: str = "", date_to: str = ""):
    return logstore.query(page, size, suspicious, action, ip, label, q, date_from, date_to)


@secure.get("/api/events/{eid}")
def event(eid: str):
    e = logstore.get(eid)
    if not e:
        raise HTTPException(404, "Olay bulunamadı")
    return e


@secure.delete("/api/events")
def clear_events():
    logstore.clear()
    return {"ok": True}


@secure.get("/api/threats")
def threats(limit: int = Query(0, ge=0, le=5000), minutes: int = Query(0, ge=0, le=525600)):
    return logstore.threats(limit, minutes)


@secure.get("/api/bans")
def get_bans():
    return {"items": logstore.list_bans()}


@secure.get("/api/audit")
def get_audit():
    return logstore.audit_ips()


@secure.post("/api/bans")
def add_ban(data: dict):
    ip = str(data.get("ip") or "").strip()
    if not ip or ip == "?":
        raise HTTPException(422, "Geçerli bir IP adresi gerekli")
    try:
        minutes = float(data.get("minutes") or 0)
    except (TypeError, ValueError):
        raise HTTPException(422, "Geçersiz ban süresi")
    if minutes < 0 or minutes > 525600:
        raise HTTPException(422, "Ban süresi 0 (kalıcı) ile 525600 dakika arasında olmalı")
    reason = str(data.get("reason") or "manual").strip()[:120]
    return logstore.ban_ip(ip, minutes, reason)


@secure.delete("/api/bans/{ip:path}")
def remove_ban(ip: str):
    logstore.unban_ip(ip)
    return {"ok": True}


@secure.get("/api/stats")
def stats():
    return logstore.stats()


router.include_router(secure)
