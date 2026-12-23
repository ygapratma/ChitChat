import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { cutout, effect, loudness, music, probe } from "./media.ts";
import { Cast, Script, ShotList, Sprites } from "./schema.ts";
import type { Orchestrator } from "./pipeline.ts";

const sha = (path: string) => createHash("sha256").update(readFileSync(path)).digest("hex");
const json = <T>(path: string): T => JSON.parse(readFileSync(path, "utf8")) as T;
const save = (path: string, data: unknown) => writeFileSync(path, JSON.stringify(data, null, 2) + "\n");

type Asset = { file: string; sha256: string; source: string; license: string };
type Manifest = { script_sha256: string; shots_sha256: string; assets: Asset[]; missing: string[]; props: Record<string, unknown> };

function load(orch: Orchestrator, episode: string) {
  if (!orch.storyboardApproved(episode)) throw new Error("storyboard belum disetujui, atau naskah/dossier berubah sesudahnya");
  const report = orch.check(episode, "script");
  if (report.errors.length) throw new Error(`validator gagal:\n${report.errors.join("\n")}`);
  const dir = orch.dir(episode);
  return {
    dir, report,
    script: Script.parse(json(join(dir, "script.json"))),
    cast: Cast.parse(json(join(orch.home, "characters/cast.json"))),
  };
}

export function assets(orch: Orchestrator, episode: string): Manifest {
  const { dir, script, cast, report } = load(orch, episode);
  const out = join(dir, "assets");
  mkdirSync(join(out, "vo"), { recursive: true });
  const list: Asset[] = [];
  const add = (file: string, source: string, license: string) => list.push({ file, sha256: sha(join(out, file)), source, license });
  const characters = join(orch.home, "characters");
  const sprites = Sprites.parse(json(join(characters, "sprites.json")));
  const own = "milik pemilik seri";

  const shotList = ShotList.parse(json(join(dir, "shots.json")));
  for (const scene of script.scenes) {
    const entry = shotList.scenes[scene.id];
    if (!entry) throw new Error(`shots.json: adegan ${scene.id} belum punya daftar shot`);
    for (const shot of entry.shots) {
      if (shot.pose && !sprites.poses[shot.pose]) throw new Error(`shots.json: pose ${shot.pose} tidak ada di sheet`);
      if (shot.size === "insert" && !shot.insert) throw new Error(`shots.json: shot insert ${scene.id} tanpa isi`);
    }
  }
  const spriteProps: Record<string, object> = {};
  for (const [expression, box] of Object.entries(sprites.poses)) {
    const file = `gion-${expression}.png`;
    cutout(join(characters, sprites.sheet), join(out, file), box);
    spriteProps[expression] = { file, width: box.width, height: box.height };
    add(file, `${sprites.sheet} ${JSON.stringify(box)}`, own);
  }
  const sfx: Record<string, string> = {};
  for (const name of new Set(script.scenes.flatMap((s) => [...s.sfx, ...shotList.scenes[s.id].shots.flatMap((shot) => shot.sfx ?? [])]))) {
    const file = `sfx-${name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.wav`;
    effect(join(out, file), name);
    sfx[name] = file;
    add(file, "disintesis oleh orchestrator", "karya sendiri");
  }
  music(join(out, "music.wav"), script.duration_s);
  add("music.wav", "disintesis oleh orchestrator", "karya sendiri");

  const missing = [...report.blockers];
  const sourceFile = join(out, "vo/source.json");
  const vo = existsSync(sourceFile)
    ? json<{ source: string; license: string; temporary?: boolean; shouts?: Record<string, number[]> }>(sourceFile)
    : undefined;
  if (vo?.temporary) missing.push(`VO sementara: ${vo.source}, ${vo.license}`);
  const hook = existsSync(join(out, "vo/hook.mp3")) ? "vo/hook.mp3" : undefined;
  if (hook) add(hook, vo?.source ?? "pemilik", vo?.license ?? "milik pemilik seri");
  const clips: Record<string, object> = {};
  for (const scene of script.scenes) {
    const clip = shotList.scenes[scene.id].clip;
    if (!clip) continue;
    const file = `clip-${scene.id}.mp4`;
    const { x, y, width, height } = clip.crop;
    execFileSync("ffmpeg", ["-v", "error", "-y", "-i", join(characters, clip.file), "-vf", `crop=${width}:${height}:${x}:${y}`,
      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-c:a", "aac", "-b:a", "192k", join(out, file)]);
    const seconds = Number(probe(join(out, file)).format.duration);
    if (clip.at + seconds > scene.end - scene.start) throw new Error(`shots.json: klip ${scene.id} melewati akhir adegan`);
    add(file, clip.file, "materi pihak ketiga (meme), dipakai pemilik sebagai kutipan");
    clips[scene.id] = { file, at: clip.at, seconds, width, height, label: clip.label };
  }
  const scenes = script.scenes.map((scene) => ({
    ...scene,
    ...shotList.scenes[scene.id],
    clip: clips[scene.id],
    lines: scene.lines.map((line, i) => {
      const file = `vo/${scene.id}-${i + 1}.mp3`;
      if (!existsSync(join(out, file))) {
        missing.push(`VO ${file} (${line.speaker}, ${cast.characters[line.speaker].voice_id})`);
        return { speaker: line.speaker, text: line.text, pause: line.pause };
      }
      add(file, vo?.source ?? cast.characters[line.speaker].voice_id, vo?.license ?? "milik pemilik seri");
      return { speaker: line.speaker, text: line.text, pause: line.pause, shouts: vo?.shouts?.[`${scene.id}-${i + 1}`], vo: file, voSeconds: Number(probe(join(out, file)).format.duration) };
    }),
  }));

  const manifest: Manifest = {
    script_sha256: sha(join(dir, "script.json")), shots_sha256: sha(join(dir, "shots.json")), assets: list, missing,
    props: { narrator: cast.narrator, scenes, sprites: spriteProps, highlight: shotList.highlight, sfx, music: "music.wav", hook },
  };
  save(join(dir, "assets.json"), manifest);
  orch.record(episode, "assets", { missing: missing.length }, missing.length ? undefined : "assets_ready");
  return manifest;
}

function manifestFor(dir: string): Manifest {
  if (!existsSync(join(dir, "assets.json"))) throw new Error("jalankan `orch assets` dulu");
  const manifest = json<Manifest>(join(dir, "assets.json"));
  if (manifest.script_sha256 !== sha(join(dir, "script.json"))) throw new Error("naskah berubah; jalankan `orch assets` lagi");
  if (manifest.shots_sha256 !== sha(join(dir, "shots.json"))) throw new Error("daftar shot berubah; jalankan `orch assets` lagi");
  for (const a of manifest.assets) {
    if (sha(join(dir, "assets", a.file)) !== a.sha256) throw new Error(`aset berubah: ${a.file}`);
  }
  return manifest;
}

export function render(orch: Orchestrator, episode: string, draft: boolean): string {
  const { dir } = load(orch, episode);
  const manifest = manifestFor(dir);
  if (!draft && manifest.missing.length) throw new Error(`render penuh ditahan:\n${manifest.missing.join("\n")}`);
  const studio = resolve(import.meta.dirname, "../../studio");
  const name = draft ? "draft" : "render";
  const raw = join(dir, `${name}.raw.mp4`);
  const out = join(dir, `${name}.mp4`);
  const props = join(dir, `${name}.props.json`);
  save(props, { ...manifest.props, draft });
  execFileSync("npx", ["remotion", "render", "src/index.tsx", "Episode", raw, `--props=${props}`, `--public-dir=${join(dir, "assets")}`, "--log=error"],
    { cwd: studio, stdio: "inherit" });
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", raw, "-c:v", "copy", "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", out]);
  rmSync(raw);
  rmSync(props);
  const video = probe(out).streams.find((s: { codec_type: string }) => s.codec_type === "video");
  save(join(dir, `${name}.json`), {
    duration: Number(probe(out).format.duration), width: video.width, height: video.height, fps: video.r_frame_rate,
    loudness: loudness(out), sha256: sha(out),
  });
  orch.record(episode, `render:${name}`, {}, draft ? undefined : "rendered");
  return out;
}

export function qa(orch: Orchestrator, episode: string, draft: boolean) {
  const { dir, script, report } = load(orch, episode);
  const manifest = manifestFor(dir);
  const name = draft ? "draft" : "render";
  const video = join(dir, `${name}.mp4`);
  const info = json<{ duration: number; width: number; height: number; fps: string; loudness: { integrated: number; truePeak: number }; sha256: string }>(join(dir, `${name}.json`));
  const checks = {
    "berkas sama dengan hasil render": sha(video) === info.sha256,
    "1080x1920": info.width === 1080 && info.height === 1920,
    "30 fps": info.fps === "30/1",
    "durasi sesuai naskah": Math.abs(info.duration - script.duration_s) < 0.2,
    "loudness -18..-13 LUFS": info.loudness.integrated >= -18 && info.loudness.integrated <= -13,
    "true peak <= -1 dBTP": info.loudness.truePeak <= -1,
    "naskah lolos validator": report.errors.length === 0,
  };
  const frames = join(dir, `qa-${name}-frames`);
  rmSync(frames, { recursive: true, force: true });
  mkdirSync(frames);
  script.scenes.forEach((scene) => {
    execFileSync("ffmpeg", ["-v", "error", "-y", "-ss", String((scene.start + scene.end) / 2), "-i", video, "-frames:v", "1", join(frames, `${scene.id}.png`)]);
  });
  const inputs = script.scenes.flatMap((s) => ["-i", join(frames, `${s.id}.png`)]);
  const n = script.scenes.length;
  const scaled = script.scenes.map((_, i) => `[${i}]scale=360:640[v${i}]`).join(";");
  const layout = script.scenes.map((_, i) => `${(i % 4) * 360}_${Math.floor(i / 4) * 640}`).join("|");
  const sheet = join(dir, `qa-${name}-sheet.png`);
  execFileSync("ffmpeg", ["-v", "error", "-y", ...inputs, "-filter_complex",
    `${scaled};${script.scenes.map((_, i) => `[v${i}]`).join("")}xstack=inputs=${n}:layout=${layout}:fill=white`, "-frames:v", "1", sheet]);
  const failed = Object.entries(checks).filter(([, ok]) => !ok).map(([k]) => k);
  const result = { checks, failed, missing: manifest.missing, sheet, manual: ["bandingkan tiap frame dengan sheet", "tonton dengan suara", "periksa caption dan sumber"] };
  save(join(dir, `qa-${name}.json`), result);
  orch.record(episode, `qa:${name}`, { failed }, !draft && !failed.length ? "qa_passed" : undefined);
  return result;
}
