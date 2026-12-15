# Word Galaxy LIVE

Game tebak kata interaktif untuk dimainkan bersama penonton siaran langsung.

## Fitur

- Antarmuka responsif untuk ponsel dan desktop dengan layout LIVE vertikal.
- **60 kategori**, masing-masing berisi 8 jawaban.
- Ronde dengan timer, skor, combo, papan peringkat lokal, dan layar hasil.
- Tebakan manual langsung dari halaman game.
- WebSocket bridge untuk menerima komentar, like, gift, dan follow TikTok LIVE.
- Setiap 100 like membuka satu huruf; follow membuka satu huruf.
- Power-up: reveal, tambah waktu, double points, all letters, spotlight, dan Galaxy Round.

## Alamat aplikasi

Alamat Enzonic yang digunakan untuk proyek ini:

https://word-galaxy-live-2f0466a7.enzonic.dev/

## File utama

- `index.html`: antarmuka dan logika game.
- `main.py`: aplikasi FastAPI yang menyajikan game dan memasang bridge di jalur `/bridge`.
- `bridge.py`: WebSocket bridge berbasis TikTokLive.
- `requirements.txt`: dependensi Python.
- `.github/workflows/pages.yml`: workflow publikasi GitHub Pages untuk situs statis.

## Koneksi TikTok LIVE

Halaman game yang berhasil diterbitkan tidak otomatis berarti koneksi TikTok LIVE sudah aktif. Bridge membutuhkan proses Python yang terus berjalan dan hosting yang mendukung WebSocket.

Jika bridge dipasang bersama aplikasi FastAPI, endpoint-nya adalah `/bridge/ws`. Jika bridge dijalankan sebagai layanan terpisah, endpoint-nya adalah `/ws`. Masukkan username host TikTok tanpa tanda `@` pada halaman game.

Integrasi TikTokLive adalah integrasi pihak ketiga dan kompatibilitasnya dapat berubah. Event komentar, like, gift, dan follow masih perlu diuji saat akun host benar-benar sedang LIVE. Jangan pernah memasukkan password, OTP, cookie, atau token akun ke aplikasi ini.

## Batasan yang diketahui

- Papan skor saat ini bersifat lokal di browser; belum tersinkron antarperangkat atau antarpenonton.
- Event gift diterima oleh bridge, tetapi belum digunakan sebagai mekanisme penilaian game.
- Koneksi TikTok LIVE dan runtime Enzonic belum diverifikasi pada domain produksi.
- GitHub Pages hanya menerbitkan halaman statis; workflow tersebut tidak menjalankan server Python/WebSocket.

## Menjalankan secara lokal

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

Buka `http://localhost:8000`. Untuk bridge yang dipasang pada aplikasi yang sama, gunakan `ws://localhost:8000/bridge/ws`.
