local cjson = require "cjson.safe"
local http  = require "resty.http"

local DECIDE_URL = os.getenv("WAF_DECIDE_URL") or "http://waf:8080"
local TOKEN      = os.getenv("WAF_DECIDE_TOKEN") or ""
local FAIL_OPEN  = os.getenv("WAF_FAIL_OPEN") == "1"   -- MIRAS erişilemezse trafiği geçir (1) / reddet (0)
local HARD_CAP   = 10 * 1024 * 1024                    -- bundan büyük gövde MIRAS'a gönderilmez (client_body_buffer_size ile aynı)

local function reply(status, body, retry_after)
    ngx.status = status
    ngx.header["Content-Type"] = "application/json"
    if retry_after then ngx.header["Retry-After"] = retry_after end
    ngx.print(body)
    return ngx.exit(ngx.HTTP_OK)
end

local function unavailable(err)
    ngx.log(ngx.ERR, "waf karar hatası: ", err)
    if FAIL_OPEN then return end
    return reply(503, '{"error":"WAF unavailable"}', "1")
end

-- Gövde
ngx.req.read_body()
local body = ngx.req.get_body_data()
local oversize = false
if body then
    if #body > HARD_CAP then oversize = true; body = "" end
elseif ngx.req.get_body_file() then
    oversize = true                       -- gövde diske taşmış: incelenemeyecek kadar büyük
end
body = body or ""

-- Header'lar (orijinal harf büyüklüğüyle)
local hdrs, n = {}, 0
for k, v in pairs(ngx.req.get_headers(0, true)) do
    if type(v) == "table" then
        for _, x in ipairs(v) do n = n + 1; hdrs[n] = { k, tostring(x) } end
    else
        n = n + 1; hdrs[n] = { k, tostring(v) }
    end
end

local payload, err = cjson.encode({
    method    = ngx.req.get_method(),
    ip        = ngx.var.remote_addr,
    uri       = ngx.var.request_uri,       -- ham yol + query string
    headers   = hdrs,
    body      = ngx.encode_base64(body),
    oversize  = oversize,
})
if not payload then return unavailable(err) end

local httpc = http.new()
httpc:set_timeouts(1000, 3000, 7000)       -- bağlan / gönder / oku (ms); MIRAS iç zaman aşımı 5 sn
local res, rerr = httpc:request_uri(DECIDE_URL .. "/_waf/decide", {
    method  = "POST",
    body    = payload,
    headers = { ["Content-Type"] = "application/json", ["X-WAF-Token"] = TOKEN },
    keepalive_timeout = 60000,
    keepalive_pool    = 512,
})
if not res then return unavailable(rerr) end

if res.status == 204 then return end       -- izin verildi: nginx isteği uygulamaya iletir

-- engellendi: MIRAS'ın cevabı aynen istemciye döner
local ra = res.headers["Retry-After"]
return reply(res.status, res.body or "", ra)