# Studio video vertikal

Proyek Remotion 1080x1920, 30 fps, dengan safe zone gabungan untuk video pendek.

## Siapkan
```bash
cd studio
npm ci
./scripts/setup-skills.sh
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
- `studio/public/private/`: tempat aset privat, diabaikan git.

Lisensi Remotion: https://www.remotion.dev/docs/license
