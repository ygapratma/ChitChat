import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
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

test("video episode seri di bawah 60 detik hanya diperingatkan", () => {
  const dir = paket("2027-01-05-pendek", { jenis: "video", seri: "X", durasi_detik: 1 });
  for (const n of ["01", "02"]) rmSync(join(dir, `2027-01-05-pendek-${n}.jpg`));
  gambar(join(dir, "2027-01-05-pendek-cover.jpg"), "1080x1920");
  execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "color=c=teal:s=1080x1920:d=1",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", join(dir, "2027-01-05-pendek-final.mp4")]);
  const { status, stdout, stderr } = periksa(dir);
  assert.equal(status, 0, stderr);
  assert.match(stdout + stderr, /60-90 detik/);
});

test("unggah ke Drive: folder dibuat sekali, meta.json terakhir, gagal dibersihkan", async () => {
  const { main } = createRequire(import.meta.url)(skrip);
  const folder = new Map();
  const unggahan = [];
  const dibuang = [];
  let rusak = false;
  let berikut;
  const jawab = (badan, header = {}) => new Response(JSON.stringify(badan), { headers: header });
  const asli = globalThis.fetch;
  globalThis.fetch = async (url, { method = "GET", body } = {}) => {
    const u = new URL(url);
    if (u.hostname === "oauth2.googleapis.com") return jawab({ access_token: "t" });
    if (u.pathname === "/sesi") {
      unggahan.push(berikut);
      return jawab({ md5Checksum: rusak ? "x" : createHash("md5").update(body).digest("hex") });
    }
    if (u.pathname.startsWith("/upload/")) {
      berikut = JSON.parse(body).name;
      return jawab({}, { location: "https://www.googleapis.com/sesi" });
    }
    if (method === "PATCH") { dibuang.push(u.pathname.split("/").at(-1)); return jawab({}); }
    if (method === "POST") {
      const id = `id${folder.size + 1}`;
      folder.set(id, JSON.parse(body));
      return jawab({ id });
    }
    const q = u.searchParams.get("q");
    if (!q) return jawab({ trashed: false });
    const induk = /'(\w+)' in parents/.exec(q)?.[1];
    return jawab({ files: induk ? [...folder].filter(([, f]) => f.parents?.[0] === induk).map(([id, f]) => ({ id, name: f.name })) : [] });
  };
  Object.assign(process.env, { DRIVE_CLIENT_ID: "a", DRIVE_CLIENT_SECRET: "b", DRIVE_REFRESH_TOKEN: "c", ANTAR_CONFIG: join(kerja, "cfg.json") });
  try {
    const dir = paket("2027-01-06-drive");
    await main(["antar", dir]);
    await main(["antar", dir]);
    assert.deepEqual([...folder.values()].map((f) => f.name),
      ["cemmana-kotak-masuk", "laporan-sesi", "2027-01-06-drive", "2027-01-06-drive-v2"]);
    assert.equal(unggahan[3], "2027-01-06-drive-meta.json");
    rusak = true;
    await assert.rejects(main(["antar", dir]), /berbeda dari berkas lokal/);
    assert.deepEqual(dibuang, ["id5"]);
  } finally {
    globalThis.fetch = asli;
  }
});
