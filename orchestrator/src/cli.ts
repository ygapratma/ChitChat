import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { Orchestrator, type Gate } from "./pipeline.ts";
import { assets, qa, render } from "./produce.ts";

const HELP = `orch new "<isu>"
orch approve <episode> --gate topic|storyboard|final --by <nama> --note <catatan> [--sensitive-ok]
orch research <episode>     validasi dossier.json
orch script <episode>       validasi script.json, tulis storyboard.md
orch validate <episode>     periksa tanpa mengubah status
orch assets <episode>       siapkan gambar, SFX, musik; daftar yang kurang
orch render <episode> [--draft]
orch qa <episode> [--draft]
orch status
orch reject|reopen|correction <episode> --note <catatan>`;

function main(argv: string[]): number {
  const { values, positionals } = parseArgs({
    args: argv,
    allowPositionals: true,
    options: { gate: { type: "string" }, by: { type: "string" }, note: { type: "string" }, "sensitive-ok": { type: "boolean" }, draft: { type: "boolean" } },
  });
  const [command, target] = positionals;
  const home = process.env.ORCH_HOME ?? join(dirname(fileURLToPath(import.meta.url)), "..");
  const orch = new Orchestrator(home);
  const need = () => {
    if (!target) throw new Error("argumen episode/isu wajib");
    return target;
  };
  const print = (r: { errors: string[]; warnings: string[]; blockers: string[] }) => {
    for (const e of r.errors) console.log(`GAGAL  ${e}`);
    for (const w of r.warnings) console.log(`AWAS   ${w}`);
    for (const b of r.blockers) console.log(`TAHAN  render penuh: ${b}`);
    console.log(`${r.errors.length} galat, ${r.warnings.length} peringatan`);
    return r.errors.length ? 1 : 0;
  };

  switch (command) {
    case "new": console.log(orch.create(need())); return 0;
    case "approve": {
      const gate = values.gate as Gate;
      if (!["topic", "storyboard", "final"].includes(gate)) throw new Error("--gate topic|storyboard|final");
      console.log(orch.approve(need(), gate, values.by ?? "", values.note ?? "", values["sensitive-ok"]).status);
      return 0;
    }
    case "research":
    case "script": {
      const result = command === "research" ? orch.research(need()) : orch.script(need());
      console.log(`status: ${result.state.status}`);
      return print(result);
    }
    case "validate": return print(orch.check(need(), "script"));
    case "status":
      for (const e of orch.list()) console.log(`${e.episode}  ${e.status}${e.storyboard ? "  (storyboard disetujui)" : ""}`);
      return 0;
    case "reject": console.log(orch.mark(need(), "rejected", values.note ?? "").status); return 0;
    case "correction": console.log(orch.mark(need(), "correction_needed", values.note ?? "").status); return 0;
    case "reopen": console.log(orch.reopen(need(), values.note ?? "").status); return 0;
    case "assets": {
      const result = assets(orch, need());
      for (const m of result.missing) console.log(`KURANG ${m}`);
      console.log(`${result.assets.length} aset, ${result.missing.length} kekurangan`);
      return 0;
    }
    case "render": console.log(render(orch, need(), values.draft ?? false)); return 0;
    case "qa": {
      const result = qa(orch, need(), values.draft ?? false);
      for (const [name, ok] of Object.entries(result.checks)) console.log(`${ok ? "OK    " : "GAGAL "} ${name}`);
      console.log(`contact sheet: ${result.sheet}`);
      return result.failed.length ? 1 : 0;
    }
    case "scout":
      console.error(`orch ${command}: belum dibangun (tahap berikutnya)`);
      return 2;
    default: console.log(HELP); return command ? 2 : 0;
  }
}

try {
  process.exitCode = main(process.argv.slice(2));
} catch (error) {
  console.error((error as Error).message);
  process.exitCode = 1;
}
