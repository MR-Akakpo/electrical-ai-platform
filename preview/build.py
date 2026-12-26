"""Build the browser-only edition: the web interface plus the real API in WebAssembly.

Usage: python preview/build.py   (needs Node.js, pip and Chrome; output in preview/dist)

The result is a folder of static files. No server runs any calculation: the
visitor's browser does, with the same Python code as the API.
"""

import base64
import hashlib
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
CITIES = "elec_engine/data/sunshine/cities.json"
# Development tools and rare encodings that the engine never imports.
UNUSED_STDLIB = (
    "_pyrepl/", "unittest/", "pydoc_data/", "doctest.py", "pdb.py", "pydoc.py", "pickletools.py",
    "encodings/big5", "encodings/euc_", "encodings/gb", "encodings/hz", "encodings/iso2022",
    "encodings/johab", "encodings/shift_", "encodings/mac_", "encodings/koi8",
)  # fmt: skip


def read_archive(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist() if not name.endswith("/")}


def write_archive(path: Path, files: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)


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
    shutil.copy(PREVIEW / "node_modules" / "pyodide" / "pyodide.mjs", target)
    for file in (PREVIEW / "src").glob("*.*js"):
        if file.name == "sw.js":
            continue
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
        packages: dict[str, bytes] = {}
        for wheel in sorted(wheels.glob("*.whl")):
            packages |= read_archive(wheel)
        for source in (ROOT / "engine" / "src", ROOT / "api" / "src"):
            for file in sorted(source.rglob("*")):
                if file.is_file() and "__pycache__" not in file.parts:
                    packages[file.relative_to(source).as_posix()] = file.read_bytes()
        bridge = PREVIEW / "src" / "browser_bridge.py"
        packages[bridge.name] = bridge.read_bytes()

        # A quarter of the packages, and only the solar screen asks for it: sent apart.
        (wheels / "cities.json").write_bytes(packages.pop(CITIES))

        stdlib = read_archive(PREVIEW / "node_modules" / "pyodide" / "python_stdlib.zip")
        used = {name: data for name, data in stdlib.items() if not name.startswith(UNUSED_STDLIB)}
        write_archive(wheels / "packages.zip", packages)
        write_archive(wheels / "stdlib.zip", used)
        run("node", "bundle.mjs", folder, cwd=PREVIEW)


def write_offline() -> None:
    """The list of files that sw.js keeps for use without a connection."""
    digests = {
        f"./{file.relative_to(DIST).as_posix()}": hashlib.sha256(file.read_bytes()).digest()
        for file in sorted(DIST.rglob("*"))
        if file.is_file() and file.name != "staticwebapp.config.json"
    }
    files = {
        name: f"sha256-{base64.b64encode(digest).decode()}" for name, digest in digests.items()
    }
    version = hashlib.sha256(json.dumps(files).encode()).hexdigest()[:16]
    head = f'const VERSION = "{version}";\nconst FILES = {json.dumps(files)};\n'
    worker = (PREVIEW / "src" / "sw.js").read_text(encoding="utf-8")
    (DIST / "sw.js").write_text(head + worker, encoding="utf-8")


if __name__ == "__main__":
    build_web()
    build_engine()
    # The answers to what the page asks when it opens, so that it does not wait.
    run("node", "first-answers.mjs", cwd=PREVIEW)
    write_offline()
    size = sum(file.stat().st_size for file in DIST.rglob("*") if file.is_file())
    print(f"{DIST} ({size / 1e6:.1f} MB)")
