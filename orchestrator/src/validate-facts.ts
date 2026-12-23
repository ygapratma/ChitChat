import type { Config, Dossier, Report, Script, Topic } from "./schema.ts";

const HEDGE = /\b(diduga|disebut|menurut|dilaporkan|media)\b/i;
const LOOKS_FACTUAL = /\b(19|20)\d\d\b|\b(faktanya|ternyata|resmi|terbukti)\b/i;

export const hasTerm = (haystack: string, term: string): boolean => {
  const escaped = term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return new RegExp(`(?<![\\p{L}\\p{N}])${escaped}(?![\\p{L}\\p{N}])`, "iu").test(haystack);
};

const duplicates = (ids: string[]) => ids.filter((id, i) => ids.indexOf(id) !== i);

export function validateDossier(dossier: Dossier, config: Config, today: string): Report {
  const errors: string[] = [];
  const ids = [...dossier.claims, ...dossier.facts, ...dossier.unclear].map((x) => x.id);
  for (const id of duplicates(ids)) errors.push(`id ganda: ${id}`);
  if (dossier.checked_at > today) errors.push("checked_at di masa depan");
  for (const fact of dossier.facts) {
    const hosts = new Set<string>();
    for (const source of fact.sources) {
      const host = new URL(source.url).hostname.replace(/^www\./, "");
      const domain = config.credible_domains.find((d) => host === d || host.endsWith(`.${d}`));
      if (!domain) errors.push(`${fact.id}: ${host} tidak ada di daftar sumber kredibel`);
      else hosts.add(domain);
      if (source.date > today) errors.push(`${fact.id}: tanggal sumber di masa depan (${source.date})`);
    }
    if (fact.key && hosts.size < 2) errors.push(`${fact.id}: fakta kunci butuh minimal 2 sumber kredibel berbeda`);
  }
  return { errors, warnings: [] };
}

export function validateFacts(script: Script, dossier: Dossier, topic: Topic, config: Config): Report {
  const errors: string[] = [];
  const warnings: string[] = [];
  if (topic.pillar !== "hidup" && !dossier.facts.length) errors.push("dossier tanpa fakta hanya untuk pilar hidup");
  const pools = {
    klaim: new Set(dossier.claims.map((c) => c.id)),
    fakta: new Set(dossier.facts.map((f) => f.id)),
    belum_jelas: new Set(dossier.unclear.map((u) => u.id)),
  };
  const facts = new Map(dossier.facts.map((f) => [f.id, f]));
  const publishersUsed = new Set<string>();
  let factInWindow = false;

  for (const scene of script.scenes) {
    for (const line of scene.lines) {
      const where = `${scene.id} ${line.speaker}`;
      if (line.kind === "cerita" || line.kind === "lelucon") {
        if (line.refs.length) errors.push(`${where}: baris ${line.kind} tidak boleh punya refs`);
        if (LOOKS_FACTUAL.test(line.text)) warnings.push(`${where}: terdengar seperti fakta tapi tidak ditandai: "${line.text}"`);
        continue;
      }
      if (!line.refs.length) errors.push(`${where}: baris ${line.kind} tanpa refs ke dossier`);
      for (const ref of line.refs) {
        if (!pools[line.kind].has(ref)) errors.push(`${where}: ${ref} bukan ${line.kind} di dossier`);
      }
      if (line.kind !== "fakta") continue;
      if (scene.start >= config.fact_window_s.from && scene.start < config.fact_window_s.to) factInWindow = true;
      for (const fact of line.refs.flatMap((r) => facts.get(r) ?? [])) {
        if (fact.certainty === "dilaporkan" && !HEDGE.test(line.text)) {
          errors.push(`${where}: ${fact.id} hanya "dilaporkan", naskah harus menyebutnya sebagai dugaan/laporan`);
        }
        const names = [...new Set(fact.sources.map((s) => s.publisher))];
        if (!names.some((n) => scene.source_on_screen.includes(n))) {
          errors.push(`${where}: sumber ${fact.id} belum tampil di layar`);
        }
        const shown = names.filter((n) => scene.source_on_screen.includes(n));
        for (const n of shown) publishersUsed.add(n);
      }
    }
  }
  // Episode cerita hidup boleh tanpa fakta; begitu ada satu fakta, aturan lengkap berlaku lagi.
  const storyOnly = topic.pillar === "hidup" && dossier.facts.length === 0;
  if (!factInWindow && !storyOnly) {
    errors.push(`tidak ada sisipan fakta yang mulai di detik ${config.fact_window_s.from}-${config.fact_window_s.to}`);
  }
  for (const [platform, caption] of Object.entries(script.captions)) {
    for (const name of publishersUsed) {
      if (!caption.includes(name)) errors.push(`caption ${platform}: atribusi "${name}" hilang`);
    }
    if (!caption.includes("?")) errors.push(`caption ${platform}: tidak diakhiri pertanyaan ke penonton`);
    if (!/\bAI\b/.test(caption)) errors.push(`caption ${platform}: label AI hilang`);
  }

  const hook = script.scenes[0];
  const hookText = [...hook.on_screen_text, ...hook.lines.map((l) => l.text)].join(" ");
  if (hook.beat !== "hook" || hook.end > config.hook_max_s) errors.push(`adegan pertama harus hook 0-${config.hook_max_s} detik`);
  if (!hasTerm(hookText, topic.trend_element)) errors.push(`hook tidak memakai trend_element "${topic.trend_element}"`);

  if (script.track === "sensitif") {
    const all = JSON.stringify(script);
    for (const term of config.forbidden_in_sensitive) {
      if (hasTerm(all, term)) errors.push(`jalur sensitif: kata terlarang "${term}"`);
    }
    if (script.scenes.some((s) => s.lines.some((l) => l.kind === "lelucon"))) errors.push("jalur sensitif: tanpa lelucon");
  }
  return { errors, warnings };
}
