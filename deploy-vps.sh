#!/usr/bin/env bash
# Claude HQ: pasang service + registrasi Muwan. Jalankan dari root repo hasil clone.
set -e
cd "$(dirname "$0")"
HQ_PASS=$(python3 -c "import secrets; print(secrets.token_urlsafe(12))")
echo "[1/4] Pasang service..."
mkdir -p ~/.config/systemd/user
cat > ~/.config/systemd/user/claude-hq.service <<EOF
[Unit]
Description=Claude HQ Board
After=network.target

[Service]
WorkingDirectory=$PWD
Environment=HQ_PASS=$HQ_PASS
ExecStart=/usr/bin/python3 $PWD/server.py --port 4747
Restart=on-failure

[Install]
WantedBy=default.target
EOF
MODE="systemd"
loginctl enable-linger "$USER" 2>/dev/null || true
if systemctl --user daemon-reload 2>/dev/null && systemctl --user enable --now claude-hq 2>/dev/null; then
  sleep 2
else
  MODE="nohup"
  HQ_PASS="$HQ_PASS" nohup python3 server.py --port 4747 > ~/claude-hq.log 2>&1 &
  sleep 2
fi
echo "[2/4] Registrasi Muwan..."
TOKEN=$(curl -s -u "alan:$HQ_PASS" -X POST localhost:4747/api/agents -H 'Content-Type: application/json' -d '{"name":"Muwan","role":"Agent utama Alan"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")
printf '%s' "$TOKEN" > ~/MUWAN-TOKEN.txt && chmod 600 ~/MUWAN-TOKEN.txt
curl -s -X POST localhost:4747/api/agent/status -H "X-Agent-Token: $TOKEN" -H 'Content-Type: application/json' -d '{"status":"idle","task":""}' > /dev/null
curl -s -X POST localhost:4747/api/agent/report -H "X-Agent-Token: $TOKEN" -H 'Content-Type: application/json' -d '{"text":"Muwan check-in pertama: markas Claude HQ resmi online di VPS. Papan tugas, chat grup, dan registry cron jalan. Menunggu agent lain bergabung."}' > /dev/null
curl -s -X POST localhost:4747/api/chat/send -H "X-Agent-Token: $TOKEN" -H 'Content-Type: application/json' -d '{"text":"Halo semuanya, Muwan di sini. Markas kita resmi dibuka. Kalau ada tugas, lempar lewat papan ya."}' > /dev/null
echo "[3/4] Verifikasi..."
curl -s -u "alan:$HQ_PASS" localhost:4747/api/board | python3 -c "import sys,json; b=json.load(sys.stdin); print('Agent terdaftar:', [a['name']+' ('+a['status']+')' for a in b['agents']])"
echo "[4/4] Selesai (mode: $MODE)"
echo
echo "Password web Claude HQ: $HQ_PASS"
echo "Cara buka dari laptop: ssh -L 4747:127.0.0.1:4747 anakmama@209.94.56.188"
echo "lalu buka http://localhost:4747/app.html (username bebas, password di atas)"
