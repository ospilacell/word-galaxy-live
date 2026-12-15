# Word Galaxy LIVE

Game tebak kata berbahasa Indonesia untuk dimainkan saat siaran langsung atau bersama teman.

## Fitur
- 6 kategori: Alam, Hewan, Makanan, Teknologi, Tempat, dan Benda.
- Timer ronde yang dapat diatur (30–120 detik).
- Petunjuk huruf, lewati soal, efek suara, dan papan skor lokal.
- Tampilan responsif untuk ponsel dan desktop.
- Antarmuka WebSocket opsional untuk menerima komentar dari bridge eksternal.

## Menjalankan
Buka `index.html` di browser, atau publikasikan sebagai situs statis menggunakan GitHub Pages.

### GitHub Pages
1. Buka **Settings → Pages**.
2. Pada **Build and deployment**, pilih **Deploy from a branch**.
3. Pilih branch **main** dan folder **/(root)**, lalu tekan **Save**.
4. Setelah proses publikasi selesai, alamat situs akan muncul di halaman Pages.

## Integrasi TikTok LIVE
Bagian koneksi di halaman ini adalah klien WebSocket. Agar komentar LIVE dapat diterima, siapkan server bridge terpisah yang kompatibel dengan protokol pesan aplikasi. Isi alamatnya dengan URL **wss://** yang dapat dijangkau browser. GitHub Pages hanya meng-host file statis dan tidak menjalankan Python.

Koneksi komentar LIVE bergantung pada layanan/klien pihak ketiga dan dapat berubah sewaktu-waktu. Uji pada akun dan siaran yang memang Anda kelola. Jangan masukkan kata sandi atau cookie akun TikTok ke halaman ini.

## Catatan
- Papan skor disimpan di `localStorage` browser yang sedang digunakan; belum tersinkron antarperangkat.
- Aplikasi ini proyek independen dan bukan produk resmi TikTok.
