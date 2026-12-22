// Installs the Python packages in Pyodide and returns the function that calls the API.
const PYDANTIC_CORE = "/app/pydantic_core/_pydantic_core.cpython-314-wasm32-emscripten.so";

export function startEngine(pyodide, packages, pydanticCore) {
  for (const [path, source] of Object.entries(packages)) {
    const file = `/app/${path}`;
    pyodide.FS.mkdirTree(file.slice(0, file.lastIndexOf("/")));
    pyodide.FS.writeFile(file, source);
  }
  pyodide.FS.writeFile(PYDANTIC_CORE, new Uint8Array(pydanticCore));
  pyodide.runPython('import sys; sys.path.insert(0, "/app")');
  return pyodide.pyimport("browser_bridge").call;
}
