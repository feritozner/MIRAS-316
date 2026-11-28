"""
Evrensel istek ayrıştırıcı. Path, query, header, cookie ve body'yi
(JSON, XML/SOAP, form-urlencoded, multipart, ham metin) düz Item listesine çevirir.
Her Item: nerede bulundu (where), tam yol (path), anahtar (key), değer (value).
"""
import re
import zlib
import email
import email.policy
import json
from dataclasses import dataclass
from urllib.parse import parse_qsl, unquote

from defusedxml import ElementTree as DET

MAX_DEPTH = 32
MAX_RAW = 65536

_PLAIN = re.compile(r"[A-Za-z0-9_\-]{1,64}")   # zararsız anahtar adları modele gitmez
_PP = {"__proto__", "constructor", "prototype"}

def decode_body(headers, body: bytes, limit: int) -> bytes:
    """gzip/deflate gövdeyi açar. Açılmış boyut limiti aşarsa limit+1 bayt döner (-> 'çok büyük' sayılır)."""
    enc = next((v for k, v in headers if k.lower() == "content-encoding"), "")
    if not body or not enc or len(body) > limit:
        return body
    for e in reversed([x.strip().lower() for x in enc.split(",") if x.strip()]):
        if e == "identity":
            continue
        if e in ("gzip", "x-gzip"):
            wbits = [16 + zlib.MAX_WBITS]
        elif e == "deflate":
            wbits = [zlib.MAX_WBITS, -zlib.MAX_WBITS]   # zlib sarmalı ve ham deflate
        else:
            return body                                   # br, zstd vb. desteklenmiyor
        for w in wbits:
            try:
                body = zlib.decompressobj(w).decompress(body, limit + 1)   # zip bomb koruması
                break
            except zlib.error:
                continue
        else:
            return body
        if len(body) > limit:
            return body
    return body


def _pairs(pairs):
    """Tekrarlanan JSON anahtarlarında hiçbir değer kaybolmasın (parser farklılığı ile atlatmayı önler)."""
    out = {}
    for k, v in pairs:
        if k in out:
            n = 1
            while f"{k}__dup{n}" in out:
                n += 1
            out[f"{k}__dup{n}"] = out[k]
        out[k] = v
    return out

@dataclass
class Item:
    where: str
    path: str
    key: str
    value: str | None = None


class Collector:
    def __init__(self, limit: int):
        self.items: list[Item] = []
        self.limit = limit

    def add(self, where, path, key, value=None):
        if len(self.items) < self.limit:
            self.items.append(Item(where, path, key, value))

    def add_key(self, where, path, key):
        """Anahtar adının kendisi saldırı taşıyabilir ($ne, a[$gt], __proto__ ...). Zararsız adlar atlanır."""
        if not key:
            return
        if key.lower() in _PP:
            self.add(where, path + "#key", key, path)   # 'constructor.prototype' gibi zincirleri de yakalar
        elif not _PLAIN.fullmatch(key):
            self.add(where, path + "#key", key, key)


def _s(v) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def walk_json(node, path, key, c, depth=0, where="body"):
    if depth > MAX_DEPTH:
        c.add(where, path, key, json.dumps(node)[:4096])
        return
    if isinstance(node, dict):
        for k, v in node.items():
            k = str(k)
            p = f"{path}.{k}" if path else k
            c.add_key(where, p, k)
            if isinstance(v, (dict, list)):
                c.add(where, p, k)  # container anahtarı da incelenir
                walk_json(v, p, k, c, depth + 1, where)
            else:
                c.add(where, p, k, _s(v))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            p = f"{path}[{i}]"
            if isinstance(v, (dict, list)):
                walk_json(v, p, key, c, depth + 1, where)
            else:
                c.add(where, p, key, _s(v))
    else:
        c.add(where, path or "$", key, _s(node))


def walk_xml(el, path, c, depth=0, where="body"):
    if depth > MAX_DEPTH:
        c.add(where, path, "", DET.tostring(el, encoding="unicode")[:4096])
        return
    tag = el.tag.split("}")[-1] if isinstance(el.tag, str) else "?"
    p = f"{path}.{tag}" if path else tag
    c.add_key(where, p, tag)
    for ak, av in el.attrib.items():
        ak = ak.split("}")[-1]
        c.add_key(where, f"{p}@{ak}", ak)
        c.add(where, f"{p}@{ak}", ak, av)
    c.add(where, p, tag, (el.text or "").strip() or None)
    for ch in el:
        walk_xml(ch, p, c, depth + 1, where)
        tail = (ch.tail or "").strip()
        if tail:
            c.add(where, p, tag, tail)


_CD_NAME_RAW = re.compile(r'\bname\s*=\s*(?:"([^"\r\n]*)"|\'([^\'\r\n]*)\'|([^;\r\n]+))', re.I)
_CD_FILE_RAW = re.compile(r'\bfilename\s*=\s*(?:"([^"\r\n]*)"|\'([^\'\r\n]*)\'|([^;\r\n]+))', re.I)


def parse_multipart(ctype, body, c) -> bool:
    raw = b"Content-Type: " + ctype.encode("latin-1", "replace") + b"\r\nMIME-Version: 1.0\r\n\r\n" + body
    msg = email.message_from_bytes(raw, policy=email.policy.HTTP)
    if not msg.is_multipart():
        return False
    for part in msg.iter_parts():
        cd = str(part.get("content-disposition") or "")
        name = str(part.get_param("name", header="content-disposition") or "")
        if not name and cd:
            m = _CD_NAME_RAW.search(cd)
            name = (m.group(1) or m.group(2) or m.group(3) or "").strip() if m else ""
        name = name or "part"
        c.add_key("body", name, name)

        fname = part.get_filename()
        if not fname and cd:
            m = _CD_FILE_RAW.search(cd)
            fname = (m.group(1) or m.group(2) or m.group(3) or "").strip() if m else None
        if fname:
            c.add("body", f"{name}.filename", "filename", fname)

        part_ct = str(part.get("content-type") or "").strip()
        if part_ct:
            c.add_key("body", f"{name}.content-type", part_ct)

        payload = part.get_payload(decode=True) or b""
        value = None
        if payload and b"\x00" not in payload[:1024]:
            value = payload[:MAX_RAW].decode("utf-8", errors="replace")
        c.add("body", name, name, value)
    return True


def parse_body(ctype: str, body: bytes, c: Collector):
    ct = ctype.lower()
    text = body.decode("utf-8", errors="replace")
    head = text.lstrip("\ufeff \t\r\n")[:1]
    n = len(c.items)
    try:
        if "multipart/form-data" in ct and parse_multipart(ctype, body, c):
            return
        if "x-www-form-urlencoded" in ct:
            for k, v in parse_qsl(text, keep_blank_values=True):
                c.add_key("body", k, k)
                c.add("body", k, k, v)
            return
        is_xml = head == "<" or ("xml" in ct and head not in ("{", "["))
        if not is_xml and ("json" in ct or head in ("{", "[")):
            walk_json(json.loads(text, object_pairs_hook=_pairs), "", "", c)
            return
        if is_xml:
            walk_xml(DET.fromstring(body.lstrip(b"\xef\xbb\xbf \t\r\n")), "", c)
            c.add("body", "body", "", text[:MAX_RAW])
            return
    except Exception:
        del c.items[n:]  # yarım kalan ayrıştırmayı at, ham metne düş
        text = re.sub(r"^\s*<\?xml[^>]*\?>\s*", "", text)  # bozuk XML'de başlık satırı modeli yanıltmasın
    c.add("body", "body", "", text[:MAX_RAW])


def parse_request(headers, raw_path: str, query_string: str, body: bytes | None, s) -> list[Item]:
    c = Collector(s.max_items)

    if s.inspect_path:
        for i, seg in enumerate(x for x in unquote(raw_path).split("/") if x):
            c.add("path", f"path[{i}]", "", seg)

    if s.inspect_query and query_string:
        for k, v in parse_qsl(query_string, keep_blank_values=True):
            c.add_key("query", k, k)
            c.add("query", k, k, v)

    ignore = set(s.ignore_headers)
    ctype = ""
    for name, value in headers:
        n = name.lower()
        if n == "content-type":
            ctype = value
        if n in ignore:
            continue
        if n == "cookie":
            if s.inspect_cookies:
                for pair in value.split(";"):
                    k, _, v = pair.strip().partition("=")
                    if k:
                        uk = unquote(k)
                        c.add_key("cookie", uk, uk)
                        c.add("cookie", uk, uk, unquote(v))
            continue  # cookie, inspect_cookies kapalıyken header olarak da taranmaz
        if s.inspect_headers:
            c.add_key("header", n, n)
            c.add("header", n, n, value)

    if s.inspect_body and body:
        parse_body(ctype, body, c)

    return c.items


_SOCKETIO_PREFIX = re.compile(r"^\d+(?:/[^,]+,)?(?=[{\[])")


def parse_ws_message(body: bytes | None, s) -> list[Item]:
    """WebSocket mesaj gövdesini (JSON, Socket.IO 42[...], XML, form-urlencoded veya düz metin) where='ws' olarak ayrıştırır."""
    c = Collector(s.max_items)
    if not body or not s.inspect_websocket:
        return c.items
    text = body.decode("utf-8", errors="replace")
    stripped = text.lstrip("\ufeff \t\r\n")
    if not stripped:
        return c.items
    # Socket.IO / Engine.IO çerçeve önekini (örn. 42["chat", {...}] veya 42/nsp,["chat", ...]) temizle
    candidate = _SOCKETIO_PREFIX.sub("", stripped, count=1)
    head = candidate[:1]
    try:
        if head in ("{", "["):
            walk_json(json.loads(candidate, object_pairs_hook=_pairs), "", "", c, where="ws")
            return c.items
        if head == "<":
            walk_xml(DET.fromstring(candidate.encode("utf-8")), "", c, where="ws")
            # <script>1</script> gibi geçerli XML olan XSS yüklerinde etiket adı kaybolmasın diye ham metni de ekle
            c.add("ws", "message", "", stripped[:MAX_RAW])
            return c.items
    except Exception:
        del c.items[:]
        text = re.sub(r"^\s*<\?xml[^>]*\?>\s*", "", text)
    # Düz metin (ve varsa key=value&... çiftleri)
    c.add("ws", "message", "", text[:MAX_RAW])
    if "=" in stripped and "\n" not in stripped and " " not in stripped[:64]:
        for k, v in parse_qsl(stripped, keep_blank_values=True):
            c.add_key("ws", k, k)
            c.add("ws", k, k, v)
    return c.items
