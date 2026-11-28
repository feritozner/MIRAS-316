from fastapi import Request, Response

HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
       "te", "trailers", "transfer-encoding", "upgrade", "content-length"}


def last_forwarded(xff: str) -> str:
    """X-Forwarded-For'un SON değeri (tek güvenilir proxy'nin eklediği), yoksa ''."""
    parts = [x.strip() for x in xff.split(",") if x.strip()]
    return parts[-1] if parts else ""


def client_ip(request: Request, s) -> str:
    if s.trust_xff:  # sadece WAF bir load balancer arkasındaysa açın
        ip = last_forwarded(request.headers.get("x-forwarded-for", ""))
        if ip:
            return ip
    return request.client.host if request.client else ""


def request_parts(request: Request):
    raw_path = (request.scope.get("raw_path") or request.url.path.encode()).decode("latin-1")
    qs = request.scope.get("query_string", b"").decode("latin-1")
    headers = [(k.decode("latin-1"), v.decode("latin-1")) for k, v in request.headers.raw]
    return raw_path, qs, headers


async def forward(request: Request, body: bytes, s, client) -> Response:
    """Eski (Python proxy) yol: isteği target_url'e iletir ve cevabı döner."""
    raw_path, qs, headers = request_parts(request)
    url = s.target_url + raw_path + (f"?{qs}" if qs else "")

    skip = HOP | {"host", "accept-encoding", "x-forwarded-for", "x-forwarded-proto", "x-forwarded-host", "x-waf-hop"}
    out = [(k, v) for k, v in headers if k.lower() not in skip]
    out.append(("accept-encoding", "gzip, deflate"))  # httpx'in çözebileceği kodlamalar
    orig_host = request.headers.get("host", "")
    if s.preserve_host:
        out.append(("host", orig_host))
    ip = request.client.host if request.client else ""
    xff = request.headers.get("x-forwarded-for")
    h = request.headers.get("x-waf-hop", "")
    out.append(("x-waf-hop", str(int(h) + 1 if h.isdigit() else 1)))
    out += [("x-forwarded-for", f"{xff}, {ip}" if xff else ip),
            ("x-forwarded-proto", request.url.scheme),
            ("x-forwarded-host", orig_host)]

    up = await client.request(request.method, url, headers=out, content=body, timeout=s.timeout_sec)

    resp = Response(content=up.content, status_code=up.status_code)
    drop = HOP | {"content-encoding"}  # içerik httpx tarafından zaten açıldı
    for k, v in up.headers.multi_items():  # birden çok Set-Cookie korunur
        if k.lower() not in drop:
            resp.headers.append(k, v)
    return resp
