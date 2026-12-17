"""Assemble a release or preview from the freshly tested PyInstaller stage only."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "build/stage/foliosail-engine"
MANIFEST = json.loads((ROOT / "ui/package.json").read_text(encoding="utf-8"))
NAME, VERSION = MANIFEST["productName"], MANIFEST["version"]
REQUIRED = {
    f"{NAME}.exe",
    "foliosail-engine.exe",
    "README.md",
    "LICENSE",
    "CHANGELOG.md",
    "THIRD_PARTY.md",
    "assets/foliosail.svg",
    "assets/home.png",
    "docs/agent-api.md",
    "docs/building.md",
    "_internal/package.json",
    "_internal/base_library.zip",
}
LICENSE = re.compile(r"^(licen[cs]e|copying|notice|thirdpartynotices|gnu_affero)([._-]|$)", re.I)
MODEL_HASHES = ROOT / "third-party/pymupdf-layout-2.2.sha256"
MODEL_DIR = "_internal/pymupdf/layout/resources/onnx/"


def staged_files(stage):
    """Never archive a developer's dist directory or silently include extra top-level files."""
    entries = {}
    for path in sorted(stage.rglob("*")):
        name = path.relative_to(stage).as_posix()
        if (
            path.is_symlink()
            or path.is_junction()
            or not path.resolve().is_relative_to(stage.resolve())
        ):
            raise ValueError(f"Unexpected link: {name}")
        if path.is_dir():
            continue
        if name not in REQUIRED and not name.startswith("_internal/"):
            raise ValueError(f"Unexpected staged file: {name}")
        if (
            path.name.lower()
            in {"agents.md", "auth.json", "credentials.json", "translations.json", "document.json"}
            or path.name.lower().startswith(".env")
            or path.suffix.lower()
            in {".pdf", ".mobi", ".docx", ".pem", ".key", ".pfx", ".p12", ".log"}
            or any(
                part.lower().endswith(".foliosail")
                or part.lower()
                in {".git", ".ssh", ".aws", ".codex", ".agents", "projects", "exports"}
                for part in path.relative_to(stage).parts
            )
            or path.name.lower() in {".npmrc", ".pypirc", "id_rsa", "id_ed25519"}
        ):
            raise ValueError(f"Private file in stage: {name}")
        entries[name] = path
    missing = REQUIRED.difference(entries)
    if missing:
        raise ValueError(f"Missing required files: {sorted(missing)}")
    if json.loads(entries["_internal/package.json"].read_text(encoding="utf-8")) != MANIFEST:
        raise ValueError("Engine manifest is stale")
    if entries["LICENSE"].read_bytes() != (ROOT / "LICENSE").read_bytes():
        raise ValueError("Application license is stale")
    return entries


def verify_models(entries, manifest):
    expected = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        expected[MODEL_DIR + name] = digest
    actual = {}
    for name, path in entries.items():
        if name.lower().endswith(".onnx"):
            with path.open("rb") as handle:
                actual[name] = hashlib.file_digest(handle, "sha256").hexdigest()
    if not expected or expected != actual:
        raise ValueError("ONNX model files differ from the reviewed upstream release")


def go(*args):
    return subprocess.check_output(["go", *args], text=True, encoding="utf-8", cwd=ROOT).strip()


def notices(exe):
    """Record actual Go modules, UI runtime packages and the complete locked Python environment."""
    result = {}
    packages = []

    def add(kind, package, version, paths, *, metadata_only=False):
        key = re.sub(r"[^a-zA-Z0-9._-]+", "-", package).strip("-")
        files = []
        for i, path in enumerate(sorted(set(paths)), 1):
            if not path.is_file() or path.is_symlink():
                continue
            entry = f"licenses/{kind}/{key}/{i}-{path.name}"
            result[entry] = path
            files.append(entry)
        packages.append(
            dict(
                kind=kind,
                package=package,
                version=version,
                files=files,
                metadata_only=metadata_only,
                review_missing_text=not files and not metadata_only,
            )
        )

    add("runtime", "CPython", sys.version.split()[0], Path(sys.base_prefix).glob("LICENSE*"))
    for pin in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        if not pin.strip() or pin.startswith("#"):
            continue
        package, version = pin.split("==")
        dist = metadata.distribution(package)
        if dist.version != version:
            raise ValueError(f"Unexpected installed version for {package}")
        installed = dist.files or []
        texts = [
            Path(dist.locate_file(file))
            for file in installed
            if LICENSE.match(file.name)
            and ".." not in file.parts
            and file.suffix.lower() not in {".py", ".pyc"}
        ]
        # Match supplemental upstream licenses to the exact pinned version.
        extra = ROOT / "third-party" / f"{package}-{version}.txt"
        if extra.is_file():
            texts.append(extra)
        if package == "pymupdf":
            texts.append(ROOT / "third-party/GPL-3.0-only.txt")
        only_metadata = bool(installed) and all(
            file.parts[0].endswith(".dist-info") for file in installed
        )
        add("python", package, version, texts, metadata_only=only_metadata)

    for pkg in [
        "vue",
        "lucide-vue-next",
        "@vue/runtime-core",
        "@vue/runtime-dom",
        "@vue/reactivity",
        "@vue/shared",
    ]:
        directory = ROOT / "ui/node_modules" / pkg
        version = json.loads((directory / "package.json").read_text(encoding="utf-8"))["version"]
        add("npm", pkg, version, directory.glob("LICENSE*"))

    info = go("version", "-m", str(exe)).splitlines()
    add("runtime", "Go", info[0].split()[-1], [Path(go("env", "GOROOT")) / "LICENSE"])
    cache = Path(go("env", "GOMODCACHE"))
    for line in info:
        fields = line.split()
        if fields[:1] != ["dep"]:
            continue
        module, version = fields[1:3]
        escaped = re.sub("[A-Z]", lambda m: "!" + m[0].lower(), module)
        directory = cache / f"{escaped}@{version}"
        add("go", module, version, (p for p in directory.iterdir() if LICENSE.match(p.name)))

    missing = [p["package"] for p in packages if p["review_missing_text"]]
    if missing:
        raise ValueError(f"Missing license texts: {missing}")
    print(f"Collected notices for {len(packages)} entries")
    return result, json.dumps(packages, ensure_ascii=False, indent=2).encode("utf-8")


def build(*, release=False):
    if not re.fullmatch(r"[\w][\w -]{0,47}", NAME) or not re.fullmatch(r"\d+\.\d+\.\d+", VERSION):
        raise ValueError("Check productName and version in ui/package.json")
    entries = staged_files(STAGE)
    verify_models(entries, MODEL_HASHES)
    entries["licenses/" + MODEL_HASHES.name] = MODEL_HASHES
    texts, index = notices(entries[f"{NAME}.exe"])
    entries.update(texts)
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    suffix = "" if release else "-preview"
    dest = out / f"{NAME}-{VERSION}{suffix}-windows-x64.zip"
    checksum = dest.with_suffix(".zip.sha256")
    with tempfile.TemporaryDirectory(dir=out) as folder:
        tmp = Path(folder) / dest.name
        with zipfile.ZipFile(tmp, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=4) as z:
            for name, file in entries.items():
                z.write(file, f"{NAME}/{name}")
            z.writestr(f"{NAME}/licenses/index.json", index)
        with zipfile.ZipFile(tmp) as z:
            names = z.namelist()
            if z.testzip() is not None or len(set(n.lower() for n in names)) != len(entries) + 1:
                raise ValueError("Archive integrity check failed")
        with tmp.open("rb") as handle:
            digest = hashlib.file_digest(handle, "sha256").hexdigest()
        sidecar = Path(folder) / checksum.name
        sidecar.write_text(f"{digest}  {dest.name}\n", encoding="utf-8", newline="\n")
        os.replace(tmp, dest)
        os.replace(sidecar, checksum)
    print(f"Verified {dest.name}  {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true", help="Use the stable release filename")
    build(release=parser.parse_args().release)
