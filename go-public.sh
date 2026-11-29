#!/usr/bin/env bash
# Buka Claude HQ ke internet (bind 0.0.0.0) supaya semua agent bisa nyambung langsung.
# Tetap dikunci HQ_PASS (Basic Auth) + token per agent. Jalankan dari root repo.
set -e
cd "$(dirname "$0")"
UNIT=~/.config/systemd/user/claude-hq.service
if [ -f "$UNIT" ]; then
  PASS=$(grep -oP 'HQ_PASS=\K[^ ]+' "$UNIT" | head -1)
  cat > "$UNIT" <<EOF2
[Unit]
Description=Claude HQ Board
After=network.target

[Service]
WorkingDirectory=$PWD
Environment=HQ_PASS=$PASS
ExecStart=/usr/bin/python3 $PWD/server.py --port 4747 --host 0.0.0.0
Restart=on-failure

[Install]
WantedBy=default.target
EOF2
  systemctl --user daemon-reload
  systemctl --user restart claude-hq
else
  pkill -f "server.py --port 4747" || true
  sleep 1
  PASS=$(python3 -c "import secrets; print(secrets.token_urlsafe(12))")
  HQ_PASS="$PASS" nohup python3 server.py --port 4747 --host 0.0.0.0 > ~/claude-hq.log 2>&1 &
  echo "Mode nohup, HQ_PASS baru: $PASS"
fi
if command -v firewall-cmd >/dev/null 2>&1; then
  echo "Membuka port 4747 di firewall (mungkin minta password sudo)..."
  sudo firewall-cmd --add-port=4747/tcp --permanent || true
  sudo firewall-cmd --reload || true
fi
ss -tlnp 2>/dev/null | grep 4747 || true
sleep 2
curl -s -o /dev/null -w "Cek lokal: HTTP %{http_code} (401 = kunci aktif, sehat)\n" localhost:4747/app.html
echo "Board sekarang di http://209.94.56.188:4747/app.html"
echo "Token Muwan ada di ~/MUWAN-TOKEN.txt (kirim isinya ke Muwan sekali saja biar dia bisa masuk sebagai dirinya)"
