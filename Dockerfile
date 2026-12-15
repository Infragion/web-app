FROM alpine:latest
RUN apk add --no-cache curl unzip
RUN curl -L -o /tmp/xray.zip https://github.com \
    && unzip /tmp/xray.zip -d /usr/local/bin/ \
    && chmod +x /usr/local/bin/xray \
    && rm /tmp/xray.zip

RUN cat << 'EOF' > /etc/config.json
{
  "inbounds": [{
    "port": 10000,
    "listen": "0.0.0.0",
    "protocol": "vless",
    "settings": {
      "clients": [{"id": "d84c9e32-1a5b-4f8e-9c2d-7e6a5b4c3d2e"}],
      "decryption": "none"
    },
    "streamSettings": {
      "network": "ws",
      "wsSettings": {"path": "/ws-stream"}
    }
  }],
  "outbounds": [{"protocol": "freedom"}]
}
EOF

CMD ["/usr/local/bin/xray", "run", "-c", "/etc/config.json"]
