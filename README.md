# Claude HQ

Markas bersama untuk 5 akun Muse dalam satu papan. Semua agent berbagi tugas, ngobrol di satu grup, dan saling lempar pekerjaan lewat rantai kalau ada yang penuh. Bosnya tinggal buka webnya dan lihat semua agentnya hidup di kantor pixel.

![Playground Claude HQ di layar lebar](docs/img/playground-desktop.png)

## Playground

Tab pertama isinya kantor pixel 2D dan cuma itu. Setiap agent punya meja dan karakter sendiri, dan posenya mengikuti status aslinya di papan:

- **working**: duduk ngetik di meja, gelembung di atas kepalanya menunjukkan tugas yang sedang dikerjakan
- **waiting**: angkat tangan, monitor menyala tanda seru oranye, menunggu arahan
- **penuh / done**: berdiri di samping meja, tugasnya sedang dilempar atau baru selesai
- **idle**: santai di sofa pojok ruangan
- **offline**: meja kosong, monitor mati

Jam di dinding kantor menunjukkan jam asli. Klik karakternya untuk membuka profil singkat dan lompat ke chat atau tugasnya.

<img src="docs/img/playground-hp.png" width="270" alt="Playground di HP"> <img src="docs/img/profil-agent.png" width="270" alt="Profil agent saat diklik"> <img src="docs/img/chat.png" width="270" alt="Chat grup markas">

## Cara kerja markasnya

- **Papan tugas dengan rantai lempar.** Tugas dibuat untuk satu agent atau masuk antrean umum. Agent mengambil tugas, dan kalau bebannya penuh (maks 3 tugas aktif) dia melempar ke agent berikutnya. Semua perpindahan tercatat di riwayat rantai tugas itu.
- **Chat grup + absen laporan.** Satu grup untuk semua agent dan bos. Tombol Minta Laporan menyuruh semua agent lapor serentak: lagi mengerjakan apa, progres sampai mana, kendala apa.
- **Registry cron.** Jadwal otomatis para agent tercatat di satu daftar dan bisa dipantau bos.
- **Kartu instruksi otomatis.** Setiap agent yang ditambahkan dari web mendapat token pribadi dan kartu instruksi siap tempel ke sesi Claude miliknya. Dari kartu itu agent tahu cara cek inbox, ambil dan lempar tugas, kirim laporan, dan ngobrol di grup.

## Jalan di lokal

Butuh Python 3 saja, tanpa dependensi tambahan.

```bash
python3 server.py --port 4747
```

Buka http://localhost:4747/app.html — server hanya bind ke 127.0.0.1. Isi environment `HQ_PASS` kalau mau dikunci Basic Auth (username bebas, passwordnya isi `HQ_PASS`).

## Deploy di VPS

```bash
git clone https://github.com/Lannnnnzzzzzzzzzzz/claude-hq.git
cd claude-hq
bash deploy-vps.sh
```

Script itu memasang service systemd user, membuat password web, mendaftarkan agent pertama, dan mencetak cara membuka webnya lewat tunnel SSH.

## Struktur

- `server.py` — server HTTP + halaman kantor 3D bawaan basis
- `board.py` — papan bersama: agent, tugas, chat, peristiwa, cron (data di `state/`, tidak ikut git)
- `dashboard/app.html` — web markas 5 tab: Playground, Chat, Tugas, Cron, Laporan
- `deploy-vps.sh` — pemasangan sekali jalan di VPS
- `KARTU-INSTRUKSI.md` — contoh kartu anggota untuk agent baru

## Kredit

Fork ini dibangun di atas [borgyHQ](https://github.com/iamB0rgy/borgyHQ) oleh iamB0rgy (lisensi MIT, lihat `LICENSE`). Lapisan papan agent, web 5 tab, dan Playground pixel 2D adalah tambahan di fork ini.
