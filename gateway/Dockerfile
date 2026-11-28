FROM openresty/openresty:alpine-fat

RUN apk add --no-cache gettext \
 && opm get ledgetech/lua-resty-http

COPY nginx.conf.template /etc/nginx/nginx.conf.template
COPY waf.lua /etc/nginx/lua/waf.lua
COPY ws.lua /etc/nginx/lua/ws.lua
# Windows satır sonlarını (CRLF) temizle
RUN sed -i 's/\r$//' /etc/nginx/nginx.conf.template /etc/nginx/lua/waf.lua /etc/nginx/lua/ws.lua

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD wget -qO- http://127.0.0.1/__waf__/login >/dev/null || exit 1

CMD ["/bin/sh", "-c", "UP_HOST=${WAF_UPSTREAM%%:*}; UP_PORT=${WAF_UPSTREAM##*:}; IPV4=$(awk -v h=\"$UP_HOST\" '$1 ~ /^[0-9]+\\.[0-9]+\\.[0-9]+\\.[0-9]+$/ {for(i=2;i<=NF;i++) if($i==h){print $1; exit}}' /etc/hosts); if [ -n \"$IPV4\" ]; then export WAF_UPSTREAM=\"$IPV4:$UP_PORT\"; fi; envsubst '${WAF_UPSTREAM}' < /etc/nginx/nginx.conf.template > /usr/local/openresty/nginx/conf/nginx.conf && exec openresty -g 'daemon off;'"]