#!/usr/bin/env bash
# Pasang Cloudflare Tunnel bernama domain sendiri untuk Claude HQ (tanpa sudo).
# Pakai: bash tunnel-domain.sh hq.domainkamu.com
# Syarat: sudah menjalankan  ~/cloudflared tunnel login  sekali (cert.pem terunduh).
set -e
HOSTNAME="${1:?Pakai: bash tunnel-domain.sh hq.domainkamu.com}"
CF=~/cloudflared
[ -x "$CF" ] || { echo "cloudflared belum ada. Unduh dulu:"; echo "curl -L https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -o ~/cloudflared && chmod +x ~/cloudflared"; exit 1; }
[ -f ~/.cloudflared/cert.pem ] || { echo "Belum login Cloudflare. Jalanin ini dulu, buka URL nya di browser laptop, pilih domainmu:"; echo "~/cloudflared tunnel login"; exit 1; }
mkdir -p ~/.cloudflared
if ! "$CF" tunnel list 2>/dev/null | grep -q "claude-hq"; then
  "$CF" tunnel create claude-hq
fi
TID=$("$CF" tunnel list | awk '/claude-hq/{print $1}' | head -1)
cat > ~/.cloudflared/config.yml <<EOF2
tunnel: $TID
credentials-file: $HOME/.cloudflared/$TID.json
ingress:
  - hostname: $HOSTNAME
    service: http://localhost:4747
  - service: http_status:404
EOF2
"$CF" tunnel route dns claude-hq "$HOSTNAME" || echo "Route DNS gagal (mungkin record sudah ada), lanjut."
mkdir -p ~/.config/systemd/user
cat > ~/.config/systemd/user/claude-hq-tunnel.service <<EOF2
[Unit]
Description=Cloudflare Tunnel Claude HQ
After=network.target

[Service]
ExecStart=$HOME/cloudflared tunnel run claude-hq
Restart=on-failure

[Install]
WantedBy=default.target
EOF2
systemctl --user daemon-reload
systemctl --user enable --now claude-hq-tunnel
sleep 5
curl -s -o /dev/null -w "Cek https://$HOSTNAME : HTTP %{http_code} (401 = kunci aktif, sehat)\n" "https://$HOSTNAME/app.html" || true
echo "Selesai. Markas online di https://$HOSTNAME/app.html"
