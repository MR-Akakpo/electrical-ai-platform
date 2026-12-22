// Runs the real calculation API (FastAPI + engine) inside the browser.
// The page sends { id, method, path, body }; the worker answers { id, status, body }.
import { startEngine } from "./engine.mjs";
import { loadPyodide } from "./pyodide.mjs";

const CITIES = "/app/elec_engine/data/sunshine/cities.json";

const at = (name) => new URL(name, import.meta.url);

// The files are compressed at build time (see bundle.mjs). A host or a proxy may
// already have undone it: the first two bytes tell.
async function open(name, onBytes) {
  const response = await fetch(at(name));
  if (!response.ok) throw new Error(`${name}: ${response.status}`);
  const reader = response.body.getReader();
  const first = await reader.read();
  let next = first;
  const stream = new ReadableStream({
    async pull(controller) {
      const { done, value } = next ?? (await reader.read());
      next = null;
      if (done) return controller.close();
      onBytes(value.length);
      controller.enqueue(value);
    },
  });
  const compressed = first.value?.[0] === 0x1f && first.value[1] === 0x8b;
  return compressed ? stream.pipeThrough(new DecompressionStream("gzip")) : stream;
}

async function start() {
  const { sizes, lock } = await (await fetch(at("manifest.json"))).json();
  const total = Object.values(sizes).reduce((sum, size) => sum + size, 0);
  let received = 0;
  const load = async (name, type) => {
    const stream = await open(name, (bytes) => {
      received += bytes;
      postMessage({ type: "progress", ratio: Math.min(1, received / total) });
    });
    return new Response(stream, { headers: { "Content-Type": type } });
  };
  const wasm = load("pyodide.wasm.bin", "application/wasm");
  const stdlib = load("stdlib.bin", "application/zip");
  const packages = load("packages.bin", "application/zip").then((r) => r.arrayBuffer());
  const glue = await (await load("pyodide.asm.bin", "text/javascript")).blob();
  const { default: createPyodideModule } = await import(URL.createObjectURL(glue));

  // Pyodide asks for its files by name: give it the downloads under way, so that
  // the browser compiles the runtime while it arrives.
  const networkFetch = self.fetch.bind(self);
  self.fetch = (input, init) => {
    const name = String(input?.url ?? input).split("/").pop();
    if (name === "pyodide.asm.wasm") return wasm;
    if (name === "python_stdlib.zip") return stdlib;
    return networkFetch(input, init);
  };
  const pyodide = await loadPyodide({
    indexURL: at(".").href,
    createPyodideModule,
    lockFileContents: JSON.stringify(lock),
  });
  self.fetch = networkFetch;
  const call = startEngine(pyodide, await packages);

  // The towns of the solar screen come after the rest; a search waits for them.
  const cities = open("cities.bin", () => {})
    .then((stream) => new Response(stream).arrayBuffer())
    .then((data) => pyodide.FS.writeFile(CITIES, new Uint8Array(data)));
  cities.catch(() => {}); // told to whoever searches
  return async (method, path, body) => {
    if (path.startsWith("/guided/sunshine")) await cities;
    return call(method, path, body);
  };
}

const ready = start();
ready.then(
  () => postMessage({ type: "ready" }),
  (error) => postMessage({ type: "failed", message: String(error) }),
);

// One calculation at a time, in order; a request cancelled before its turn is skipped.
const cancelled = new Set();
let queue = ready;
self.onmessage = ({ data }) => {
  if (data.type === "cancel") {
    cancelled.add(data.id);
    return;
  }
  queue = queue.then(async () => {
    // Let a pending "cancel" message through before starting.
    await new Promise((resolve) => setTimeout(resolve));
    if (cancelled.delete(data.id)) return;
    try {
      const call = await ready;
      const answer = await call(data.method, data.path, data.body);
      const [status, body] = answer.toJs();
      answer.destroy();
      postMessage({ type: "answer", id: data.id, status, body });
    } catch (error) {
      postMessage({ type: "answer", id: data.id, error: String(error) });
    }
  });
  queue = queue.catch(() => {
    postMessage({ type: "answer", id: data.id, error: "engine unavailable" });
  });
};
