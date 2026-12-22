// Starts the built engine in Node and asks it for two answers, so that a broken
// Python package or Pyodide version fails here and not on a visitor's screen.
import { readFile } from "node:fs/promises";
import { loadPyodide } from "pyodide";
import { startEngine } from "./src/engine.mjs";

const read = (name) => readFile(new URL(`./dist/moteur/${name}`, import.meta.url));
const call = startEngine(
  await loadPyodide(),
  JSON.parse(await read("packages.json")),
  await read("pydantic_core.wasm"),
);

async function ask(method, path, body) {
  const [status, answer] = (await call(method, path, body)).toJs();
  if (status !== 200) throw new Error(`${path} answered ${status}: ${answer}`);
  return JSON.parse(answer);
}

const EXAMPLE = { known: "active", value: 7500, phases: 3, voltage_v: 400, length_m: 50 };
const standards = await ask("GET", "/standards", "");
const { result } = await ask("POST", "/guided/circuit", JSON.stringify(EXAMPLE));
if (result.rating_a !== 16) throw new Error(`7.5 kW circuit: ${result.rating_a} A, expected 16 A`);
console.log(`engine started, ${standards.length} standards, 7.5 kW circuit on ${result.rating_a} A`);
