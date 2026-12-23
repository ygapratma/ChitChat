import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { hasTerm } from "./validate-facts.ts";
import type { Cast, Config, Report, Script } from "./schema.ts";

export function verifyLockedFiles(cast: Cast, charactersDir: string): string[] {
  const errors: string[] = [];
  const narrator = cast.characters[cast.narrator];
  if (!narrator || !Object.keys(narrator.locked_files).length) {
    errors.push(`tokoh utama ${cast.narrator} harus punya berkas terkunci (sheet dan lock)`);
  }
  for (const [name, character] of Object.entries(cast.characters)) {
    for (const [file, expected] of Object.entries(character.locked_files)) {
      const path = join(charactersDir, file);
      if (!existsSync(path)) errors.push(`${name}: berkas terkunci hilang: ${file}`);
      else if (createHash("sha256").update(readFileSync(path)).digest("hex") !== expected) {
        errors.push(`${name}: ${file} berubah. Perubahan sheet/lock butuh versi baru dan persetujuan pemilik`);
      }
    }
  }
  return errors;
}

export function validateConsistency(script: Script, cast: Cast, config: Config): Report {
  const errors: string[] = [];
  const warnings: string[] = [];
  let clock = 0;

  for (const scene of script.scenes) {
    if (scene.start !== clock) errors.push(`${scene.id}: mulai ${scene.start}, seharusnya ${clock}`);
    if (scene.end <= scene.start) errors.push(`${scene.id}: durasi tidak positif`);
    clock = scene.end;

    const present = new Set([...scene.visible.map((v) => v.name), ...scene.lines.map((l) => l.speaker)]);
    if (present.size > cast.max_per_scene) errors.push(`${scene.id}: ${present.size} karakter, maksimal ${cast.max_per_scene}`);
    for (const name of present) {
      if (!cast.characters[name]) errors.push(`${scene.id}: karakter tidak terdaftar: ${name}`);
    }

    const described = [scene.location, scene.action, ...scene.on_screen_text].join(" ");
    for (const { name, expression, outfit } of scene.visible) {
      const c = cast.characters[name];
      if (!c) continue;
      if (c.voice_only) errors.push(`${scene.id}: ${name} hanya boleh suara`);
      if (!c.expressions.includes(expression)) errors.push(`${scene.id}: ekspresi ${name} "${expression}" tidak terdaftar`);
      if (!c.outfits.includes(outfit)) errors.push(`${scene.id}: kostum ${name} "${outfit}" bukan varian resmi`);
      for (const term of c.forbidden_terms) {
        if (hasTerm(described, term)) errors.push(`${scene.id}: deskripsi melanggar lock ${name}: "${term}"`);
      }
    }
    for (const line of scene.lines) {
      const c = cast.characters[line.speaker];
      if (c && !c.voice_only && !scene.visible.some((v) => v.name === line.speaker)) {
        errors.push(`${scene.id}: ${line.speaker} bicara tapi tidak tampil`);
      }
      if (line.speaker === cast.narrator && /\b(aku|saya)\b/i.test(line.text)) {
        warnings.push(`${scene.id}: narator memakai "aku/saya", bukan "gw"`);
      }
    }

    const words = scene.lines.reduce((n, l) => n + l.text.split(/\s+/).length, 0);
    const limit = Math.floor((scene.end - scene.start) * config.max_words_per_second);
    if (words > limit) errors.push(`${scene.id}: ${words} kata, maksimal ${limit} untuk durasinya`);
  }

  if (clock !== script.duration_s) errors.push(`duration_s ${script.duration_s} tidak sama dengan akhir adegan ${clock}`);
  if (clock < config.duration_s.min || clock > config.duration_s.max) {
    errors.push(`durasi ${clock} di luar ${config.duration_s.min}-${config.duration_s.max} detik`);
  }
  if (!script.scenes.some((s) => s.visible.some((v) => v.name === cast.narrator))) {
    errors.push(`${cast.narrator} tidak pernah tampil`);
  }
  return { errors, warnings };
}

/** Hal yang tidak menggagalkan naskah, tetapi melarang render penuh. */
export function renderBlockers(script: Script, cast: Cast): string[] {
  const names = new Set(script.scenes.flatMap((s) => s.visible.map((v) => v.name)));
  const blockers = [...names]
    .filter((n) => !cast.characters[n]?.sheet_approved)
    .map((n) => `sheet ${n} belum disetujui`);
  if (!cast.voices_approved) blockers.push("suara v1 belum disetujui");
  return blockers;
}
