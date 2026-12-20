#!/usr/bin/env python3
"""Package speed-toggle-reborn into a Factorio Mod Portal zip archive."""

import argparse
import json
import os
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

INCLUDE_FILES = [
    "info.json",
    "data.lua",
    "settings.lua",
    "control.lua",
    "changelog.txt",
    "LICENSE",
    "README.md",
    "thumbnail.png",
]

INCLUDE_DIRS = [
    "scripts",
    "locale",
]


def load_info() -> dict:
    with (ROOT / "info.json").open("r", encoding="utf-8") as f:
        return json.load(f)


def build_zip(output_dir: Path) -> Path:
    info = load_info()
    mod_name = info["name"]
    version = info["version"]
    folder_name = f"{mod_name}_{version}"
    output_dir.mkdir(parents=True, exist_ok=True)
    zip_path = output_dir / f"{folder_name}.zip"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in INCLUDE_FILES:
            src = ROOT / rel
            if not src.exists():
                raise FileNotFoundError(f"Required mod file missing: {src}")
            zf.write(src, arcname=f"{folder_name}/{rel}")

        for rel_dir in INCLUDE_DIRS:
            dir_path = ROOT / rel_dir
            if not dir_path.exists():
                raise FileNotFoundError(f"Required mod directory missing: {dir_path}")
            for file_path in sorted(dir_path.rglob("*")):
                if file_path.is_file():
                    rel_posix = file_path.relative_to(ROOT).as_posix()
                    zf.write(file_path, arcname=f"{folder_name}/{rel_posix}")

    return zip_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Factorio mod zip package.")
    parser.add_argument("--out", default=str(ROOT / "dist"), help="Output directory (default: dist/)")
    parser.add_argument("--install", action="store_true", help="Also copy the built zip into %APPDATA%/Factorio/mods")
    args = parser.parse_args()

    zip_path = build_zip(Path(args.out))
    print(f"Built: {zip_path} ({zip_path.stat().st_size} bytes)")

    if args.install:
        appdata = os.environ.get("APPDATA")
        if not appdata:
            raise RuntimeError("APPDATA environment variable not set.")
        mods_dir = Path(appdata) / "Factorio" / "mods"
        mods_dir.mkdir(parents=True, exist_ok=True)
        dest = mods_dir / zip_path.name
        shutil.copy2(zip_path, dest)
        print(f"Installed to: {dest}")


if __name__ == "__main__":
    main()
