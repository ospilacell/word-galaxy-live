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

Deployment web saat ini berjalan dalam mode Functions untuk halaman dan API. Mode ini tidak boleh dianggap sebagai bukti bahwa koneksi WebSocket TikTok LIVE berjalan terus-menerus. Bridge LIVE membutuhkan layanan Enzonic mode Server yang mendukung WebSocket persisten.

### Pengaturan Enzonic Server Mode

Untuk mengaktifkan WebSocket TikTok LIVE pada domain produksi yang sama:

1. Buka proyek `word-galaxy-live` di Enzonic Deploy.
2. Ubah mode runtime/deployment dari **Functions** menjadi **Server Mode**. Jangan membuat proyek atau domain produksi baru.
3. Gunakan branch `main`, root direktori `./`, dan perintah startup `python server.py` (entry point yang tersedia di repositori).
4. Pastikan dependensi dari `requirements.txt` terpasang dan variabel database `DATABASE_URL` tetap tersedia pada environment produksi. Jangan menghapus atau mengganti database PostgreSQL yang sudah terhubung.
5. Deploy ulang, lalu periksa `/health/ready` dan `/bridge/`. Setelah keduanya merespons, uji WebSocket `/bridge/ws` sebelum menguji akun host yang sedang LIVE.

Server Mode pada paket gratis Enzonic Deploy menyediakan satu instance dengan memori 512 MB dan dapat tidur setelah 15 menit tanpa aktivitas; permintaan berikutnya membangunkannya kembali. Artinya, koneksi LIVE yang sedang berjalan dapat terputus saat instance tidur. Untuk penggunaan siaran yang membutuhkan koneksi tanpa jeda, periksa batas paket dan kebijakan uptime yang berlaku di panel Enzonic.

**Penting:** jangan mengubah domain produksi, menghapus resource PostgreSQL, atau membuat database baru saat mengganti mode. Perubahan mode runtime harus dilakukan pada proyek produksi yang sudah ada.

## Alamat produksi

Alamat produksi yang harus dipertahankan:
https://word-galaxy-live.enzonic.dev/

Jangan mengganti domain produksi tanpa persetujuan pemilik proyek.

## File utama

- `index.html`: antarmuka dan logika game.
- `main.py`: aplikasi FastAPI yang menyajikan game dan memasang bridge di jalur `/bridge`.
- `bridge.py`: WebSocket bridge berbasis pustaka pihak ketiga TikTokLive.
- `requirements.txt`: dependensi Python.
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

Halaman game yang berhasil diterbitkan tidak otomatis berarti koneksi TikTok LIVE sudah aktif. Bridge membutuhkan proses Python yang terus berjalan dan hosting yang mendukung WebSocket persisten.

Kode bridge tersedia pada `bridge.py` dan dipasang di jalur `/bridge/ws` dalam aplikasi FastAPI. Namun, koneksi WebSocket persisten harus dijalankan melalui layanan Enzonic mode Server, bukan diasumsikan tersedia pada deployment Functions. Halaman game otomatis membentuk alamat bridge aman dari domain yang sedang dibuka (`wss://<domain>/bridge/ws` pada HTTPS), sehingga tidak perlu menyalin URL bridge secara manual. Masukkan username host TikTok tanpa tanda `@`. Bridge hanya akan aktif bila domain tersebut dilayani oleh Enzonic Server Mode yang mendukung WebSocket persisten.

Browser kini mencoba menyambung ulang setelah koneksi terputus dengan jeda bertahap (maksimum 30 detik), dan tombol Disconnect membatalkan percobaan ulang. Bridge menutup sesi browser ketika koneksi TikTok berakhir atau gagal agar mekanisme reconnect di browser dapat bekerja. Error autentikasi/konfigurasi WebSocket (kode kebijakan 1008) tidak diulang otomatis; periksa username dan konfigurasi terlebih dahulu.

Integrasi TikTokLive adalah integrasi pihak ketiga, bukan API resmi TikTok, dan kompatibilitasnya dapat berubah. Event komentar, like, gift, dan follow masih harus diuji saat akun host benar-benar sedang LIVE. Jangan pernah memasukkan password, OTP, cookie, atau token akun ke aplikasi ini.

## Batasan yang diketahui dan belum selesai

- MVP pada layar hasil dihitung lokal berdasarkan poin yang diperoleh setiap pemain pada ronde yang baru selesai; ini berbeda dari Global MVP sepanjang waktu.
- Global MVP dan papan peringkat global mengambil agregat poin dari API server, tetapi baru persisten lintas perangkat setelah PostgreSQL Enzonic terpasang.
- Koneksi TikTok LIVE dan runtime WebSocket belum diverifikasi melalui sesi LIVE nyata.
- Deployment halaman/API dalam mode Functions tidak membuktikan proses bridge Python berjalan; bridge memerlukan layanan Server yang mendukung WebSocket persisten.
- Alur tulis-baca leaderboard perlu dites melalui API aplikasi meskipun database sudah aktif dan terhubung di Enzonic.
- Audio dan animasi sudah ditambahkan di kode, tetapi belum diuji lintas perangkat dan browser secara menyeluruh.

## Menjalankan secara lokal

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

Buka `http://localhost:8000`. Untuk bridge yang dipasang pada aplikasi yang sama, gunakan `ws://localhost:8000/bridge/ws`.
