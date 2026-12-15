# Word Galaxy LIVE

Game tebak kata interaktif untuk dimainkan bersama penonton siaran langsung.

## Fitur yang sudah ada di kode

- Antarmuka responsif untuk ponsel dan desktop.
- 60 kategori, masing-masing berisi 8 jawaban.
- Timer ronde 90 detik, skor, combo, layar hasil, dan MVP ronde berdasarkan poin yang diperoleh pada ronde aktif (bukan akumulasi skor sesi).
- Tebakan manual dari halaman game dan tebakan melalui komentar TikTok LIVE.
- WebSocket bridge untuk menerima komentar, like, gift, dan follow TikTok LIVE.
- Setiap 100 like membuka satu huruf selama ronde aktif.
- Follow membuka satu huruf selama ronde aktif.
- Gift dicatat di aktivitas dan membuka satu huruf selama ronde aktif.
- Power-up: reveal, tambah waktu, double points, all letters, spotlight, dan Galaxy Round.
- Efek suara berbasis Web Audio untuk mulai, jawaban benar, gift, dan akhir ronde; tersedia tombol SOUND ON/OFF.
- Animasi visual ringan dengan dukungan preferensi reduced motion.
- Skor sesi ditampilkan lokal pada browser; setiap jawaban benar dikirim ke API leaderboard server.
- API skor: `POST /api/scores`; leaderboard: `GET /api/leaderboard`.
- PostgreSQL digunakan bila `DATABASE_URL` tersedia; SQLite menjadi fallback untuk pengujian dan pengembangan lokal.

## Hosting dan deployment

Enzonic adalah satu-satunya target hosting produksi yang dipilih untuk proyek ini. Konfigurasi deployment Render yang lama telah dihapus agar tidak membingungkan alur rilis. GitHub Pages hanya tersedia sebagai pratinjau manual dan tidak digunakan untuk produksi.

Mode Enzonic yang dipakai harus mendukung proses FastAPI persisten dan WebSocket. Mode Functions tidak boleh dianggap sebagai bukti bahwa koneksi WebSocket TikTok LIVE berjalan terus-menerus.

## Alamat produksi

Alamat produksi yang harus dipertahankan:
https://word-galaxy-live-2f0466a7.enzonic.dev/

Jangan mengganti domain produksi tanpa persetujuan pemilik proyek.

## File utama

- `index.html`: antarmuka dan logika game.
- `main.py`: aplikasi FastAPI yang menyajikan game dan memasang bridge di jalur `/bridge`.
- `bridge.py`: WebSocket bridge berbasis pustaka pihak ketiga TikTokLive.
- `requirements.txt`: dependensi Python.
- `.github/workflows/quality-check.yml`: pemeriksaan otomatis Python, FastAPI, dan JavaScript.
- `.github/workflows/pages.yml`: pratinjau GitHub Pages manual saja; bukan hosting produksi.

## Database dan leaderboard

Atur environment variable `DATABASE_URL` pada Enzonic ke connection string PostgreSQL dari database Enzonic. Driver psycopg 3 sudah tercantum di `requirements.txt`. Tabel `player_scores` dibuat otomatis saat API pertama kali dipakai. Tanpa `DATABASE_URL`, aplikasi menggunakan SQLite lokal (`word_galaxy.db`), yang cocok untuk pengembangan/pengujian tetapi tidak boleh dianggap sebagai penyimpanan global yang tahan restart pada filesystem hosting sementara.

Leaderboard global baru benar-benar persisten lintas pengguna setelah `DATABASE_URL` PostgreSQL dipasang pada deployment produksi dan endpoint `/api/leaderboard` berhasil diuji. Endpoint `/health/ready` memeriksa konektivitas penyimpanan dan melaporkan `postgresql` atau `sqlite-local` tanpa membocorkan kredensial.

## Koneksi TikTok LIVE

Halaman game yang berhasil diterbitkan tidak otomatis berarti koneksi TikTok LIVE sudah aktif. Bridge membutuhkan proses Python yang terus berjalan dan hosting yang mendukung WebSocket persisten.

Jika bridge dipasang bersama aplikasi FastAPI, endpoint WebSocket adalah `/bridge/ws`. Health check bridge tersedia pada `/bridge/`. Masukkan username host TikTok tanpa tanda `@` pada halaman game.

Integrasi TikTokLive adalah integrasi pihak ketiga, bukan API resmi TikTok, dan kompatibilitasnya dapat berubah. Event komentar, like, gift, dan follow masih harus diuji saat akun host benar-benar sedang LIVE. Jangan pernah memasukkan password, OTP, cookie, atau token akun ke aplikasi ini.

## Batasan yang diketahui dan belum selesai

- MVP pada layar hasil dihitung lokal berdasarkan poin yang diperoleh setiap pemain pada ronde yang baru selesai; ini berbeda dari Global MVP sepanjang waktu.
- Global MVP dan papan peringkat global mengambil agregat poin dari API server, tetapi baru persisten lintas perangkat setelah PostgreSQL Enzonic terpasang.
- Koneksi TikTok LIVE dan runtime WebSocket pada domain produksi Enzonic belum diverifikasi melalui sesi LIVE nyata.
- Keberhasilan GitHub Actions atau deployment halaman tidak membuktikan proses bridge Python berjalan.
- PostgreSQL Enzonic belum diintegrasikan ke aplikasi.
- Audio dan animasi sudah ditambahkan di kode, tetapi belum diuji lintas perangkat dan browser secara menyeluruh.

## Menjalankan secara lokal

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

Buka `http://localhost:8000`. Untuk bridge yang dipasang pada aplikasi yang sama, gunakan `ws://localhost:8000/bridge/ws`.
