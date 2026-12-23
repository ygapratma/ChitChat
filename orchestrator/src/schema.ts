import { z } from "zod";

const text = z.string().trim().min(1);
const day = z.iso.date();

export const Topic = z.strictObject({
  episode: text,
  title: text,
  why_trending: text,
  ambiguity: text,
  pillar: z.enum(["tren", "berita", "hidup"]),
  trend_element: text,
  trend_source: text,
  trend_seen_at: day,
  scores: z.strictObject({
    virality: z.number().min(0).max(10),
    ambiguity: z.number().min(0).max(10),
    sensitivity: z.number().min(0).max(10),
  }),
  links: z.array(z.url()),
}).refine((t) => t.pillar === "hidup" || t.links.length > 0, "links wajib untuk pilar tren dan berita");

export const Source = z.strictObject({ publisher: text, url: z.url(), date: day, quote: text });

export const Dossier = z.strictObject({
  episode: text,
  checked_at: day,
  claims: z.array(z.strictObject({ id: text, text })),
  facts: z
    .array(
      z.strictObject({
        id: text,
        text,
        key: z.boolean(),
        certainty: z.enum(["terverifikasi", "dilaporkan"]),
        sources: z.array(Source).min(1),
      }),
    ),
  unclear: z.array(z.strictObject({ id: text, text })),
  quoted_parties: z.array(text),
  legal_ethics_risks: z.array(text),
});

export const Line = z.strictObject({
  speaker: text,
  kind: z.enum(["cerita", "lelucon", "klaim", "fakta", "belum_jelas"]),
  text,
  refs: z.array(text).default([]),
  /** jeda hening sebelum baris, detik */
  pause: z.number().min(0).max(2).default(0),
});

export const Scene = z.strictObject({
  id: text,
  start: z.number().min(0),
  end: z.number().positive(),
  beat: z.enum(["hook", "konflik", "fakta", "penutup"]),
  location: text,
  visible: z.array(z.strictObject({ name: text, expression: text, outfit: text })),
  action: text,
  on_screen_text: z.array(text).default([]),
  source_on_screen: z.string().default(""),
  sfx: z.array(text).default([]),
  lines: z.array(Line),
});

export const Script = z.strictObject({
  episode: text,
  title: text,
  track: z.enum(["ringan", "sensitif"]),
  duration_s: z.number().positive(),
  ai_label: z.literal(true),
  music: text,
  callbacks: z.array(text).default([]),
  scenes: z.array(Scene).min(1),
  captions: z.strictObject({ instagram: text, tiktok: text, youtube: text }),
  pinned_comment: text,
});

export const Cast = z.strictObject({
  narrator: text,
  max_per_scene: z.int().positive(),
  voices_approved: z.boolean(),
  characters: z.record(
    z.string(),
    z.strictObject({
      voice_id: text,
      voice_only: z.boolean().default(false),
      sheet_approved: z.boolean(),
      expressions: z.array(text).default([]),
      outfits: z.array(text).default([]),
      forbidden_terms: z.array(text).default([]),
      // berkas yang dikunci: path relatif ke characters/ -> sha256
      locked_files: z.record(z.string(), z.string()).default({}),
    }),
  ),
});

export const Config = z.strictObject({
  sensitive_threshold: z.number(),
  sensitive_keywords: z.array(text),
  forbidden_in_sensitive: z.array(text),
  credible_domains: z.array(text),
  trend_max_age_days: z.number(),
  duration_s: z.strictObject({ min: z.number(), max: z.number() }),
  hook_max_s: z.number(),
  fact_window_s: z.strictObject({ from: z.number(), to: z.number() }),
  max_words_per_second: z.number(),
});

const Box = z.strictObject({ x: z.int().min(0), y: z.int().min(0), width: z.int().positive(), height: z.int().positive() });
export const Sprites = z.strictObject({ sheet: text, poses: z.record(z.string(), Box) });

const Move = z.enum(["push-in", "pull-out", "pan-kiri", "pan-kanan", "tilt-naik", "tilt-turun"]);
export const ShotList = z.strictObject({
  highlight: z.array(text),
  scenes: z.record(z.string(), z.strictObject({
    grade: z.enum(["malam", "lembur", "terang", "drama"]),
    /** Cuplikan tren milik pemilik (mis. meme asli), diputar utuh dengan suaranya. */
    clip: z.strictObject({ file: text, at: z.number().min(0), crop: Box, label: text }).optional(),
    shots: z.array(z.strictObject({
      size: z.enum(["lebar", "medium", "dekat", "insert"]),
      pose: text.optional(),
      /** [baris, frasa] saat shot ini mulai; frasa -1 = setelah baris selesai */
      on: z.tuple([z.int().min(0), z.int().min(-1)]).optional(),
      /** karakter yang diisi close-up, bila bukan tokoh utama */
      who: text.optional(),
      label: text.optional(),
      /** SFX tepat saat shot mulai */
      sfx: text.optional(),
      move: Move,
      whip: z.boolean().optional(),
      insert: z.strictObject({ type: z.enum(["chat", "jadwal", "kartu", "kata", "buku", "panggilan", "mi", "obat", "pulpen"]), title: z.string(), lines: z.array(text).min(1) }).optional(),
    })).min(1),
  })),
});
export type Topic = z.infer<typeof Topic>;
export type Dossier = z.infer<typeof Dossier>;
export type Script = z.infer<typeof Script>;
export type Cast = z.infer<typeof Cast>;
export type Config = z.infer<typeof Config>;
export type Report = { errors: string[]; warnings: string[] };
