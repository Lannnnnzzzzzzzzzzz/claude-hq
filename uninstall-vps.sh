#!/usr/bin/env bash
# Hapus SEMUA instalasi Claude HQ dari VPS ini: service, tunnel, binary, data.
# Jalan dari mana saja. Script memindahkan dirinya ke /tmp dulu karena folder proyek ikut dihapus.
if [ "$0" != "/tmp/uninstall-vps.sh" ]; then
  cp "$0" /tmp/uninstall-vps.sh && exec bash /tmp/uninstall-vps.sh
fi
echo "Menghentikan service..."
systemctl --user disable --now claude-hq claude-hq-tunnel 2>/dev/null || true
rm -f ~/.config/systemd/user/claude-hq.service ~/.config/systemd/user/claude-hq-tunnel.service
systemctl --user daemon-reload 2>/dev/null || true
echo "Menghapus tunnel Cloudflare..."
if [ -x ~/cloudflared ]; then
  ~/cloudflared tunnel delete -f claude-hq 2>/dev/null || true
fi
echo "Menghapus file..."
rm -rf ~/claude-hq ~/.cloudflared ~/cloudflared ~/MUWAN-TOKEN.txt ~/claude-hq.log
echo "Beres. Semua instalasi Claude HQ di VPS ini sudah dihapus."
echo "Satu sisa manual: record DNS 'hq' di dashboard Cloudflare (himatekom.eu.cc) boleh dihapus dari halaman DNS."
