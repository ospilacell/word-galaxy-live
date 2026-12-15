# Word Galaxy LIVE

Game tebak kata untuk dimainkan bersama penonton siaran langsung.

## Status fitur saat ini

- Antarmuka game responsif untuk ponsel dan desktop.
- 6 kategori, masing-masing berisi 8 jawaban.
- Ronde 90 detik, skor pemain, combo, papan peringkat lokal, dan layar hasil ronde.
- Demo tebakan manual langsung dari halaman game.
- Klien WebSocket untuk menerima komentar, like, gift, dan follow dari bridge TikTok LIVE.
- Setiap 100 like membuka satu huruf; follow membuka satu huruf.
- Power-up: reveal a letter, tambah waktu, double points, letter in every word, spotlight, dan galaxy round.

## Alamat aplikasi

Alamat Enzonic yang digunakan untuk proyek ini:

https://word-galaxy-live-2f0466a7.enzonic.dev/

## File utama

- `index.html`: antarmuka dan logika game di browser.
- `main.py`: aplikasi FastAPI yang menyajikan halaman game dan memasang bridge di jalur `/bridge`.
- `bridge.py`: endpoint WebSocket dan penerima event TikTok LIVE menggunakan library pihak ketiga TikTokLive.
- `requirements.txt`: dependensi Python.
- `.github/workflows/pages.yml`: workflow publikasi GitHub Pages.

## Koneksi TikTok LIVE

Koneksi LIVE belum dapat dianggap aktif hanya karena halaman game berhasil diterbitkan. Bridge memerlukan proses Python yang terus berjalan dan dukungan koneksi WebSocket. Hosting serverless yang hanya menjalankan fungsi HTTP tidak otomatis memenuhi kebutuhan ini.

Jika bridge dijalankan sebagai layanan terpisah, gunakan alamat WebSocket layanan tersebut dengan jalur `/ws`, lalu masukkan username host TikTok tanpa tanda `@` pada halaman game. Jika bridge dipasang di aplikasi FastAPI yang sama, jalurnya adalah `/bridge/ws`.

Library TikTokLive merupakan integrasi pihak ketiga dan kompatibilitasnya dapat berubah. Pengujian event komentar, like, gift, dan follow harus dilakukan saat akun host benar-benar sedang LIVE. Jangan pernah memasukkan password, OTP, cookie, atau token akun ke aplikasi ini.

## Batasan yang diketahui

- Papan skor saat ini hanya tersimpan dalam memori halaman/browser; belum tersinkron antarpengguna atau antarperangkat.
- Data jawaban dan kategori saat ini ditentukan di dalam `index.html`.
- Koneksi LIVE belum diverifikasi pada domain produksi.
- Tampilan ini merupakan implementasi independen berdasarkan referensi visual, bukan salinan resmi atau produk resmi TikTok.

## Menjalankan secara lokal

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

Buka `http://localhost:8000`. Untuk menjalankan bridge di aplikasi yang sama, gunakan jalur WebSocket `ws://localhost:8000/bridge/ws`.
