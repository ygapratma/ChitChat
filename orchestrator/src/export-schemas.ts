import { writeFileSync } from "node:fs";
import { z } from "zod";
import { Cast, Dossier, Script, Topic } from "./schema.ts";

for (const [name, schema] of Object.entries({ topic: Topic, dossier: Dossier, script: Script, cast: Cast })) {
  const out = new URL(`../templates/${name}.schema.json`, import.meta.url);
  writeFileSync(out, JSON.stringify(z.toJSONSchema(schema, { io: "input" }), null, 2) + "\n");
}
