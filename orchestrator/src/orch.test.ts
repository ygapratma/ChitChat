import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { Orchestrator } from "./pipeline.ts";

// Data rekaan; isi seri asli tidak masuk repo.
const words = (n: number) => Array.from({ length: n }, () => "kata").join(" ");
const source = (host: string) => ({ publisher: host, url: `https://${host}/a`, date: "2030-01-01", quote: words(3) });
const person = (name: string) => ({ name, expression: "datar", outfit: "default" });

function fixture(topicPatch: object = {}) {
  const home = mkdtempSync(join(tmpdir(), "orch-"));
  copyFileSync(new URL("../config.json", import.meta.url), join(home, "config.json"));
  mkdirSync(join(home, "characters"));
  writeFileSync(join(home, "characters/sheet.png"), "sheet-v1");
  const member = (extra: object = {}) => ({ voice_id: "v", sheet_approved: false, expressions: ["datar"], outfits: ["default"], ...extra });
  writeFileSync(join(home, "characters/cast.json"), JSON.stringify({
    narrator: "A", max_per_scene: 3, voices_approved: false,
    characters: {
      A: member({ sheet_approved: true, forbidden_terms: ["topi"], locked_files: { "sheet.png": createHash("sha256").update("sheet-v1").digest("hex") } }),
      B: member(), C: member(), D: member(), E: member({ voice_only: true }),
    },
  }));
  const orch = new Orchestrator(home, () => new Date("2030-01-02T00:00:00Z"));
  const ep = orch.create("Uji Tren");
  const put = (file: string, data: object) => writeFileSync(join(orch.dir(ep), file), JSON.stringify(data));
  const topic = {
    episode: ep, title: "Uji Tren", why_trending: "ramai", ambiguity: "asalnya", pillar: "tren", trend_element: "zonk",
    trend_source: "medsos", trend_seen_at: "2030-01-01", scores: { virality: 5, ambiguity: 5, sensitivity: 1 },
    links: ["https://kompas.com/a"], ...topicPatch,
  };
  const dossier = {
    episode: ep, checked_at: "2030-01-02", claims: [{ id: "C1", text: "klaim" }],
    facts: [{ id: "F1", text: "fakta", key: true, certainty: "terverifikasi", sources: [source("kompas.com"), source("detik.com")] }],
    unclear: [], quoted_parties: [], legal_ethics_risks: [],
  };
  const scene = (id: string, start: number, end: number, beat: string, lines: object[], extra: object = {}) =>
    ({ id, start, end, beat, location: "kamar", visible: [person("A")], action: "duduk", lines, ...extra });
  const script = () => ({
    episode: ep, title: "Uji", track: "ringan", duration_s: 60, ai_label: true, music: "bebas lisensi",
    scenes: [
      scene("S1", 0, 3, "hook", [{ speaker: "A", kind: "cerita", text: "zonk" }]),
      scene("S2", 3, 35, "konflik", [{ speaker: "A", kind: "klaim", text: "katanya", refs: ["C1"] }]),
      scene("S3", 35, 60, "fakta", [{ speaker: "A", kind: "fakta", text: "begini", refs: ["F1"] }], { source_on_screen: "kompas.com" }),
    ],
    captions: { instagram: "kompas.com AI?", tiktok: "kompas.com AI?", youtube: "kompas.com AI?" },
    pinned_comment: "sumber",
  });
  put("topic.json", topic);
  put("dossier.json", dossier);
  put("script.json", script());
  const toResearched = () => { orch.approve(ep, "topic", "pemilik", "ok"); orch.research(ep); };
  return { home, orch, ep, put, topic, dossier, script, toResearched };
}

const errorsAfter = (mutate: (s: any) => void) => {
  const f = fixture();
  const script: any = f.script();
  mutate(script);
  f.put("script.json", script);
  return f.orch.check(f.ep, "script").errors.join("\n");
};

test("alur lengkap sampai storyboard disetujui, tercatat di log", () => {
  const f = fixture();
  f.toResearched();
  const result = f.orch.script(f.ep);
  assert.deepEqual(result.errors, []);
  assert.equal(result.state.status, "scripted");
  assert.deepEqual(result.blockers, ["suara v1 belum disetujui"]);
  f.orch.approve(f.ep, "storyboard", "pemilik", "ok");
  assert.equal(f.orch.storyboardApproved(f.ep), true);
  f.put("script.json", { ...f.script(), title: "diubah" });
  assert.equal(f.orch.storyboardApproved(f.ep), false);
  const events = readFileSync(join(f.orch.dir(f.ep), "log.jsonl"), "utf8").trim().split("\n").map((l) => JSON.parse(l).event);
  assert.deepEqual(events, ["new", "approve:topic", "research", "script", "approve:storyboard"]);
});

test("tahap tidak bisa dilompati", () => {
  const f = fixture();
  assert.throws(() => f.orch.research(f.ep), /status topic_candidate/);
  assert.throws(() => f.orch.approve(f.ep, "storyboard", "pemilik", "ok"), /butuh scripted/);
});

test("topik sensitif tertahan walau skornya rendah", () => {
  const f = fixture({ why_trending: "seseorang meninggal" });
  assert.equal(f.orch.approve(f.ep, "topic", "pemilik", "ok").status, "blocked_sensitive");
  assert.equal(f.orch.approve(f.ep, "topic", "pemilik", "ok", true).status, "topic_approved");
  f.orch.research(f.ep);
  assert.match(f.orch.script(f.ep).errors.join(), /wajib track sensitif/);
});

test("topik diubah setelah disetujui ditolak", () => {
  const f = fixture();
  f.orch.approve(f.ep, "topic", "pemilik", "ok");
  f.put("topic.json", { ...f.topic, title: "lain" });
  assert.throws(() => f.orch.research(f.ep), /berubah setelah disetujui/);
});

test("tahap gagal bisa diulang", () => {
  const f = fixture();
  f.orch.approve(f.ep, "topic", "pemilik", "ok");
  f.put("dossier.json", { ...f.dossier, facts: [{ ...f.dossier.facts[0], sources: [source("kompas.com")] }] });
  assert.equal(f.orch.research(f.ep).state.status, "failed:research");
  f.put("dossier.json", f.dossier);
  assert.equal(f.orch.research(f.ep).state.status, "researched");
});

test("validator fakta", () => {
  assert.match(errorsAfter((s) => (s.scenes[2].lines[0].refs = [])), /tanpa refs/);
  assert.match(errorsAfter((s) => (s.scenes[2].lines[0].refs = ["F9"])), /bukan fakta di dossier/);
  assert.match(errorsAfter((s) => (s.scenes[2].source_on_screen = "")), /belum tampil di layar/);
  assert.match(errorsAfter((s) => (s.captions.tiktok = "AI?")), /atribusi/);
  assert.match(errorsAfter((s) => (s.scenes[0].lines[0].text = "halo")), /trend_element/);
  assert.match(errorsAfter((s) => (s.scenes[2].lines = [])), /tidak ada sisipan fakta/);
});

test("validator konsistensi", () => {
  assert.match(errorsAfter((s) => (s.scenes[0].action = "memakai topi")), /melanggar lock/);
  assert.match(errorsAfter((s) => (s.scenes[0].visible[0].outfit = "jas")), /bukan varian resmi/);
  assert.match(errorsAfter((s) => s.scenes[0].visible.push(person("B"), person("C"), person("D"))), /maksimal 3/);
  assert.match(errorsAfter((s) => s.scenes[0].visible.push(person("Z"))), /tidak terdaftar/);
  assert.match(errorsAfter((s) => s.scenes[0].visible.push(person("E"))), /hanya boleh suara/);
  assert.match(errorsAfter((s) => (s.scenes[1].start = 4)), /seharusnya 3/);
  assert.match(errorsAfter((s) => (s.scenes[0].lines[0].text = `zonk ${words(20)}`)), /untuk durasinya/);
});

test("sheet berubah diam-diam ditolak", () => {
  const f = fixture();
  writeFileSync(join(f.home, "characters/sheet.png"), "sheet-v2");
  assert.match(f.orch.check(f.ep, "script").errors.join(), /berubah/);
});

test("produksi butuh storyboard disetujui, status tidak bisa lompat", async () => {
  const { assets } = await import("./produce.ts");
  const f = fixture();
  f.toResearched();
  f.orch.script(f.ep);
  assert.throws(() => assets(f.orch, f.ep), /storyboard belum disetujui/);
  assert.throws(() => f.orch.record(f.ep, "qa", {}, "qa_passed"), /tidak bisa lompat/);
});

test("episode cerita hidup boleh tanpa fakta, episode tren tidak", () => {
  for (const [pillar, ok] of [["hidup", true], ["tren", false]] as const) {
    const f = fixture({ pillar });
    f.put("dossier.json", { ...f.dossier, claims: [], facts: [] });
    const script: any = f.script();
    script.scenes[1].lines = [{ speaker: "A", kind: "cerita", text: "halo" }];
    script.scenes[2].lines = [{ speaker: "A", kind: "cerita", text: "dadah" }];
    f.put("script.json", script);
    assert.equal(f.orch.check(f.ep, "script").errors.length === 0, ok);
  }
});
