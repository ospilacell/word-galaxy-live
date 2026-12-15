# Word Galaxy LIVE

Game tebak kata berbahasa Indonesia untuk dimainkan saat siaran langsung atau bersama teman.

## Fitur
- 6 kategori: Alam, Hewan, Makanan, Teknologi, Tempat, dan Benda.
- Timer ronde 30–120 detik, petunjuk huruf, lewati soal, dan efek suara.
- Papan skor lokal (tersimpan pada browser/perangkat yang digunakan).
- Tampilan responsif untuk ponsel dan desktop.
- Klien WebSocket untuk menerima komentar, like, gift, dan follow dari bridge.

## Publikasi game dengan GitHub Pages
1. Buka **Settings → Pages** pada repository.
2. Pada **Build and deployment → Source**, pilih **GitHub Actions**.
3. Workflow `.github/workflows/pages.yml` akan membangun dan menerbitkan situs saat ada push ke branch `main`.
4. Pantau tab **Actions** sampai workflow berstatus sukses.
5. URL situs: https://ospilacell.github.io/word-galaxy-live/

## Menjalankan bridge komentar LIVE
GitHub Pages hanya meng-host file statis. Bridge Python berjalan sebagai layanan terpisah.

### Deploy dengan Render
1. Masuk ke Render dan pilih **New → Blueprint**.
2. Hubungkan repository `ospilacell/word-galaxy-live`.
3. Render akan membaca `render.yaml`; tinjau lalu buat layanan `word-galaxy-live-bridge`.
4. Setelah layanan aktif, salin domain HTTPS layanan. Ubah awalan `https://` menjadi `wss://` dan tambahkan `/ws`.
5. Di game, masukkan username TikTok host (tanpa @), tempel URL WebSocket tersebut, lalu tekan **Hubungkan**.

Contoh format URL bridge: `wss://nama-layanan.onrender.com/ws`.

Bridge memakai library pihak ketiga TikTokLive untuk membaca event LIVE publik. Ketersediaan koneksi bergantung pada perubahan layanan TikTok dan library; belum ada jaminan selalu berhasil. Uji ketika akun host sedang LIVE. Jangan masukkan kata sandi, cookie, atau kode login TikTok ke aplikasi/bridge.

## Cara bermain
1. Tekan **Mulai ronde**.
2. Tebak kata berdasarkan kategori dan petunjuk.
3. Ketik jawaban di kolom game, atau biarkan komentar LIVE menjadi tebakan.
4. Petunjuk membuka satu huruf dan mengurangi 5 poin dari skor Host.
5. Skor disimpan di browser lokal; belum tersinkron antarpengguna/perangkat.

## Catatan teknis
- File utama: `index.html`.
- Bridge: `bridge.py` (FastAPI + TikTokLive).
- Dependensi bridge: `requirements.txt`.
- Blueprint bridge: `render.yaml`.
- Game ini proyek independen, bukan produk resmi TikTok.
