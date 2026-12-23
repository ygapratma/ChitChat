import { createHash } from "node:crypto";
import { appendFileSync, existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { z } from "zod";
import { Cast, Config, Dossier, Script, Topic, type Report } from "./schema.ts";
import { renderBlockers, validateConsistency, verifyLockedFiles } from "./validate-consistency.ts";
import { hasTerm, validateDossier, validateFacts } from "./validate-facts.ts";
import { storyboard } from "./storyboard.ts";

export const STATUSES = [
  "topic_candidate", "topic_approved", "researched", "scripted",
  "assets_ready", "rendered", "qa_passed", "approved", "published",
] as const;
type Status = (typeof STATUSES)[number] | "rejected" | "blocked_sensitive" | "failed:research" | "failed:script" | "correction_needed";
export type Gate = "topic" | "storyboard" | "final";
type Approval = { by: string; note: string; at: string; hash: string; sensitive_ok?: boolean };
export type State = { status: Status; approvals: Partial<Record<Gate, Approval>> };

export class Orchestrator {
  home: string;
  config: Config;
  now: () => Date;

  constructor(home: string, now: () => Date = () => new Date()) {
    this.home = home;
    this.now = now;
    this.config = this.read(join(home, "config.json"), Config);
  }

  private today() { return this.now().toISOString().slice(0, 10); }

  private read<T>(path: string, schema: z.ZodType<T>): T {
    if (!existsSync(path)) throw new Error(`berkas tidak ada: ${path}`);
    const result = schema.safeParse(JSON.parse(readFileSync(path, "utf8")));
    if (!result.success) throw new Error(`${path} tidak sesuai skema:\n${z.prettifyError(result.error)}`);
    return result.data;
  }

  dir(episode: string): string {
    if (!/^[a-z0-9-]+$/.test(episode)) throw new Error(`nama episode tidak sah: ${episode}`);
    return join(this.home, "episodes", episode);
  }

  state(episode: string): State {
    const path = join(this.dir(episode), "state.json");
    if (!existsSync(path)) throw new Error(`episode tidak dikenal: ${episode}`);
    return JSON.parse(readFileSync(path, "utf8")) as State;
  }

  private save(episode: string, state: State, event: string, detail: unknown = {}) {
    writeFileSync(join(this.dir(episode), "state.json"), JSON.stringify(state, null, 2) + "\n");
    this.log(episode, event, { status: state.status, detail });
  }

  private log(episode: string, event: string, data: object) {
    appendFileSync(join(this.dir(episode), "log.jsonl"), JSON.stringify({ at: this.now().toISOString(), event, ...data }) + "\n");
  }

  private hash(episode: string, ...files: string[]) {
    const h = createHash("sha256");
    for (const file of files) h.update(readFileSync(join(this.dir(episode), file)));
    return h.digest("hex");
  }

  private require(episode: string, ...allowed: Status[]): State {
    const state = this.state(episode);
    if (!allowed.includes(state.status)) {
      throw new Error(`status ${state.status}; perintah ini butuh ${allowed.join(" / ")}`);
    }
    return state;
  }

  create(title: string): string {
    const slug = title.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40);
    if (!slug) throw new Error("judul kosong");
    const episode = `${this.today()}-${slug}`;
    const dir = this.dir(episode);
    if (existsSync(dir)) throw new Error(`sudah ada: ${episode}`);
    mkdirSync(join(dir, "assets"), { recursive: true });
    const skeleton = {
      episode, title, why_trending: "", ambiguity: "", pillar: "tren", trend_element: "", trend_source: "",
      trend_seen_at: this.today(), scores: { virality: 0, ambiguity: 0, sensitivity: 0 }, links: [],
    };
    writeFileSync(join(dir, "topic.json"), JSON.stringify(skeleton, null, 2) + "\n");
    this.save(episode, { status: "topic_candidate", approvals: {} }, "new", { title });
    return episode;
  }

  private topic(episode: string) { return this.read(join(this.dir(episode), "topic.json"), Topic); }

  /** Skor bisa keliru diisi, jadi kata kunci juga memaksa jalur sensitif. */
  isSensitive(episode: string): boolean {
    const topic = this.topic(episode);
    const text = `${topic.title} ${topic.why_trending} ${topic.ambiguity}`;
    return topic.scores.sensitivity >= this.config.sensitive_threshold
      || this.config.sensitive_keywords.some((k) => hasTerm(text, k));
  }

  approve(episode: string, gate: Gate, by: string, note: string, sensitiveOk = false): State {
    if (!by.trim() || !note.trim()) throw new Error("--by dan --note wajib diisi");
    const state = gate === "topic" ? this.require(episode, "topic_candidate", "blocked_sensitive")
      : gate === "storyboard" ? this.require(episode, "scripted")
      : this.require(episode, "qa_passed");
    const files = gate === "topic" ? ["topic.json"] : gate === "storyboard" ? ["script.json", "dossier.json"] : ["render.mp4"];
    if (gate === "topic" && this.isSensitive(episode) && !sensitiveOk) {
      state.status = "blocked_sensitive";
      this.save(episode, state, "blocked", { reason: "topik sensitif" });
      return state;
    }
    state.approvals[gate] = { by, note, at: this.now().toISOString(), hash: this.hash(episode, ...files), sensitive_ok: sensitiveOk || undefined };
    if (gate === "topic") state.status = "topic_approved";
    if (gate === "final") state.status = "approved";
    this.save(episode, state, `approve:${gate}`, { by, note });
    return state;
  }

  private assertUnchanged(episode: string, state: State) {
    if (state.approvals.topic?.hash !== this.hash(episode, "topic.json")) {
      throw new Error("topic.json berubah setelah disetujui; jalankan `orch reopen` lalu setujui ulang");
    }
  }

  /** Catat hasil tahap produksi; status hanya maju bila diberikan. */
  record(episode: string, event: string, detail: object, status?: Status) {
    const state = this.state(episode);
    const next = { assets_ready: "scripted", rendered: "assets_ready", qa_passed: "rendered" } as Record<string, Status>;
    if (status && state.status !== status) {
      if (state.status !== next[status]) throw new Error(`status ${state.status}; tidak bisa lompat ke ${status}`);
      state.status = status;
    }
    this.save(episode, state, event, detail);
  }

  reopen(episode: string, note: string): State {
    const state = this.state(episode);
    if (state.status === "published") throw new Error("episode terbit: pakai `orch correction`");
    state.status = "topic_candidate";
    state.approvals = {};
    this.save(episode, state, "reopen", { note });
    return state;
  }

  mark(episode: string, status: "rejected" | "correction_needed", note: string): State {
    if (!note.trim()) throw new Error("--note wajib diisi");
    const state = status === "correction_needed" ? this.require(episode, "published") : this.state(episode);
    state.status = status;
    this.save(episode, state, status, { note });
    return state;
  }

  check(episode: string, stage: "research" | "script"): Report & { blockers: string[] } {
    const dir = this.dir(episode);
    const dossier = this.read(join(dir, "dossier.json"), Dossier);
    const base = validateDossier(dossier, this.config, this.today());
    if (dossier.episode !== episode) base.errors.push("dossier milik episode lain");
    if (stage === "research") return { ...base, blockers: [] };

    const topic = this.topic(episode);
    const script = this.read(join(dir, "script.json"), Script);
    const characters = join(this.home, "characters");
    const cast = this.read(join(characters, "cast.json"), Cast);
    const facts = validateFacts(script, dossier, topic, this.config);
    const look = validateConsistency(script, cast, this.config);
    const errors = [...base.errors, ...verifyLockedFiles(cast, characters), ...facts.errors, ...look.errors];
    const warnings = [...base.warnings, ...facts.warnings, ...look.warnings];
    if (script.episode !== episode) errors.push("naskah milik episode lain");
    if (this.isSensitive(episode) && script.track !== "sensitif") errors.push("topik sensitif wajib track sensitif");
    const age = (this.now().getTime() - Date.parse(topic.trend_seen_at)) / 86_400_000;
    if (topic.pillar === "tren" && age > this.config.trend_max_age_days) {
      warnings.push(`tren berumur ${Math.floor(age)} hari, cek ulang sebelum dibuat`);
    }
    return { errors, warnings, blockers: renderBlockers(script, cast) };
  }

  private advance(episode: string, stage: "research" | "script", from: Status[], to: Status) {
    const state = this.require(episode, ...from);
    this.assertUnchanged(episode, state);
    let report;
    try {
      report = this.check(episode, stage);
    } catch (error) {
      report = { errors: [(error as Error).message], warnings: [], blockers: [] };
    }
    state.status = report.errors.length ? `failed:${stage}` : to;
    delete state.approvals.storyboard;
    this.save(episode, state, stage, report);
    return { state, ...report };
  }

  research(episode: string) {
    return this.advance(episode, "research", ["topic_approved", "failed:research", "researched"], "researched");
  }

  script(episode: string) {
    const result = this.advance(episode, "script", ["researched", "failed:script", "scripted", "assets_ready", "rendered", "qa_passed"], "scripted");
    if (!result.errors.length) {
      const dir = this.dir(episode);
      const script = this.read(join(dir, "script.json"), Script);
      const dossier = this.read(join(dir, "dossier.json"), Dossier);
      writeFileSync(join(dir, "storyboard.md"), storyboard(script, dossier, result.warnings, result.blockers));
    }
    return result;
  }

  /** Persetujuan storyboard gugur bila naskah atau dossier diubah sesudahnya. */
  storyboardApproved(episode: string): boolean {
    return this.state(episode).approvals.storyboard?.hash === this.hash(episode, "script.json", "dossier.json");
  }

  list(): { episode: string; status: Status; storyboard: boolean }[] {
    const root = join(this.home, "episodes");
    if (!existsSync(root)) return [];
    return readdirSync(root).filter((e) => existsSync(join(root, e, "state.json"))).sort()
      .map((episode) => ({ episode, status: this.state(episode).status, storyboard: Boolean(this.state(episode).approvals.storyboard) }));
  }
}
