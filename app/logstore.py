import atexit
import json
import os
import queue
import sqlite3
import threading
import time
import uuid
from collections import Counter, deque
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(os.getenv("WAF_DB_PATH") or Path(__file__).resolve().parent.parent / "data" / "waf.db")
MAX_VALID = 1000        # bellekte tutulacak valid istek sayısı
VALID_TTL = 300         # valid kayıtlar bu kadar saniyede bir tamamen silinir
FLUSH_EVERY = 0.3       # DB yazıcı bekleme süresi (sn)
BATCH = 500             # tek transaction'daki en fazla olay

_lock = threading.Lock()
_valid = deque(maxlen=MAX_VALID)   # en yeni başta
_delta = Counter()                 # henüz DB'ye yazılmamış sayaç farkları
_bans: dict[str, dict] = {}        # ip -> {"ip", "until", "reason", "created_at"}
_q = queue.Queue(maxsize=20000)
_stop = threading.Event()
_thread = None
_dropped = 0

SCHEMA = """
CREATE TABLE IF NOT EXISTS events(
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  id TEXT UNIQUE NOT NULL,
  t REAL NOT NULL,
  ts TEXT NOT NULL,
  ip TEXT, method TEXT, path TEXT,
  action TEXT NOT NULL,
  scanned INTEGER, body_skipped INTEGER,
  labels TEXT, findings TEXT, request TEXT, hay TEXT
);
CREATE INDEX IF NOT EXISTS ix_events_t ON events(t);
CREATE INDEX IF NOT EXISTS ix_events_ip ON events(ip, t);
CREATE INDEX IF NOT EXISTS ix_events_action ON events(action, t);
CREATE TABLE IF NOT EXISTS event_labels(event_id TEXT NOT NULL, label TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_el_label ON event_labels(label, event_id);
CREATE INDEX IF NOT EXISTS ix_el_event ON event_labels(event_id);
CREATE TABLE IF NOT EXISTS counters(k TEXT PRIMARY KEY, v INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS bans(
  ip TEXT PRIMARY KEY,
  until REAL NOT NULL,
  reason TEXT NOT NULL DEFAULT '',
  created_at REAL NOT NULL,
  unbanned_at REAL NOT NULL DEFAULT 0
);
"""
_INSERT = ("INSERT OR IGNORE INTO events(id,t,ts,ip,method,path,action,scanned,body_skipped,"
           "labels,findings,request,hay) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)")
_LIST_COLS = "id,t,ts,ip,method,path,action,scanned,body_skipped,labels,findings"


def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=10, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA synchronous=NORMAL")
    return c


def _hay(e):
    return " ".join([str(e.get("ip", "")), str(e.get("path", "")), str(e.get("method", "")), str(e["action"]),
                     *e.get("labels", []),
                     *(f"{x.get('label')} {x.get('path')} {x.get('text')}" for x in e.get("findings", []))]).lower()


def _row(e):
    return (e["id"], e["t"], e["ts"], e.get("ip"), e.get("method"), e.get("path"), e["action"],
            e.get("scanned", 0), int(bool(e.get("body_skipped"))),
            json.dumps(e.get("labels", [])), json.dumps(e.get("findings", [])),
            json.dumps(e.get("request", {})), _hay(e))


def _ev(r, full=False):
    e = {"id": r["id"], "t": r["t"], "ts": r["ts"], "ip": r["ip"], "method": r["method"], "path": r["path"],
         "action": r["action"], "scanned": r["scanned"], "body_skipped": bool(r["body_skipped"]),
         "labels": json.loads(r["labels"] or "[]"), "findings": json.loads(r["findings"] or "[]")}
    if full:
        e["request"] = json.loads(r["request"] or "{}")
    return e


# ---------------- arka plan yazıcı ----------------
def _writer():
    db = _connect()
    last_purge = time.monotonic()
    while True:
        batch = []
        try:
            batch.append(_q.get(timeout=FLUSH_EVERY))
            while len(batch) < BATCH:
                batch.append(_q.get_nowait())
        except queue.Empty:
            pass
        with _lock:
            delta = dict(_delta)
            _delta.clear()
        if batch or delta:
            try:
                with db:
                    if batch:
                        db.executemany(_INSERT, [_row(e) for e in batch])
                        db.executemany("INSERT INTO event_labels(event_id,label) VALUES(?,?)",
                                       [(e["id"], lb) for e in batch for lb in e.get("labels", [])])
                    if delta:
                        db.executemany("INSERT INTO counters(k,v) VALUES(?,?) "
                                       "ON CONFLICT(k) DO UPDATE SET v=v+excluded.v", delta.items())
            except Exception as ex:
                print(f"[waf] DB yazma hatası ({len(batch)} olay kaybedildi): {type(ex).__name__}: {ex}")
                with _lock:
                    _delta.update(delta)       # sayaçları kaybetme
        if time.monotonic() - last_purge >= VALID_TTL:
            with _lock:
                _valid.clear()
            last_purge = time.monotonic()
        if _stop.is_set() and _q.empty():
            break
    db.close()


def start():
    """Uygulama açılışında (lifespan) bir kez çağrılır."""
    global _thread
    now = time.time()
    with closing(_connect()) as c, c:
        c.executescript(SCHEMA)
        cols = [r["name"] for r in c.execute("PRAGMA table_info(bans)").fetchall()]
        if "unbanned_at" not in cols:
            c.execute("ALTER TABLE bans ADD COLUMN unbanned_at REAL NOT NULL DEFAULT 0")
        rows = c.execute("SELECT ip, until, reason, created_at FROM bans WHERE unbanned_at=0 AND (until=0 OR until>?)""", (now,)).fetchall()
    with _lock:
        _bans.clear()
        for r in rows:
            _bans[r["ip"]] = {"ip": r["ip"], "until": r["until"], "reason": r["reason"], "created_at": r["created_at"]}
    if _thread is None:
        _stop.clear()
        _thread = threading.Thread(target=_writer, name="logstore-writer", daemon=True)
        _thread.start()
        atexit.register(close)


def close():
    global _thread
    if _thread is not None:
        _stop.set()
        _thread.join(timeout=5)
        _thread = None


# ---------------- yazma ----------------
def add(ev: dict, keep_valid: bool = False) -> dict:
    global _dropped
    now = time.time()
    ev["id"] = uuid.uuid4().hex[:10]
    ev["t"] = now
    ev["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))
    with _lock:
        _delta["total"] += 1
        _delta["params"] += ev["scanned"]
        if ev["action"] == "blocked":
            _delta["blocked"] += 1
        elif ev["findings"]:
            _delta["detected"] += 1
        for lb in ev["labels"]:
            _delta[f"label:{lb}"] += 1
        if ev["action"] == "allowed":
            if keep_valid:
                _valid.appendleft(ev)       # maxlen dolunca en eski otomatik düşer
            return ev
    try:
        _q.put_nowait(ev)                   # alert / block -> DB
    except queue.Full:
        _dropped += 1
        if _dropped % 100 == 1:
            print(f"[waf] log kuyruğu dolu, {_dropped} olay düşürüldü")
    return ev


# ---------------- okuma ----------------
def _norm(v):
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return ""


def query(page=1, size=25, suspicious=False, action="", ip="", label="", q="", date_from="", date_to=""):
    f = _norm(date_from) if date_from else ""
    t = _norm(date_to) if date_to else ""
    q = q.lower().strip()
    flagged = suspicious or action == "flagged"
    want_db = action != "allowed"
    want_mem = not flagged and action in ("", "allowed")

    # --- DB (alert/block) ---
    where, args = ["1=1"], []
    if action in ("blocked", "detected"):
        where.append("action=?"); args.append(action)
    if ip:
        where.append("instr(ip,?)>0"); args.append(ip)
    if label:
        where.append("EXISTS(SELECT 1 FROM event_labels l WHERE l.event_id=events.id AND l.label=?)"); args.append(label)
    if f:
        where.append("ts>=?"); args.append(f)
    if t:
        where.append("ts<=?"); args.append(t)
    if q:
        where.append("instr(hay,?)>0"); args.append(q)
    W = " AND ".join(where)

    # --- bellek (valid) ---
    def ok(e):
        if ip and ip not in str(e.get("ip", "")): return False
        if label and label not in e.get("labels", []): return False
        if f and e["ts"] < f: return False
        if t and e["ts"] > t: return False
        if q and q not in _hay(e): return False
        return True
    with _lock:
        mem = [e for e in _valid if ok(e)] if want_mem else []

    db_total = 0
    if want_db:
        with closing(_connect()) as c:
            db_total = c.execute(f"SELECT COUNT(*) FROM events WHERE {W}", args).fetchone()[0]
    total = db_total + len(mem)
    pages = max(1, -(-total // size))
    page = min(max(1, page), pages)
    off = (page - 1) * size

    rows = []
    if want_db and db_total:
        with closing(_connect()) as c:
            cur = c.execute(f"SELECT {_LIST_COLS} FROM events WHERE {W} ORDER BY t DESC LIMIT ?", [*args, off + size])
            rows = [_ev(r) for r in cur.fetchall()]
    merged = sorted(rows + mem, key=lambda e: e["t"], reverse=True)[off:off + size]
    items = [{k: v for k, v in e.items() if k not in ("request", "t")} for e in merged]
    return {"items": items, "total": total, "page": page, "size": size, "pages": pages}


def get(eid):
    with _lock:
        e = next((x for x in _valid if x["id"] == eid), None)
    if e:
        return e
    with closing(_connect()) as c:
        r = c.execute("SELECT * FROM events WHERE id=?", (eid,)).fetchone()
    return _ev(r, True) if r else None


def stats():
    with closing(_connect()) as c:
        d = Counter({r["k"]: r["v"] for r in c.execute("SELECT k,v FROM counters")})
    with _lock:
        d.update(_delta)                    # henüz yazılmamış fark
    return {"total": d["total"], "blocked": d["blocked"], "detected": d["detected"], "params": d["params"],
            "labels": {k[6:]: v for k, v in d.items() if k.startswith("label:") and v > 0}}


def clear():
    with _lock:
        _valid.clear()
        _delta.clear()
        try:
            while True:
                _q.get_nowait()
        except queue.Empty:
            pass
    with closing(_connect()) as c, c:
        c.execute("DELETE FROM event_labels")
        c.execute("DELETE FROM events")
        c.execute("DELETE FROM counters")


def _ban_view(b: dict, now: float) -> dict:
    until = float(b["until"])
    return {
        "ip": b["ip"],
        "until": until,
        "until_ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(until)) if until > 0 else "",
        "permanent": until == 0,
        "remaining_sec": 0 if until == 0 else max(0, int(round(until - now))),
        "reason": b.get("reason", ""),
        "created_at": b["created_at"],
        "created_ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(b["created_at"])),
    }


def is_banned(ip: str) -> dict | None:
    if not ip:
        return None
    now = time.time()
    with _lock:
        b = _bans.get(ip)
        if not b:
            return None
        if 0 < b["until"] <= now:
            _bans.pop(ip, None)
            return None
        return _ban_view(b, now)


def ban_ip(ip: str, minutes: float = 0, reason: str = "manual") -> dict:
    ip = (ip or "").strip()
    now = time.time()
    until = 0.0 if minutes <= 0 else now + float(minutes) * 60.0
    with _lock:
        cur = _bans.get(ip)
        # Otomatik ban, mevcut daha uzun veya kalıcı bir banı kısaltmasın
        if cur and reason.startswith("auto:") and (cur["until"] == 0 or (until > 0 and cur["until"] > until)):
            return _ban_view(cur, now)
        entry = {"ip": ip, "until": until, "reason": reason, "created_at": now}
        _bans[ip] = entry
    with closing(_connect()) as c, c:
        c.execute("INSERT INTO bans(ip,until,reason,created_at,unbanned_at) VALUES(?,?,?,?,0) "
                  "ON CONFLICT(ip) DO UPDATE SET until=excluded.until, reason=excluded.reason, "
                  "created_at=excluded.created_at, unbanned_at=0",
                  (ip, until, reason, now))
    return _ban_view(entry, now)


def unban_ip(ip: str) -> bool:
    ip = (ip or "").strip()
    now = time.time()
    with _lock:
        removed = _bans.pop(ip, None) is not None
    with closing(_connect()) as c, c:
        # Kaydı silmek yerine unbanned_at zamanını işaretle ("Banı Kalkan IP'ler" geçmişi için)
        cur = c.execute("UPDATE bans SET unbanned_at=? WHERE ip=? AND unbanned_at=0", (now, ip))
        return removed or cur.rowcount > 0


def list_bans() -> list[dict]:
    now = time.time()
    with _lock:
        for ip, b in list(_bans.items()):
            if 0 < b["until"] <= now:
                _bans.pop(ip, None)
        active = [_ban_view(b, now) for b in _bans.values()]
    return sorted(active, key=lambda x: x["created_at"], reverse=True)


def audit_ips() -> dict:
    """Denetim kayıtları: Aktif banlı IP'ler, saldırı yapan fakat banlı olmayan IP'ler ve banı kalkmış IP'ler."""
    now = time.time()
    active_bans = list_bans()
    active_map = {b["ip"]: b for b in active_bans}

    with closing(_connect()) as c:
        ev_rows = c.execute("SELECT ip, COUNT(*) total, SUM(action='blocked') blocked, SUM(action='detected') detected, "
                            "MAX(ts) last_seen, MAX(t) last_t FROM events GROUP BY ip").fetchall()
        label_rows = c.execute("SELECT e.ip, l.label, COUNT(*) n FROM event_labels l JOIN events e ON e.id=l.event_id "
                               "GROUP BY e.ip, l.label ORDER BY n DESC").fetchall()
        ban_rows = c.execute("SELECT ip, until, reason, created_at, unbanned_at FROM bans").fetchall()

    by_ip_labels: dict[str, list[dict]] = {}
    for lr in label_rows:
        by_ip_labels.setdefault(lr["ip"] or "?", []).append({"label": lr["label"], "count": lr["n"]})

    ev_map = {r["ip"] or "?": r for r in ev_rows if (r["ip"] or "?") != "?"}
    ban_db_map = {r["ip"]: r for r in ban_rows if r["ip"]}

    all_ips = set(ev_map.keys()) | set(ban_db_map.keys()) | set(active_map.keys())
    items = []
    counts = {"banned": 0, "unbanned_attacker": 0, "former_banned": 0}

    for ip in all_ips:
        ev = ev_map.get(ip)
        act = active_map.get(ip)
        bdb = ban_db_map.get(ip)
        total = int(ev["total"]) if ev else 0
        blocked = int(ev["blocked"] or 0) if ev else 0
        detected = int(ev["detected"] or 0) if ev else 0
        last_seen = ev["last_seen"] if ev else ""
        last_t = float(ev["last_t"] or 0) if ev else 0.0

        if act:
            status = "banned"
            counts["banned"] += 1
            ban_info = act
            sort_t = max(last_t, float(act["created_at"]))
            if not last_seen:
                last_seen = act["created_ts"]
        elif bdb and (bdb["unbanned_at"] > 0 or (0 < bdb["until"] <= now)):
            status = "former_banned"
            counts["former_banned"] += 1
            ended_at = float(bdb["unbanned_at"]) if bdb["unbanned_at"] > 0 else float(bdb["until"])
            end_type = "manual" if bdb["unbanned_at"] > 0 else "expired"
            ban_info = {
                "ip": ip,
                "reason": bdb["reason"],
                "created_at": bdb["created_at"],
                "created_ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(bdb["created_at"])),
                "ended_at": ended_at,
                "ended_ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ended_at)),
                "end_type": end_type,
            }
            sort_t = max(last_t, ended_at)
            if not last_seen:
                last_seen = ban_info["ended_ts"]
        else:
            status = "unbanned_attacker"
            counts["unbanned_attacker"] += 1
            ban_info = None
            sort_t = last_t

        items.append({
            "ip": ip,
            "status": status,
            "total": total,
            "blocked": blocked,
            "detected": detected,
            "last_seen": last_seen,
            "labels": by_ip_labels.get(ip, []),
            "ban": ban_info,
            "_sort": sort_t,
        })

    items.sort(key=lambda x: (0 if x["status"] == "banned" else 1 if x["status"] == "unbanned_attacker" else 2, -x["total"], -x["_sort"]))
    for it in items:
        it.pop("_sort", None)

    return {
        "items": items,
        "summary": {
            "total": len(items),
            "banned": counts["banned"],
            "unbanned_attacker": counts["unbanned_attacker"],
            "former_banned": counts["former_banned"],
        },
    }


def threats(limit=0, minutes=0):
    """IP bazında saldırı özeti (yalnızca DB'deki alert/block). limit=0 -> tüm saldırgan IP'ler, minutes=0 -> tüm kayıtlar."""
    cutoff = time.time() - minutes * 60 if minutes > 0 else 0
    with closing(_connect()) as c:
        s = c.execute("SELECT COUNT(DISTINCT ip), COUNT(*), COALESCE(SUM(action='blocked'),0), "
                      "COALESCE(SUM(action='detected'),0) FROM events WHERE t>=?", (cutoff,)).fetchone()
        top = c.execute("SELECT l.label FROM event_labels l JOIN events e ON e.id=l.event_id WHERE e.t>=? "
                        "GROUP BY l.label ORDER BY COUNT(*) DESC LIMIT 1", (cutoff,)).fetchone()
        sql = ("SELECT ip, COUNT(*) total, SUM(action='blocked') blocked, SUM(action='detected') detected, "
               "MAX(ts) last_seen FROM events WHERE t>=? GROUP BY ip ORDER BY total DESC, last_seen DESC")
        ranked = c.execute(f"{sql} LIMIT ?", (cutoff, limit)).fetchall() if limit and limit > 0 else c.execute(sql, (cutoff,)).fetchall()
        label_rows = c.execute("SELECT e.ip, l.label, COUNT(*) n FROM event_labels l JOIN events e ON e.id=l.event_id "
                               "WHERE e.t>=? GROUP BY e.ip, l.label ORDER BY n DESC", (cutoff,)).fetchall()

    by_ip: dict[str, list[dict]] = {}
    for lr in label_rows:
        by_ip.setdefault(lr["ip"] or "?", []).append({"label": lr["label"], "count": lr["n"]})

    active_bans = list_bans()
    ban_map = {b["ip"]: b for b in active_bans}
    seen_ips = set()
    attackers = []
    for r in ranked:
        ip = r["ip"] or "?"
        seen_ips.add(ip)
        ban = ban_map.get(ip)
        attackers.append({
            "ip": ip,
            "total": r["total"],
            "blocked": r["blocked"] or 0,
            "detected": r["detected"] or 0,
            "last_seen": r["last_seen"],
            "labels": by_ip.get(ip, []),
            "banned": ban is not None,
            "ban": ban,
        })
    # Seçili zaman aralığında olayı olmasa bile aktif banlı IP'ler haritada görünsün
    for b in active_bans:
        if b["ip"] not in seen_ips and (not limit or len(attackers) < limit):
            attackers.append({
                "ip": b["ip"],
                "total": 0,
                "blocked": 0,
                "detected": 0,
                "last_seen": b["created_ts"],
                "labels": [],
                "banned": True,
                "ban": b,
            })
    return {
        "attackers": attackers,
        "bans": active_bans,
        "summary": {
            "attackers": s[0],
            "events": s[1],
            "blocked": s[2],
            "detected": s[3],
            "banned": len(active_bans),
            "top_label": top[0] if top else "",
        },
    }