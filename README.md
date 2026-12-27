# Studio video vertikal

Proyek Remotion 1080x1920, 30 fps, dengan safe zone gabungan untuk video pendek.

## Siapkan
```bash
cd studio
npm ci
./scripts/setup-skills.sh   # termasuk setup-suara.sh
```

## Cek
```bash
npm run typecheck
npm test
npx remotion still src/index.tsx SafeZoneCheck out/safe-zone-check.png
```

## Isi
- `studio/src/safe-zone.json`: margin safe zone (belum diverifikasi ke dokumen resmi platform).
- `studio/scripts/setup-skills.sh`: skill Remotion dan Cinetic v3, commit dipin.
- `studio/scripts/setup-suara.sh`: skill suara `real-sfx` dan `earshot`, commit dipin. Sekitar 3 GB, aman diulang.
- `.claude/skills/openverse/`: library stok. Butuh akun gratis lewat `OPENVERSE_CLIENT_ID` dan `OPENVERSE_CLIENT_SECRET`.
- `.claude/skills/gaya-kebanyakan-scroll/`: skill gaya editing dan alur episode.
- `studio/src/motion.ts`: kamera halus dan titik potong shot.
- `studio/public/private/`: tempat aset privat, diabaikan git.

## Orchestrator (Tahap 1-2)
```bash
cd orchestrator
npm ci
npm test
npm run orch
```
Alur: `new`, isi `topic.json`, `approve --gate topic`, isi `dossier.json`, `research`, isi `script.json`, `script`, `approve --gate storyboard`. Skema ada di `templates/`.

Produksi: `assets`, `render --draft`, `qa --draft`. Render penuh ditolak selama sheet pemeran, suara, atau VO belum lengkap. VO ditaruh di `episodes/<episode>/assets/vo/<adegan>-<nomor>.mp3`, lalu jalankan `assets` lagi.

`episodes/` dan `characters/` diabaikan git. Simpan salinannya di luar repo.

Validator hanya memeriksa teks dan struktur: kutipan sumber dan gambar tetap diperiksa manusia.

## VO
```bash
pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cpu
```
```bash
pip install voxcpm librosa soundfile
```
```bash
python3 -I orchestrator/scripts/vo.py <folder_episode> <voices.json>
```
Meniru sampel tiap karakter dengan VoxCPM2 (Apache 2.0). Di CPU perlu RAM sekitar 8 GB dan kira-kira satu menit per baris.
`voices.json`: `seed`, `takes`, `pronounce`, dan `voices.<nama>.{ref, ref_text}`; `ref_text` harus persis isi rekaman.

Lisensi Remotion: https://www.remotion.dev/docs/license
