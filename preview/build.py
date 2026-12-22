"""Build the browser-only edition: the web interface plus the real API in WebAssembly.

Usage: python preview/build.py   (needs Node.js and pip; output in preview/dist)

The result is a folder of static files. No server runs any calculation: the
visitor's browser does, with the same Python code as the API.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREVIEW = ROOT / "preview"
DIST = PREVIEW / "dist"
RUNTIME_FILES = [
    "pyodide.mjs",
    "pyodide.asm.mjs",
    "pyodide.asm.wasm",
    "pyodide-lock.json",
]
PYDANTIC_CORE = "pydantic_core/_pydantic_core.cpython-314-wasm32-emscripten.so"


def read_archive(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist() if not name.endswith("/")}


def write_json(path: Path, content: dict[str, str] | dict[str, int]) -> None:
    path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")


def run(*command: str, cwd: Path, **env: str) -> None:
    subprocess.run(command, cwd=cwd, env={**os.environ, **env}, check=True)


def build_web() -> None:
    web = ROOT / "web"
    run(
        "npx", "next", "build",
        cwd=web, ELEC_STATIC_EXPORT="1", NEXT_PUBLIC_API_URL="https://moteur.local",
    )  # fmt: skip
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(web / "out", DIST)
    # Relative addresses, so that the folder works under any path. The folder is
    # renamed because some hosts reserve names that start with an underscore.
    (DIST / "_next").rename(DIST / "app")
    for file in DIST.rglob("*"):
        if file.suffix in {".html", ".js", ".txt"}:
            text = file.read_text(encoding="utf-8")
            file.write_text(
                text.replace("/_next/", "./app/").replace("/icon.svg", "./icon.svg"),
                encoding="utf-8",
            )
    shutil.copy(PREVIEW / "src" / "staticwebapp.config.json", DIST)
    index = DIST / "index.html"
    html = index.read_text(encoding="utf-8")
    if html.count("<head>") != 1:
        sys.exit("index.html: <head> not found, cannot insert the engine")
    script = '<head><script src="./moteur/shim.js"></script>'
    index.write_text(html.replace("<head>", script), encoding="utf-8")


def build_engine() -> None:
    target = DIST / "moteur"
    target.mkdir()
    for name in RUNTIME_FILES:
        shutil.copy(PREVIEW / "node_modules" / "pyodide" / name, target / name)
    for file in (PREVIEW / "src").glob("*.*js"):
        shutil.copy(file, target / file.name)

    with tempfile.TemporaryDirectory() as folder:
        wheels = Path(folder)
        run(
            sys.executable, "-m", "pip", "download", "--quiet", "--no-deps",
            "--require-hashes", "--only-binary=:all:", "--python-version=3.14",
            "--implementation=cp", "--abi=cp314", "--abi=none",
            "--platform=pyemscripten_2026_0_wasm32", "--platform=any",
            "--dest", folder, "-r", str(PREVIEW / "requirements.txt"),
            cwd=ROOT,
        )  # fmt: skip
        packages: dict[str, str] = {}
        for wheel in sorted(wheels.glob("*.whl")):
            for name, content in read_archive(wheel).items():
                if name == PYDANTIC_CORE:
                    (target / "pydantic_core.wasm").write_bytes(content)
                else:
                    packages[name] = content.decode("utf-8")

    for source in (ROOT / "engine" / "src", ROOT / "api" / "src"):
        for file in sorted(source.rglob("*")):
            if file.is_file() and "__pycache__" not in file.parts:
                packages[file.relative_to(source).as_posix()] = file.read_text(encoding="utf-8")

    bridge = PREVIEW / "src" / "browser_bridge.py"
    packages[bridge.name] = bridge.read_text(encoding="utf-8")

    stdlib = read_archive(PREVIEW / "node_modules" / "pyodide" / "python_stdlib.zip")
    write_json(target / "stdlib.json", {name: data.decode() for name, data in stdlib.items()})
    write_json(target / "packages.json", packages)

    names = ["pyodide.asm.wasm", "stdlib.json", "packages.json", "pydantic_core.wasm"]
    write_json(target / "sizes.json", {name: (target / name).stat().st_size for name in names})


if __name__ == "__main__":
    build_web()
    build_engine()
    size = sum(file.stat().st_size for file in DIST.rglob("*") if file.is_file())
    print(f"{DIST} ({size / 1e6:.1f} MB)")
