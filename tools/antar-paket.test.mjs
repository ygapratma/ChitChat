import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, test } from "node:test";

const skrip = new URL("./antar-paket", import.meta.url).pathname;
const kerja = mkdtempSync(join(tmpdir(), "antar-"));
after(() => rmSync(kerja, { recursive: true, force: true }));

const gambar = (file, ukuran) =>
  execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", `color=c=teal:s=${ukuran}`, "-frames:v", "1", file]);
const periksa = (dir) => spawnSync(process.execPath, [skrip, "periksa", dir], { encoding: "utf8" });

const caption = `## Instagram
Sudah telepon rumah hari ini? #cemmana 💬

## TikTok
Kamu kapan terakhir pulang?

Komentar pin: Cerita kamu cemmana?
`;

function paket(nama, meta = {}, teks = caption) {
  const dir = join(kerja, nama);
  mkdirSync(dir);
  writeFileSync(join(dir, "meta.json"), JSON.stringify({
    judul: "Uji", jenis: "carousel", platform: ["instagram", "tiktok"], jadwal_usulan: "2027-01-05T19:00:00+07:00",
    label_ai: true, sumber_fakta: [], catatan_qa: "uji", ...meta,
  }));
  writeFileSync(join(dir, "caption.md"), teks);
  for (const n of ["01", "02"]) gambar(join(dir, `${nama}-${n}.jpg`), "1080x1350");
  return dir;
}

test("carousel yang benar lolos", () => {
  const hasil = periksa(paket("2027-01-05-benar"));
  assert.equal(hasil.status, 0, hasil.stderr);
  assert.match(hasil.stdout, /2027-01-05-benar-caption\.md/);
});

test("pelanggaran ditolak dengan alasannya", () => {
  const dir = paket("2027-01-05-salah", { platform: ["instagram", "youtube"], seri: "X", label_ai: false },
    "## Instagram\nTanpa pertanyaan.\n");
  writeFileSync(join(dir, "catatan.txt"), "x");
  const { status, stderr } = periksa(dir);
  assert.equal(status, 1);
  for (const pola of [/hanya untuk video/, /label_ai true/, /YouTube Shorts" tidak ada/, /tidak ditutup pertanyaan/, /Komentar pin/, /catatan\.txt tidak seharusnya/])
    assert.match(stderr, pola);
});

test("video episode seri di bawah 60 detik ditolak", () => {
  const dir = paket("2027-01-05-pendek", { jenis: "video", seri: "X", durasi_detik: 1 });
  for (const n of ["01", "02"]) rmSync(join(dir, `2027-01-05-pendek-${n}.jpg`));
  gambar(join(dir, "2027-01-05-pendek-cover.jpg"), "1080x1920");
  execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "color=c=teal:s=1080x1920:d=1",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", join(dir, "2027-01-05-pendek-final.mp4")]);
  const { status, stderr } = periksa(dir);
  assert.equal(status, 1);
  assert.match(stderr, /60-90 detik/);
});
