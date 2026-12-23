import type { Dossier, Script } from "./schema.ts";

export function storyboard(script: Script, dossier: Dossier, warnings: string[], blockers: string[]): string {
  const out = [`# Storyboard: ${script.title}`, "", `Jalur ${script.track} · ${script.duration_s} detik · musik: ${script.music}`, ""];
  for (const s of script.scenes) {
    out.push(`## ${s.id} · ${s.start}-${s.end} dtk · ${s.beat}`, "");
    out.push(`- Lokasi: ${s.location}`);
    out.push(`- Tampil: ${s.visible.map((v) => `${v.name} (${v.expression})`).join(", ") || "-"}`);
    out.push(`- Visual: ${s.action}`);
    if (s.on_screen_text.length) out.push(`- Teks layar: ${s.on_screen_text.join(" / ")}`);
    if (s.source_on_screen) out.push(`- Sumber di layar: ${s.source_on_screen}`);
    if (s.sfx.length) out.push(`- SFX: ${s.sfx.join(", ")}`);
    out.push("");
    for (const l of s.lines) out.push(`> **${l.speaker}** [${l.kind}${l.refs.length ? " " + l.refs.join(",") : ""}]: ${l.text}`, ">");
    out.push("");
  }
  out.push("## Fakta dan sumber (periksa kutipannya)", "");
  for (const f of dossier.facts) {
    out.push(`**${f.id}** (${f.certainty}) ${f.text}`);
    for (const s of f.sources) out.push(`- [${s.publisher}, ${s.date}](${s.url}): "${s.quote}"`);
    out.push("");
  }
  out.push("## Belum jelas", "", ...dossier.unclear.map((u) => `- ${u.id}: ${u.text}`), "");
  out.push("## Caption", "", ...Object.entries(script.captions).flatMap(([k, v]) => [`**${k}**: ${v}`, ""]));
  out.push(`**Komentar pin**: ${script.pinned_comment}`, "");
  out.push("## Peringatan validator", "", ...(warnings.length ? warnings.map((w) => `- ${w}`) : ["- tidak ada"]), "");
  out.push("## Penghalang render penuh", "", ...(blockers.length ? blockers.map((b) => `- ${b}`) : ["- tidak ada"]), "");
  return out.join("\n");
}
