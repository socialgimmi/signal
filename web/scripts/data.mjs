// Riunisce i JSON pubblicati dal motore, dopo averli validati con lo stesso schema usato in Python.
// Un file non valido ferma la costruzione: resta online la versione precedente.
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import Ajv from "ajv/dist/2020.js";

const web = join(import.meta.dirname, "..");
if (process.env.DATA_DIR && process.env.VERCEL) throw new Error("DATA_DIR serve solo ai test, mai online");
const folder = process.env.DATA_DIR ?? join(web, "../data");
const schema = JSON.parse(readFileSync(join(web, "../schema/signal.schema.json"), "utf8"));
const ajv = new Ajv({ allErrors: true, strict: false });
ajv.addSchema(schema, "signal");

function load(path, kind) {
  const value = JSON.parse(readFileSync(path, "utf8"));
  const check = ajv.getSchema(`signal#/$defs/${kind}`);
  if (!check(value)) throw new Error(`${path} non rispetta lo schema: ${ajv.errorsText(check.errors)}`);
  return value;
}

function all(name, kind) {
  return ["XMIL", "XNYS"].flatMap((market) => {
    const dir = join(folder, name, market);
    if (!existsSync(dir)) return [];
    return readdirSync(dir).filter((f) => f.endsWith(".json")).sort().map((f) => load(join(dir, f), kind));
  });
}

const status = join(folder, "status.json");
const data = {
  status: existsSync(status) ? load(status, "status") : null,
  method: load(join(folder, "method.json"), "method"),
  signals: all("signals", "signals_file").flatMap((f) => f.signals),
  outcomes: all("outcomes", "outcomes_file").flatMap((f) => f.outcomes),
};
mkdirSync(join(web, "generated"), { recursive: true });
writeFileSync(join(web, "generated/data.json"), JSON.stringify(data));
console.log(`Dati validati: ${data.signals.length} segnali, ${data.outcomes.length} esiti.`);
