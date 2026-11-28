local ws_server = require "resty.websocket.server"
local ws_client = require "resty.websocket.client"
local cjson     = require "cjson.safe"
local http      = require "resty.http"

local DECIDE_URL = os.getenv("WAF_DECIDE_URL") or "http://waf:8080"
local TOKEN      = os.getenv("WAF_DECIDE_TOKEN") or ""
local FAIL_OPEN  = os.getenv("WAF_FAIL_OPEN") == "1"
local UPSTREAM   = os.getenv("WAF_UPSTREAM") or "host.docker.internal:5000"
local HARD_CAP   = 10 * 1024 * 1024

-- OpenResty cosocket'leri /etc/hosts dosyasını okumadığı için (örn. host.docker.internal),
-- /etc/hosts içindeki IPv4 eşleşmelerini çöz
local function resolve_hosts_ipv4(host_port)
    local host, port = string.match(host_port, "^([^:]+):(%d+)$")
    if not host then
        host, port = host_port, "80"
    end
    local f = io.open("/etc/hosts", "r")
    if f then
        for line in f:lines() do
            local ip, names = string.match(line, "^%s*(%d+%.%d+%.%d+%.%d+)%s+(.+)$")
            if ip and names then
                for name in string.gmatch(names, "%S+") do
                    if string.lower(name) == string.lower(host) then
                        f:close()
                        return ip .. ":" .. port
                    end
                end
            end
        end
        f:close()
    end
    return host .. ":" .. port
end

local RESOLVED_UPSTREAM = resolve_hosts_ipv4(UPSTREAM)

-- İstemci WebSocket bağlantısını kabul et
local wb, err = ws_server:new({
    timeout         = 60000,
    max_payload_len = HARD_CAP,
})
if not wb then
    ngx.log(ngx.ERR, "ws server başlatılamadı: ", err)
    return ngx.exit(400)
end

-- Korunan uygulamaya (upstream) WebSocket bağlantısı aç
local up, uerr = ws_client:new({
    timeout         = 60000,
    max_payload_len = HARD_CAP,
})
if not up then
    wb:send_close(1011, "Upstream client init failed")
    return
end

local req_headers = ngx.req.get_headers(0, true)
local forward_hdrs = {}
local pass_names = { "cookie", "authorization", "origin", "user-agent", "accept-language" }
for _, name in ipairs(pass_names) do
    local v = req_headers[name]
    if v then
        forward_hdrs[#forward_hdrs + 1] = name .. ": " .. (type(v) == "table" and table.concat(v, "; ") or tostring(v))
    end
end
forward_hdrs[#forward_hdrs + 1] = "X-Forwarded-For: " .. (ngx.var.remote_addr or "")
forward_hdrs[#forward_hdrs + 1] = "X-Forwarded-Proto: " .. (ngx.var.scheme or "http")
forward_hdrs[#forward_hdrs + 1] = "X-Forwarded-Host: " .. (ngx.var.http_host or "")

local protocols = nil
if req_headers["sec-websocket-protocol"] then
    local p = req_headers["sec-websocket-protocol"]
    protocols = type(p) == "table" and p or { tostring(p) }
end

local ok, cerr = up:connect("ws://" .. RESOLVED_UPSTREAM .. (ngx.var.request_uri or "/"), {
    protocols = protocols,
    headers   = forward_hdrs,
})
if not ok then
    ngx.log(ngx.ERR, "ws upstream bağlantı hatası: ", cerr)
    wb:send_close(1011, "Upstream unreachable")
    return
end

-- Karar isteklerinde gönderilecek başlık listesi
local hdrs, n = {}, 0
for k, v in pairs(req_headers) do
    if type(v) == "table" then
        for _, x in ipairs(v) do n = n + 1; hdrs[n] = { k, tostring(x) } end
    else
        n = n + 1; hdrs[n] = { k, tostring(v) }
    end
end

-- एक WebSocket mesajını MIRAS'a sor: true = ilet, false = engellendi
local function check_message(msg, oversize)
    local payload = cjson.encode({
        method   = "WS",
        ip       = ngx.var.remote_addr,
        uri      = ngx.var.request_uri,
        headers  = hdrs,
        body     = ngx.encode_base64(msg or ""),
        oversize = oversize or false,
    })
    if not payload then return FAIL_OPEN, true end

    local httpc = http.new()
    httpc:set_timeouts(1000, 3000, 7000)
    local res, rerr = httpc:request_uri(DECIDE_URL .. "/_waf/decide", {
        method            = "POST",
        body              = payload,
        headers           = { ["Content-Type"] = "application/json", ["X-WAF-Token"] = TOKEN },
        keepalive_timeout = 60000,
        keepalive_pool    = 512,
    })
    if not res then
        ngx.log(ngx.ERR, "ws waf karar hatası: ", rerr)
        return FAIL_OPEN, true
    end
    if res.status == 204 then
        return true, false
    end
    local close_ws = true
    if res.body then
        local body_json = cjson.decode(res.body)
        if body_json and body_json.close_ws == false then
            close_ws = false
        end
    end
    return false, close_ws
end

local closed = false

-- Sunucu -> İstemci akışı (doğrudan, gecikmesiz)
local function upstream_to_client()
    while not closed do
        local data, typ, rerr = up:recv_frame()
        if not data then
            if rerr and not string.find(rerr, "timeout", 1, true) then
                closed = true
                wb:send_close(1000, "Upstream closed")
                return
            end
        elseif typ == "close" then
            closed = true
            wb:send_close(1000, "Upstream closed")
            return
        elseif typ == "ping" then
            wb:send_ping(data)
        elseif typ == "pong" then
            wb:send_pong(data)
        elseif typ == "text" then
            wb:send_text(data)
        elseif typ == "binary" then
            wb:send_binary(data)
        end
    end
end

local co = ngx.thread.spawn(upstream_to_client)

-- İstemci -> Sunucu akışı (her mesaj WAF tarafından incelenir)
local chunks, chunk_len, frame_type = {}, 0, nil
while not closed do
    local data, typ, rerr = wb:recv_frame()
    if not data then
        if rerr and not string.find(rerr, "timeout", 1, true) then
            closed = true
            up:send_close(1000, "Client closed")
            break
        end
    elseif typ == "close" then
        closed = true
        up:send_close(1000, "Client closed")
        break
    elseif typ == "ping" then
        up:send_ping(data)
    elseif typ == "pong" then
        up:send_pong(data)
    elseif typ == "text" or typ == "binary" or typ == "continuation" then
        if typ ~= "continuation" then frame_type = typ end
        chunks[#chunks + 1] = data
        chunk_len = chunk_len + #data

        if rerr ~= "again" then
            local full_msg = table.concat(chunks)
            local oversize = chunk_len > HARD_CAP
            chunks, chunk_len = {}, 0

            local allowed, should_close = check_message(oversize and "" or full_msg, oversize)
            if allowed then
                if frame_type == "binary" then
                    up:send_binary(full_msg)
                else
                    up:send_text(full_msg)
                end
            else
                wb:send_text('{"status":"BLOCKED","type":"waf_block","error":"Request blocked by WAF","message":"WebSocket mesajı MIRAS WAF tarafından engellendi."}')
                if should_close then
                    closed = true
                    wb:send_close(1008, "Blocked by MIRAS WAF")
                    up:send_close(1000, "WAF policy violation")
                    break
                end
            end
        end
    end
end

ngx.thread.wait(co)
up:close()
