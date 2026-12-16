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
- PostgreSQL Enzonic sudah dihubungkan ke proyek; aplikasi memakai PostgreSQL ketika `DATABASE_URL` tersedia. SQLite hanya dipakai bila `WGL_SQLITE_PATH` secara eksplisit diatur untuk pengujian/pengembangan lokal; tidak ada fallback otomatis.

## Hosting dan deployment

Enzonic adalah satu-satunya target hosting produksi yang dipilih untuk proyek ini. Konfigurasi deployment Render yang lama telah dihapus agar tidak membingungkan alur rilis. GitHub Pages hanya tersedia sebagai pratinjau manual dan tidak digunakan untuk produksi.

Runtime produksi diarahkan ke satu server Node.js agar halaman, API PostgreSQL, dan WebSocket TikTok LIVE memakai domain serta proyek Enzonic yang sama. `package.json` sekarang menyatakan tiga sinyal runtime secara eksplisit: `main: server.mjs`, `scripts.start: node server.mjs`, dan `engines.node: 22.x`. Tidak ada folder `api/` di root repository yang dapat memicu deteksi Node Functions. Enzonic mendokumentasikan bahwa server Node dengan start script dijalankan sebagai Server; FastAPI dijalankan sebagai Functions.

### Pengaturan Enzonic untuk satu server

Produksi tetap memakai proyek, domain, dan database PostgreSQL yang sudah ada. Tidak perlu membuat proyek bridge kedua atau mengganti domain.

1. Pada proyek Enzonic `word-galaxy-live`, pilih **Framework preset: Node.js** (bukan FastAPI). `package.json` menandai `server.mjs` sebagai `main` dan memiliki skrip `start` agar deteksi runtime mengarah ke server Node.
2. Pertahankan branch `main` dan root directory `./`.
3. Install command: `npm install`.
4. **Build command: kosong** dan **Output directory: kosong**. Jangan isi `npm run build` atau `dist`: proyek ini tidak memiliki skrip build dan server harus dijalankan dari root repository, bukan dipublikasikan sebagai folder static output.
5. Pastikan Node.js 22 dipilih jika pengaturan versinya tersedia.
6. Jangan menghapus atau mengganti variabel database `DATABASE_URL`. `DATABASE_URL_UNPOOLED` boleh tetap ada; aplikasi memakai `DATABASE_URL`.
7. Deploy ulang proyek yang sama. Server akan mendengarkan port dari variabel `PORT`, melayani halaman game, API skor, dan WebSocket di `/bridge/ws`.

Server mode dipilih otomatis oleh builder dari jenis aplikasi; tidak ada tombol Server Mode terpisah. Jika deployment masih menunjukkan `Functions`, periksa build log untuk alasan deteksi dan pastikan deployment memakai commit terbaru, preset Node.js, build kosong, serta output kosong. Jangan menganggap perubahan preset saja cukup. Paket gratis Server Mode memiliki satu instance 512 MB dan tidur setelah 15 menit tanpa aktivitas; koneksi LIVE yang sedang aktif dapat terputus saat instance tidur.

**Jangan** membuat ulang proyek, mengganti domain produksi, menghapus database PostgreSQL, atau mengubah kredensial database. Setelah deployment baru siap, uji `GET /health/ready`, kirim satu skor percobaan, lalu periksa `GET /api/leaderboard` dan `GET /api/mvp`. Uji koneksi LIVE hanya ketika host memang sedang siaran.

## Alamat produksi

Alamat produksi yang harus dipertahankan:
https://word-galaxy-live.enzonic.dev/

Jangan mengganti domain produksi tanpa persetujuan pemilik proyek.

## File utama

- `index.html`: antarmuka dan logika game.
- `server.mjs`: server produksi Node.js yang menyajikan game, API PostgreSQL, dan WebSocket TikTok LIVE pada domain yang sama.
- `package.json`: skrip start dan dependensi runtime produksi.
- `main.py`, `bridge.py`, `score_store.py`, `requirements.txt`: implementasi Python yang dipertahankan untuk pengembangan lokal dan pengujian kompatibilitas.
- `.github/workflows/quality-check.yml`: pemeriksaan otomatis Python, FastAPI, dan JavaScript.
- `.github/workflows/pages.yml`: pratinjau GitHub Pages manual saja; bukan hosting produksi.

## Status verifikasi terbaru

- Commit `89862bd` menambahkan pengujian integrasi terhadap PostgreSQL 17 sungguhan di layanan database sementara GitHub Actions.
- Workflow `Word Galaxy LIVE Quality Checks` untuk commit tersebut selesai dengan status **success**. Pemeriksaan mencakup kompilasi Python, smoke test FastAPI, integrasi PostgreSQL, dan sintaks JavaScript browser.
- Pengujian CI membuktikan alur kode terhadap PostgreSQL pada lingkungan CI; pengujian itu **bukan** bukti bahwa endpoint produksi Enzonic sudah berhasil tersambung. Validasi produksi tetap dilakukan melalui `GET /health/ready`, pengiriman skor, lalu pembacaan leaderboard dan MVP. Run terbaru untuk commit `424eb0f` juga lulus seluruh langkah CI.
- Setelah setiap perubahan pada branch `main`, Enzonic perlu menyelesaikan deployment baru sebelum kode terbaru dianggap aktif di domain produksi.

## Database dan leaderboard

Database PostgreSQL Enzonic sudah terhubung ke proyek dan Enzonic menyediakan variabel koneksi `DATABASE_URL` serta `DATABASE_URL_UNPOOLED`. Driver psycopg 3 sudah tercantum di `requirements.txt`. Aplikasi memakai PostgreSQL ketika `DATABASE_URL` tersedia; tabel `player_scores` dibuat otomatis saat API skor pertama kali dipakai. Tanpa `DATABASE_URL`, aplikasi tidak diam-diam membuat database SQLite sementara. SQLite hanya dapat digunakan jika `WGL_SQLITE_PATH` diatur secara eksplisit; konfigurasi produksi yang kehilangan `DATABASE_URL` akan gagal dengan HTTP 503 agar data tidak tersimpan ke filesystem sementara.

Endpoint yang disediakan: `GET /health/ready` untuk memeriksa koneksi penyimpanan, `POST /api/scores` untuk menyimpan skor, `GET /api/leaderboard` untuk papan peringkat global, dan `GET /api/mvp` untuk Global MVP. Koneksi database aktif di panel Enzonic; keberhasilan seluruh alur simpan-baca skor tetap harus dibuktikan melalui pengujian endpoint aplikasi.

## Koneksi TikTok LIVE

Runtime produksi saat ini adalah Node.js: `server.mjs` membuat satu HTTP server untuk halaman game, API PostgreSQL, dan WebSocket pada `/bridge/ws`. Skrip `npm start` menjalankan server tersebut dan server bind ke `0.0.0.0` pada port dari `PORT`. File Python `bridge.py` dan FastAPI dipertahankan untuk kompatibilitas/pengembangan; keduanya bukan entrypoint produksi Node.js.

Pada Enzonic, aplikasi yang membuka port harus terdeteksi sebagai **Server**, bukan **Functions**. Preset Node.js, skrip `start`, dan listener port harus ada bersama-sama. Setelah deploy baru, periksa build log untuk alasan pemilihan mode dan runtime log untuk baris `Word Galaxy LIVE listening on port ...`. Jika deployment masih bertanda Functions, jangan promosikan ke produksi: buka build log deployment tersebut dan periksa hasil deteksi runtime. Jangan membuat proyek atau database baru.

Halaman game otomatis memakai alamat bridge aman dari domain yang sedang dibuka (`wss://<domain>/bridge/ws` pada HTTPS). Masukkan username host TikTok tanpa tanda `@`. Browser mencoba menyambung ulang dengan jeda bertahap maksimum 30 detik; tombol Disconnect membatalkan retry. Error konfigurasi WebSocket kode 1008 tidak diulang otomatis.

Integrasi `tiktok-live-connector` adalah integrasi pihak ketiga, bukan API resmi TikTok, dan kompatibilitasnya dapat berubah. Event komentar, like, gift, dan follow belum dianggap terverifikasi sampai diuji pada sesi LIVE yang sah. Jangan pernah memasukkan password, OTP, cookie, atau token akun ke aplikasi ini.

## Batasan yang diketahui dan belum selesai

- MVP pada layar hasil dihitung lokal berdasarkan poin ronde aktif; Global MVP adalah agregat server.
- API PostgreSQL, skor, leaderboard, dan Global MVP memiliki tes integrasi CI. Tes CI bukan bukti bahwa database produksi sudah terhubung di deployment Enzonic.
- Server Node.js sudah disiapkan dalam repo, tetapi Server Mode produksi belum terverifikasi sampai build log menyatakan Server dan runtime log menunjukkan listener aktif.
- Deployment Functions sebelumnya tidak menyediakan proses WebSocket persisten. Hanya deployment Server Mode yang boleh dipakai untuk LIVE.
- Event TikTok perlu diuji saat sesi LIVE sah; audio, animasi, dan responsivitas juga perlu uji perangkat nyata.

## Menjalankan secara lokal

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

Buka `http://localhost:8000`. Untuk bridge yang dipasang pada aplikasi yang sama, gunakan `ws://localhost:8000/bridge/ws`.

### Cakupan pengujian server dan bridge

`npm test` menjalankan server Node.js terhadap PostgreSQL uji dan memverifikasi halaman utama, readiness database, penulisan skor, akumulasi skor antar-round, leaderboard, Global MVP, validasi input, endpoint health, serta kebijakan WebSocket (path khusus, penolakan origin yang tidak dipercaya, format konfigurasi, dan validasi username). Tes bridge tidak mencoba masuk ke akun TikTok sungguhan; koneksi LIVE nyata tetap memerlukan host yang sedang siaran dan username publik yang benar.
