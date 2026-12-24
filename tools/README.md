# antar-paket

Memeriksa paket tayang lalu mengantarnya sebagai GitHub Release. Butuh Node, `ffprobe`, dan `gh` yang sudah login.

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
tools/antar-paket bersih
```

- `antar`: satu release, tag `<nama-folder>-v1` (versi naik bila sudah ada).
- `batch`: semua folder bertanggal itu dalam satu release `paket-YYYY-MM-DD`.
- `bersih`: hanya menampilkan release paket berumur lebih dari 14 hari. Menghapus perlu `--hapus`, dan hanya atas persetujuan pemilik.
- Repo tujuan: `--repo pemilik/nama`, atau variabel `PAKET_REPO`, atau `origin`.
- Di repo publik release dibuat **draft**, kecuali diberi `--publik`.
- Cek: `node --test tools/antar-paket.test.mjs`

## Isi folder

Nama folder: `YYYY-MM-DD-judul-singkat` (disebut `<nama>`).

| Jenis | Berkas |
|---|---|
| `video` | `<nama>-final.mp4` (1080x1920, h264, di bawah 100 MB, sasaran 15-35 MB), `<nama>-cover.jpg` (1080x1920) |
| `gambar` | `<nama>-01.jpg` |
| `carousel` | `<nama>-01.jpg` sampai paling banyak `<nama>-10.jpg` |

Ditambah `caption.md` dan `meta.json`. Di release keduanya bernama `<nama>-caption.md` dan `<nama>-meta.json`.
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

`seri`, `episode`, dan `penjernih` opsional. `durasi_detik` hanya untuk video. Konten seri wajib 60-90 detik dan `label_ai` true.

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
