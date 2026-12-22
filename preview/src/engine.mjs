// Installs the Python packages in Pyodide and returns the function that calls the API.
export function startEngine(pyodide, packages) {
  pyodide.unpackArchive(packages, "zip", { extractDir: "/app" });
  pyodide.runPython('import sys; sys.path.insert(0, "/app")');
  return pyodide.pyimport("browser_bridge").call;
}
