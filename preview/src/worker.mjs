// Runs the real calculation API (FastAPI + engine) inside the browser.
// The page sends { id, method, path, body }; the worker answers { id, status, body }.
import { startEngine } from "./engine.mjs";
import { loadPyodide } from "./pyodide.mjs";

// Python sources travel as readable text ({ path: source }), not as archives, so
// that they can be inspected and served by any static host.
const FILES = ["pyodide.asm.wasm", "stdlib.json", "packages.json", "pydantic_core.wasm"];

const CRC_TABLE = Uint32Array.from({ length: 256 }, (_, n) => {
  for (let bit = 0; bit < 8; bit++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1;
  return n;
});

function crc32(bytes) {
  let crc = 0xffffffff;
  for (const byte of bytes) crc = CRC_TABLE[(crc ^ byte) & 0xff] ^ (crc >>> 8);
  return (crc ^ 0xffffffff) >>> 0;
}

// Python imports its standard library from a zip: build it here, uncompressed.
function zip(files) {
  const encoder = new TextEncoder();
  const parts = [];
  const directory = [];
  let offset = 0;
  let directorySize = 0;
  const entries = Object.entries(files);
  for (const [path, source] of entries) {
    const name = encoder.encode(path);
    const data = encoder.encode(source);
    const common = new DataView(new ArrayBuffer(26));
    common.setUint16(0, 20, true); // version needed
    common.setUint16(8, 0x21, true); // date: 1980-01-01
    common.setUint32(10, crc32(data), true);
    common.setUint32(14, data.length, true);
    common.setUint32(18, data.length, true);
    common.setUint16(22, name.length, true);
    parts.push(Uint8Array.of(0x50, 0x4b, 3, 4), common, name, data);

    const tail = new DataView(new ArrayBuffer(14));
    tail.setUint32(10, offset, true);
    directory.push(Uint8Array.of(0x50, 0x4b, 1, 2, 20, 0), common, tail, name);
    directorySize += 46 + name.length;
    offset += 30 + name.length + data.length;
  }
  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true);
  end.setUint16(8, entries.length, true);
  end.setUint16(10, entries.length, true);
  end.setUint32(12, directorySize, true);
  end.setUint32(16, offset, true);
  return new Blob([...parts, ...directory, end]);
}

// Real progress: the bytes received, against the sizes written at build time.
async function download(sizes) {
  const total = Object.values(sizes).reduce((sum, size) => sum + size, 0);
  let received = 0;
  const load = async (name) => {
    const response = await fetch(new URL(name, import.meta.url));
    if (!response.ok) throw new Error(`${name}: ${response.status}`);
    const chunks = [];
    const reader = response.body.getReader();
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      chunks.push(value);
      received += value.length;
      postMessage({ type: "progress", received, total });
    }
    return new Blob(chunks);
  };
  return Object.fromEntries(
    await Promise.all(FILES.map(async (name) => [name, await load(name)])),
  );
}

async function start() {
  const sizes = await (await fetch(new URL("sizes.json", import.meta.url))).json();
  const blobs = await download(sizes);
  const stdlib = zip(JSON.parse(await blobs["stdlib.json"].text()));
  const wasm = new Blob([blobs["pyodide.asm.wasm"]], { type: "application/wasm" });

  // Pyodide fetches its own files by name: hand it the ones already received.
  const networkFetch = self.fetch.bind(self);
  self.fetch = (input, init) => {
    const name = String(input?.url ?? input).split("/").pop();
    if (name === "pyodide.asm.wasm") {
      return Promise.resolve(new Response(wasm, { headers: { "Content-Type": "application/wasm" } }));
    }
    if (name === "python_stdlib.zip") return Promise.resolve(new Response(stdlib));
    return networkFetch(input, init);
  };

  const pyodide = await loadPyodide({ indexURL: new URL(".", import.meta.url).href });
  self.fetch = networkFetch;
  return startEngine(
    pyodide,
    JSON.parse(await blobs["packages.json"].text()),
    await blobs["pydantic_core.wasm"].arrayBuffer(),
  );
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
