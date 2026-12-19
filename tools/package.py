"""Build both public ZIPs from a clean checkout. Set NUCLEAR_OPTION_DIR first."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "ColdWarNavalPack.csproj"
DIST = ROOT / "dist"
DLL = "ColdWarNavalPack.dll"
DOCUMENTS = ("README.md", "BUILD.md", "CHANGELOG.md", "RELEASE_NOTES.md",
             "docs/SHIP_SPEEDS.md", "docs/fleet.jpg")


def pack(path: Path, members: dict[str, Path]) -> None:
    temporary = path.with_suffix(".zip.tmp")
    with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED, compresslevel=7) as bundle:
        for name, file in sorted(members.items()):
            if file.is_symlink() or not file.resolve().is_relative_to(ROOT):
                raise ValueError(f"Unexpected input path {file}")
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            bundle.writestr(entry, file.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=7)
    with zipfile.ZipFile(temporary) as bundle:
        if sorted(bundle.namelist()) != sorted(members):
            raise ValueError("File list mismatch")
        for name, file in members.items():
            if bundle.read(name) != file.read_bytes():
                raise ValueError(f"Verification failed for {name}")
    temporary.replace(path)
    print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)


def main() -> None:
    if not os.environ.get("NUCLEAR_OPTION_DIR"):
        raise SystemExit("Set NUCLEAR_OPTION_DIR to the game directory before packaging.")
    version = ET.parse(PROJECT).findtext(".//Version")
    if not version or f'"{version}"' not in (ROOT / "src/Catalog.cs").read_text(encoding="utf-8"):
        raise SystemExit("Check project and BepInEx versions.")
    title = f"Cold_War_Naval_Pack_{version}_NO_0.35"
    documents = {name: ROOT / name for name in DOCUMENTS}
    sources = {**documents, PROJECT.name: PROJECT}
    for name in (".gitignore", ".gitattributes"):
        sources[name] = ROOT / name
    for folder, extensions in (("src", {".cs"}), ("tests", {".cs", ".py", ".sh"}),
                               ("tools", {".py", ".cs", ".csv"}), ("assets", {".png", ".wav", ".gz"})):
        for file in (ROOT / folder).rglob("*"):
            if not file.is_file() or "__pycache__" in file.parts:
                continue
            if file.suffix not in extensions:
                raise ValueError(f"Review unexpected file before publishing: {file}")
            sources[file.relative_to(ROOT).as_posix()] = file
    subprocess.run(["dotnet", "build", PROJECT.name, "-c", "Release", "--no-incremental"],
                   cwd=ROOT, check=True)
    plugin = ROOT / "bin/Release/netstandard2.1" / DLL
    installed = {f"BepInEx/plugins/ColdWarNavalPack/{DLL}": plugin, **documents}
    DIST.mkdir(exist_ok=True)
    pack(DIST / f"{title}.zip", installed)
    pack(DIST / f"{title}_Source.zip", sources)


if __name__ == "__main__":
    main()
