---
name: gaya-kebanyakan-scroll
description: Panduan lengkap seri animasi vertikal "Kebanyakan Scroll" - pola cerita yang lucu dan kena, naskah, karakter, gaya editing, suara karakter yang jernih, dan alur produksi. Pakai setiap kali mencari ide cerita, menulis naskah atau storyboard, membuat suara, adegan Remotion, render, atau QA episode seri ini.
---

# Gaya Kebanyakan Scroll

Gaya edit diturunkan dari satu video referensi (angka di `references/analisis-referensi.md`).
Yang diambil cara mengeditnya saja: jangan meniru tema, karakter, set, naskah, atau produk di dalamnya.

Urutan menang bila bertabrakan: instruksi pemilik > lock dan sheet karakter (`orchestrator/characters/`, privat) > safe zone (`studio/src/safe-zone.json`) > dokumen ini.

## Karakter: konsep blueprint, tidak bisa ditawar
Gaya referensi tidak pernah mengubah rupa karakter. Sebelum membuat adegan, baca `orchestrator/characters/` (cast, sheet, lock).
Bila berkas itu tidak ada (sesi baru), minta ZIP seri dari pemilik; jangan menebak rupa karakter.
- Sheet adalah hukum: dipakai sebagai referensi gambar, bukan hanya deskripsi teks.
- Gaya low-poly 3D diorama, flat shading, warna pastel. Bukan gaya render video referensi.
- Ciri tanda tangan tidak pernah hilang; proporsi, tinggi relatif, dan warna terkunci.
- Kostum hanya varian resmi. Suara terkunci per karakter.
- Karakter baru hanya dengan persetujuan pemilik dan sheet resmi. Figuran memakai siluet generik yang sama.
- Pemeran pendukung tanpa sheet yang disetujui tetap siluet, dan render penuh ditahan.
- Maksimal 3 karakter per adegan.
- Pose, ekspresi, atau model 3D baru diturunkan dari sheet, lalu disetujui pemilik sebelum dipakai.
- Frame yang melanggar ciri di atas dibuat ulang, bukan diloloskan.

## Cerita dulu
Baca `references/pola-cerita.md` sebelum menulis ide atau naskah. Intinya:
- Cerita dekat dengan hidup penonton, lucu, dan tetap ada rasanya. Berita dan meme hanya bumbu.
- Satu ide, satu masalah, kejadian spesifik, dan penutup yang memanggil lagi pembuka.
- Ajukan naskah lengkap ke pemilik. Jangan membuat suara atau gambar sebelum disetujui.

## Alur episode
1. `orch new` -> `topic.json` -> pemilik menyetujui topik.
2. `dossier.json` -> `orch research`.
3. `script.json` -> `orch script` -> pemilik menyetujui `storyboard.md`. Sertakan daftar shot (di bawah).
4. `orch assets` -> `orch render --draft` -> `orch qa --draft` -> periksa frame.
5. Render penuh hanya bila sheet pemeran, suara, dan VO lengkap.
Jangan pernah menjalankan `orch approve` atas nama pemilik tanpa persetujuan yang tertulis di chat.

## Daftar shot
- Kunci shot ke dialog dengan `on: [baris, frasa]` di `shots.json` (frasa -1 = reaksi setelah baris). Atur jeda komedi dengan `pause` di naskah.
- Panjang shot 0,9-3 detik, sasaran 1,5. Potong di batas frasa, bukan di tengah kata. Fungsi: `shotCuts` di `studio/src/motion.ts`.
- Tiap adegan dibuka shot lebar (siapa dan di mana), lalu medium / close-up.
- Dua shot berurutan tidak boleh berukuran sama. Ukuran: lebar, medium dua orang, close-up (wajah 40-60% lebar), insert (tangan, layar HP, benda), dan sesekali atas-meja atau sudut rendah.
- Setiap benda atau angka yang disebut dialog dapat insert sendiri.
- Punchline: close-up, tahan 0,5 detik tanpa gerak besar, lalu potong.

## Latar
- Set diorama penuh dengan tiga lapis: depan, karakter, belakang. Tidak ada latar warna polos.
- Satu lokasi punya satu set dan palet tetap; dipakai lagi antar-shot dan antar-episode.
- Latar lebih lembut dan kontras lebih rendah daripada karakter.
- Latar hidup: minimal satu gerak pelan (jalan lewat, tirai, kipas, lampu).

## Pencahayaan
- Satu arah cahaya utama per lokasi, bayangan lembut, bayangan kontak di bawah kaki dan benda.
- Suasana lewat grading seluruh frame: siang biru-teal cerah; malam navy; momen drama hangat oranye-merah.
- Ganti palet hanya bila cerita pindah tempat, waktu, atau suasana.
- Jangan menaruh teks "Animasi dibuat dengan AI" di gambar (permintaan pemilik).
- Vinyet tipis boleh. Kedipan atau kilat layar penuh tidak dipakai.

## Gerak (harus halus)
- Semua gerak memakai easing (`easeInOut`, `easeOut`). Tidak ada gerak linear atau loncat satu frame.
- Tiap shot punya satu gerak kamera pelan (`camera`): push-in bawaan, sesekali pan, tilt, pull-out. Perubahan skala maksimal 8% per shot.
- Karakter tidak pernah beku: napas (`breathe`), lalu aksi kecil sesuai dialog. Kedip dan gerak mulut hanya bila asetnya ada; jangan melukis ulang wajah.
- Yang bicara bergerak lebih, maksimal 12 px, tanpa pantulan patah seperti `abs(sin)`.
- Guncangan hanya untuk punchline, di bawah 0,4 detik.

## Transisi
- Bawaan: hard cut. Subtitle boleh menyeberang potongan (L-cut).
- Tambahan, maksimal 3 per episode dan hanya bila cerita pindah: whip-pan, zoom-through ke benda, match cut pada bentuk yang sama.
- Tidak memakai cross-fade atau frame kosong.

## Efek visual (lebih variatif, tetap terarah)
Ini permintaan pemilik, bukan ciri referensi (referensi hampir tanpa overlay).
Satu efek dominan pada satu waktu, jenis yang sama tidak dipakai dua kali berurutan, wajah tidak boleh tertutup.

| Momen | Pilihan |
|---|---|
| kata tren | ledakan teks, stempel, gelembung chat meletus |
| kaget | garis fokus, zoom cepat ber-easing, tanda seru |
| canggung / hening | warna memudar sebentar, titik-titik mengetik |
| fakta | kartu sumber meluncur, stabilo pada kata kunci, coretan pada klaim salah |
| angka | hitungan naik, insert kalkulator atau layar |
| punchline | iris ke wajah, stiker satu buah |

## Subtitle
- Putih tebal bergaris gelap, 2-4 kata, maksimal 2 baris, tengah, muncul per frasa.
- Frasa kunci kuning, paling banyak satu per adegan.
- Tetap di dalam safe zone, walau referensi meletakkannya lebih rendah.

## Audio
- VO di depan, musik mengecil saat dialog, SFX jatuh tepat di aksi.
- Musik tegang harus terdengar di speaker HP: ukur juga di atas 300 Hz. Dengung rendah saja hilang di HP; pakai dawai tremolo, gugus nada berdempetan, dan jantung yang punya bunyi di 150-400 Hz. Adegan tenang harus lebih pelan daripada adegan seram.
- Target -14 sampai -16 LUFS, puncak di bawah -1 dBTP (ketiga video contoh sekitar -14).
- Suara harus jelas di speaker HP. `vo.py` membuat tiap baris utuh, mencoba beberapa kali, lalu memilih yang teks, logat, dan nadanya paling cocok.
- Jangan memotong kalimat lalu menyambungnya, mengubah nada, atau mempercepat lebih dari 10%. Bila tidak muat, pendekkan naskah.
- Periksa `vo/source.json`: `cocok` di bawah 0,85, `indonesia` di bawah 0,95, atau `selisih_nada` di atas 3 berarti baris itu diulang. Laporkan baris terburuk, bukan rata-rata.
- Kirim contoh suara tiap karakter ke pemilik sebelum membuat seluruh dialog. Claude tidak bisa mendengar; `earshot` hanya memberi ukuran, bukan pengganti telinga pemilik.
- **Suara tiap karakter wajib dari aset**: sampel `orchestrator/characters/suara/suara-<karakter>-v1.mp3` dan `kunci-suara.json`. Satu karakter satu suara di semua episode.
- Logat harus Indonesia, bukan Melayu. Pakai VoxCPM2 (`openbmb/VoxCPM2`, Apache 2.0, mendukung Indonesia) dengan sampel karakter sebagai acuan. Jangan memakai Chatterbox mode `ms`: logatnya terbukti Melayu.
- Teks acuan harus persis isi rekaman sampel (transkripsikan dulu; `naskah-contoh-suara.txt` tidak selalu sama). Bila berbeda, muncul kata ngawur di awal kalimat. Tulis "gw" sebagai "gue".
- Ukur logat dengan deteksi bahasa Whisper, peluang Indonesia dibanding Melayu: di bawah 0,95 dibuat ulang.
- `orchestrator/scripts/vo.py <episode> characters/voices.json` mengerjakan semua ini. Baris yang tidak berubah tidak diulang. Bila pemilik mengirim rekaman asli per baris, rekaman itu yang dipakai.
- Jangan memakai suara TTS generik, suara bawaan lain, atau meniru suara orang asli (termasuk klip meme).
- Tiruan berstatus sementara sampai pemilik mendengar dan menyetujuinya.
- Bila sampel tidak ada (sesi baru), minta ZIP seri; jangan mengganti dengan suara lain.

## Bunyi dan stok (berlaku di semua episode)
Tiga skill ini dipakai berurutan. Bila belum ada, jalankan `./studio/scripts/setup-suara.sh`.
1. `openverse`: cari rekaman asli, ambience, foto, atau tekstur. Utamakan CC0; CC BY ditulis di keterangan unggahan.
2. `earshot`: periksa tiap bunyi (`earshot describe`) dan campuran akhir (`earshot critique`), sebutkan angkanya. Bunyi yang tidak ada di stok dibuat dengan `earshot make`.
3. `real-sfx`: tempatkan bunyi tepat di frame kejadian. Selalu `--voice-safe` karena ada dialog.
- Hanya untuk bunyi, ambience, dan benda. Suara tokoh dan musik klimaks tetap mengikuti aturan di dokumen ini.
- Benda dari stok tetap tunduk pada aturan latar dan karakter; foto orang asli tidak dipakai sebagai tokoh.

## Aset meme tren
- Klip meme dari pemilik disimpan di `orchestrator/characters/tren/` (privat) dan dipasang lewat `clip` di `shots.json` (`file`, `at`, `crop`, `label`).
- Diputar utuh dengan suara aslinya, sekali per episode, di punchline, tanpa menimpa dialog.
- Orang asli di klip tidak diubah dan suaranya tidak ditiru. Label menyebut itu meme beredar.

## Periksa sebelum mengirim
- Lembar kontak tiap shot dibandingkan dengan sheet: ciri wajib terlihat, tidak ada wajah di luar safe zone.
- Frame berurutan di tiap gerak kamera dan sambungan: tidak patah.
- Jujur soal yang belum ada (sheet, VO, pose); jangan diganti diam-diam.

## Boneka 2D dan benda realistis (arah pemilik)
- Karakter: boneka 2D bersendi (`studio/src/Puppet.tsx`, `rig.ts`), rupa dari `orchestrator/characters/rig/` (privat). Rupa mengikuti sheet; rupa baru butuh persetujuan pemilik.
- Benda dan ruangan: realistis, dirender Blender lewat `orchestrator/scripts/benda3d.py`. Merek selalu karangan.
- Warna suasana hanya mengenai latar, supaya warna karakter tetap terkunci.
- Adegan disusun di komposisi `Stage`; periksa rupa dengan komposisi `RigSheet`.
- Cerita harus masuk akal: jelaskan dari mana tokoh tahu sesuatu, dan pakai kalimat yang benar-benar diucapkan orang di rumah.

## Animasi karakter (wajib, supaya tidak kaku)
Mesinnya `studio/src/life.ts`; daftar pose per tokoh memakai `Key`.
- Tidak ada bagian yang bergerak serempak. Urutan: mata, alis, kepala, badan, tangan, jari; rambut, tas, dan ujung baju menyusul sendiri. Jangan mengganti jeda ini dengan satu easing untuk semua.
- Stabil lebih penting daripada ramai. Tokoh diam benar-benar diam: hanya napas, kedip, dan mata. Tidak ada goyangan badan, tangan, atau kamera yang terus-menerus. Gerak sampai dengan mulus, tidak memantul.
- Tangan kembali turun setelah gestur. Paling banyak satu gestur per frasa, dari gestur bernama (turun, buka, tunjuk, dada, garuk, pinggang, telepon).
- Lengan satu bentuk yang menyatu dengan bahu (`limb`), siku dekat badan. Jangan ada garis engsel atau siku melebar seperti wayang.
- Satu kalimat 2-4 pose: persiapan, tekanan di kata kunci, lepas. Pose jatuh di kata, bukan di awal baris. Beri jeda diam sebelum reaksi emosional.
- Pendengar selalu bereaksi. Lawan bicara saling menatap: `turn` dan `look` ke arah orangnya.
- Tangan harus bermakna (`HANDS`: rileks, buka, tunjuk, kepal, pegang, tiga) dan tidak menutupi mata, mulut, atau subtitle.
- Bahu bercerita: naik saat tegang atau bertanya, turun saat menyerah.
- Mulut dari huruf dan waktu kata (`orchestrator/scripts/mulut.py`), bukan dari keras suara saja.
- Berpindah tempat harus melangkah (`x` + `walk`), kaki menapak bergantian, dengan bunyi langkah.
- Lengan berayun dari bahu lewat `arms: [besar ayunan, tekukan siku]`, berlawanan dengan kaki: jalan sekitar `[22, 18]`, lari `[56, 88]` dengan tangan `kepal`, langkah panjang, dan badan condong. Jangan menggeser tangan ke kiri-kanan saja (`swing`).
- Semua garis dan tanda di wajah (kerut, plester, pipi, garis senyum) ditulis di `marks` atau `smileLines`, bukan dicat di `head`, supaya ikut menoleh. Uji dengan `turn` dari -1 sampai 1.
- Kamera: pakai `path` dengan arah berbeda-beda; jangan push-in terus-menerus.
- Periksa frame berurutan (6-10 per detik) di momen paling cepat, bukan hanya satu gambar per shot.
- Sebelum episode penuh: uji satu adegan sekitar 10 detik dan minta persetujuan pemilik.
- Untuk film baru, buka juga skill `cinetic-studio` (ritme dan waktu); aturan karakter seri tetap menang.

## Hook dan klimaks (permintaan pemilik, wajib tiap episode)
- Detik 0 sudah ada aksi dan bunyi; tidak ada pembukaan kosong atau perkenalan. Kalimat pertama mulai sebelum detik 1, hook selesai paling lambat detik 3.
- Hook memancing satu pertanyaan ("ada apa?") dan punya teks layar pendek yang membuat penonton merasa itu dirinya, satu baris saja.
- Hook harus terbayar di cerita: kata atau kejadiannya muncul lagi dengan arti lebih dalam. Jangan memancing dengan hal yang tidak ada di episode.
- Musik mengikuti cerita (`orchestrator/scripts/musik.py`): tegang di hook, jenaka, hening sebelum pertanyaan yang menohok, membangun, hampir hening saat kalimat kunci, klimaks, reda, jenaka lagi.
- Klimaks datang setelah kalimat kunci selesai, tanpa dialog, 5-6 detik, 3-5 dB di atas dialog. Potongan gambar jatuh di ketukannya dan mengulang benda yang tadi tampak biasa.
- Hanya satu klimaks per episode, lalu lepas dengan lelucon kecil.

## Tokoh harus mudah dibedakan
- Dua tokoh dengan peran mirip wajib beda di siluet, bentuk wajah, rambut, warna baju, dan aksesori. Uji: kecilkan gambar sampai 100 px, tetap harus terbaca siapa.
- Suara juga beda: selisih nada tengah minimal 3 semitone, dan warna suaranya berbeda. Ukur, jangan mengira-ngira.
- Jangan mengubah nada atau tempo contoh suara secara digital (`rubberband`, pitch shift): semua hasil tiruannya jadi seperti robot. Kalau dua suara mirip, ganti contohnya. Mama memakai suara asli dari aset pemilik.
- Panggilan tidak boleh membingungkan: tokoh utama bernama Tevin (dulu Gion; nama berkas lama masih memakai "gion"), temannya Dimas (dulu Tevin), ibunya selalu "Mama"; "Bu" hanya untuk Bu Lastri.
- Arahan nada tiap baris ada di `arah.json` episode; intonasi mengikuti maksud kalimat. `vo.py` memilih rekaman yang jelas sekaligus paling hidup nadanya; jangan memilih dari kejelasan saja. Contoh suara harus bernada wajar untuk umur tokoh; cempreng berasal dari warna sengau, bukan dari nada setinggi anak kecil (di atas 330 Hz terdengar dobel).

## Aksi harus terlihat dan terdengar
- Kejadian di naskah (mengetuk, membuka pintu, menutup telepon) diperagakan dan diberi bunyi tepat di saat kena, bukan hanya disebut.
- Pintu memakai gambar berurutan dari Blender (`benda3d.py teras ... <sudut> <potongan>`) lewat `door` di `Stage`.

## Cerita bersambung (arah pemilik)
- Seri ini berepisode dengan benang merah per musim (`orchestrator/episodes/musim-*.md`, privat). Baca dulu sebelum menulis episode baru.
- Tiap episode punya masalah sendiri yang selesai, dan satu pertanyaan besar yang tetap terbuka.
- Penutup menggantung 8-14 detik: informasi baru, reaksi, lalu kartu "BERSAMBUNG" dan judul berikutnya. Gantungan harus dijawab di episode berikutnya.
- Kejadian, benda, dan janji episode lalu tetap berlaku.

## Sampul unggahan
- Komposisi `Cover` (1080x1920), data per episode di `sampul.py` milik episode (privat).
- Dua wajah besar dengan ekspresi berlawanan, judul dua kata berwarna kuning, satu kalimat pancingan, nama seri, dan nomor episode. Susunan ini tetap untuk semua episode supaya profil terlihat rapi.
- Semua yang penting ada di y 300-1650 agar utuh saat dipotong 3:4. Uji pada lebar 200 px. Jangan membocorkan akhir cerita.

## Beri waktu mencerna
- Insert yang berisi tulisan penting untuk cerita (kartu, chat, surat) ditahan 3,5 detik atau lebih tanpa dialog, supaya penonton sempat membaca dan mencernanya.

## Pemeriksaan sebelum render (wajib, arahan pemilik)
Tujuannya render penuh cukup sekali. Pemeriksanya agen `pemeriksa-mutu` (`.claude/agents/`), bukan pembuat adegannya.
1. Setelah VO jadi: `cek_suara.py`, lalu pemeriksa menilai intonasi, tanda baca, dan mutu suara. Ulang hanya kalimat yang gagal.
2. Setelah adegan disusun: buat potongan gambar tiap shot (`node studio/scripts/potongan.mjs`, sekitar 20 detik), lalu pemeriksa menilai konsistensi karakter, ekspresi, dan teks layar.
3. Render penuh hanya bila keduanya LOLOS. Laporkan ke pemilik apa yang tidak bisa dinilai tanpa telinga.

## Keputusan pemilik dari EP.01
- Tidak ada teks "Animasi dibuat dengan AI" di dalam video. Label AI dipasang lewat pengaturan platform saat unggah.
- Koma bukan jeda. Suara Mama lembut dan mengalir: pakai `"lembut": true` di `arah.json`, dan jangan menulis "..." di tengah kalimatnya.
- Benda rahasia (kartu, obat, surat) boleh meredup dari tepi (`dim` pada shot), dengan tulisan pentingnya tetap terbaca.
- Ibu Tevin dipanggil **Mama** ("Mamamu" oleh Bu Lastri), bukan "Mamak".
- Tevin bersuara culun: polos, pemalu, ragu-ragu, tidak tegas.
- Teks layar: tampil minimal 0,45 detik + 1 detik per 15 huruf, paling sedikit 1,3 detik. Frasa pendek digabung, bukan dikedipkan satu per satu.
- Suara dikunci per tokoh. Satu tokoh direkam sekaligus lalu dipotong (`orchestrator/scripts/potong_suara.py`), tanpa efek tempo. Pemilik mendengar dan menyetujui satu tokoh, berkasnya tidak disentuh lagi, baru lanjut ke tokoh berikutnya. Render penuh hanya setelah semua terkunci.
- Pakai ejaan lisan: "pengen", bukan "pengin". Sambung kalimat pendek supaya mengalir, jangan titik di setiap frasa.
