// Turns the Python sources into what the browser downloads: archives compressed here,
// because the static host does not compress, where the modules that the engine imports
// are byte code, so that the visitor's machine has nothing to compile. The others stay
// as sources, which are smaller. Called by build.py.
// Usage: node preview/bundle.mjs <folder with packages.zip, stdlib.zip and cities.json>
import { readFile, writeFile } from "node:fs/promises";
import { gzipSync } from "node:zlib";
import { loadPyodide } from "pyodide";
import { startEngine } from "./src/engine.mjs";

const PREPARE = `
import importlib.util, io, marshal, sys, zipfile

STDLIB = "/lib/python314.zip/"
READS_ITS_OWN_SOURCE = {"anyio/__init__.py"}  # its lazy importer parses the file
files = [getattr(m, "__file__", None) or "" for m in list(sys.modules.values())]
imported = {f.removeprefix(STDLIB).removeprefix("/app/") for f in files}

def prepare(archive, optimize):
    result = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(archive.to_py())) as source, zipfile.ZipFile(result, "w") as target:
        for name in sorted(source.namelist()):
            data = source.read(name)
            if name in imported - READS_ITS_OWN_SOURCE and name.endswith(".py"):
                code = compile(data, name, "exec", dont_inherit=True, optimize=optimize)
                unchecked = (1).to_bytes(4, "little") + importlib.util.source_hash(data)
                data = importlib.util.MAGIC_NUMBER + unchecked + marshal.dumps(code)
                name += "c"
            target.writestr(zipfile.ZipInfo(name), data)
    return result.getvalue()

prepare
`;

const folder = process.argv[2];
const output = new URL("./dist/moteur/", import.meta.url);
// A Buffer is a view that Pyodide does not know: give it plain bytes.
const bytes = async (file) => new Uint8Array(await readFile(file));
const runtime = (name) => bytes(new URL(`./node_modules/pyodide/${name}`, import.meta.url));

const pyodide = await loadPyodide();
const packages = await bytes(`${folder}/packages.zip`);
const call = startEngine(pyodide, packages);
await call("GET", "/openapi.json", ""); // imports what the first answers need
const prepare = pyodide.runPython(PREPARE);

// ".bin": a host that sees ".gz" may announce the compression and undo it by itself.
const files = {
  "pyodide.wasm.bin": await runtime("pyodide.asm.wasm"),
  "pyodide.asm.bin": await runtime("pyodide.asm.mjs"),
  // 2: without docstrings, which only the packages use (API descriptions).
  "stdlib.bin": prepare(await bytes(`${folder}/stdlib.zip`), 2).toJs(),
  "packages.bin": prepare(packages, 0).toJs(),
};
const sizes = {};
const later = { "cities.bin": await bytes(`${folder}/cities.json`) };
for (const [name, content] of Object.entries({ ...files, ...later })) {
  const compressed = gzipSync(content, { level: 9 });
  if (name in files) sizes[name] = compressed.length;
  await writeFile(new URL(name, output), compressed);
}
// The runtime's own list of optional packages is not used: only its description is.
const { info } = JSON.parse(new TextDecoder().decode(await runtime("pyodide-lock.json")));
await writeFile(new URL("manifest.json", output), JSON.stringify({ sizes, lock: { info, packages: {} } }));
