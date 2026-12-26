# antar-paket

Memeriksa paket tayang lalu mengunggahnya ke Google Drive. Butuh Node 22.21 ke atas, `ffprobe`, dan `ffmpeg` (untuk `uji`).

```bash
tools/antar-paket periksa paket-tayang/2027-01-05-judul-singkat
```
```bash
tools/antar-paket antar paket-tayang/2027-01-05-judul-singkat
```
```bash
tools/antar-paket batch 2027-01-05
```
```bash
tools/antar-paket uji
```
```bash
tools/antar-paket laporan 2027-01-05-2100-laporan-sesi.md
```
```bash
tools/antar-paket bersih
```

- `antar`: satu folder per paket di `cemmana-kotak-masuk` (akhiran `-v2` dan seterusnya bila nama sudah ada). `meta.json` diunggah terakhir, jadi folder baru lengkap setelah berkas itu muncul.
- `batch`: semua paket bertanggal itu, masing-masing satu folder.
- `uji`: membuat paket dummy lalu mengunggahnya.
- `bersih`: hanya menampilkan paket berumur lebih dari 14 hari. Memindah ke Sampah perlu `--hapus`, dan hanya atas persetujuan pemilik.
- Id folder dicatat di `tools/antar-paket.config.json` pada jalan pertama. Commit berkas itu.
- Cek: `node --test tools/antar-paket.test.mjs`

## Kredensial

OAuth atas nama pemilik, scope hanya `https://www.googleapis.com/auth/drive.file`, lewat environment variable
`DRIVE_CLIENT_ID`, `DRIVE_CLIENT_SECRET`, `DRIVE_REFRESH_TOKEN`. Nilainya tidak pernah masuk repo atau laporan.

## Isi folder

Nama folder: `YYYY-MM-DD-judul-singkat` (disebut `<nama>`).

| Jenis | Berkas |
|---|---|
| `video` | `<nama>-final.mp4` (1080x1920, h264, di bawah 100 MB, sasaran 15-35 MB), `<nama>-cover.jpg` (1080x1920) |
| `gambar` | `<nama>-01.jpg` |
| `carousel` | `<nama>-01.jpg` sampai paling banyak `<nama>-10.jpg` |

Ditambah `caption.md` dan `meta.json`. Di Drive keduanya bernama `<nama>-caption.md` dan `<nama>-meta.json`.
Ukuran gambar: 1080x1920, 1080x1350, atau 1080x1080.

## meta.json

```json
{
  "judul": "Judul konten",
  "jenis": "video",
  "platform": ["instagram", "facebook", "youtube", "tiktok"],
  "seri": "Kebanyakan Scroll",
  "episode": 1,
  "durasi_detik": 75.2,
  "jadwal_usulan": "2027-01-05T19:00:00+07:00",
  "label_ai": true,
  "penjernih": false,
  "sumber_fakta": [],
  "catatan_qa": "Apa yang sudah dan belum diperiksa"
}
```

`seri`, `episode`, dan `penjernih` opsional. `durasi_detik` hanya untuk video. Konten seri wajib `label_ai` true. Sasaran durasinya 60-90 detik; di luar itu hanya muncul peringatan.

## caption.md

Satu bagian `##` untuk tiap platform yang dipilih, tidak lebih: `Instagram`, `Facebook`, `YouTube Shorts`, `TikTok`.
Tiap caption ditutup pertanyaan. YouTube Shorts memakai `Judul:` dan `Deskripsi:`. Wajib ada satu baris `Komentar pin:`.
Setiap isi `sumber_fakta` harus tercantum di berkas ini.

```markdown
## YouTube Shorts
Judul: Judul maksimal 60 karakter
Deskripsi:
Isi deskripsi, ditutup pertanyaan?

Komentar pin: Kalau kamu, cemmana?
```

Yang tidak bisa diperiksa skrip, cek sendiri: teks hook di cover, posisinya terhadap tombol platform, dan pemisahan klaim, fakta, serta yang belum jelas.
