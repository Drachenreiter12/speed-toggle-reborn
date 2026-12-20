#!/usr/bin/env python3
"""Publish or upload a new release to the Factorio Mod Portal via API v2."""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOD_PORTAL_URL = "https://mods.factorio.com"


def load_info() -> dict:
    with (ROOT / "info.json").open("r", encoding="utf-8") as f:
        return json.load(f)


def post_form(url: str, headers: dict, fields: dict) -> dict:
    encoded = urllib.parse.urlencode(fields).encode("utf-8")
    req = urllib.request.Request(url, data=encoded, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} from {url}: {body}") from e


def post_multipart(url: str, fields: dict, file_field: str, file_path: Path) -> dict:
    boundary = f"----FactorioModUpload{uuid.uuid4().hex}"
    parts = []

    for key, val in fields.items():
        if val is None:
            continue
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{key}"\r\n\r\n'
            f"{val}\r\n".encode("utf-8")
        )

    file_bytes = file_path.read_bytes()
    parts.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'
        f"Content-Type: application/zip\r\n\r\n".encode("utf-8")
        + file_bytes
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)

    headers = {
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "Content-Length": str(len(body)),
    }
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body_err = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} from {url}: {body_err}") from e


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload mod to Factorio Mod Portal.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--publish", action="store_true", help="Publish a brand-new mod (first release).")
    mode.add_argument("--release", action="store_true", help="Upload a new release to an existing mod.")
    parser.add_argument("--zip", dest="zip_path", help="Path to mod .zip (default: dist/<name>_<version>.zip)")
    parser.add_argument("--category", default="tweaks", help="Mod portal category (for --publish, default: tweaks)")
    parser.add_argument("--license", default="default_gnugplv3", help="License ID (for --publish, default: default_gnugplv3)")
    parser.add_argument("--source-url", default="https://github.com/Drachenreiter12/speed-toggle-reborn", help="Source repository URL (for --publish)")
    args = parser.parse_args()

    api_key = os.environ.get("FACTORIO_API_KEY")
    if not api_key:
        print("Error: FACTORIO_API_KEY environment variable is not set.", file=sys.stderr)
        print("Generate a Mod Portal API key at https://factorio.com/profile", file=sys.stderr)
        sys.exit(1)

    info = load_info()
    mod_name = info["name"]
    version = info["version"]
    zip_path = Path(args.zip_path) if args.zip_path else ROOT / "dist" / f"{mod_name}_{version}.zip"
    if not zip_path.exists():
        print(f"Error: zip not found at {zip_path}. Run `python tools/build.py` first.", file=sys.stderr)
        sys.exit(1)

    headers = {"Authorization": f"Bearer {api_key}"}

    if args.publish:
        init_url = f"{MOD_PORTAL_URL}/api/v2/mods/init_publish"
    else:
        init_url = f"{MOD_PORTAL_URL}/api/v2/mods/releases/init_upload"

    print(f"Initializing upload for {mod_name} v{version}...")
    init_resp = post_form(init_url, headers, {"mod": mod_name})
    upload_url = init_resp.get("upload_url")
    if not upload_url:
        raise RuntimeError(f"Unexpected response from {init_url}: {init_resp}")

    extra_fields = {}
    if args.publish:
        readme_path = ROOT / "README.md"
        extra_fields = {
            "category": args.category,
            "license": args.license,
            "source_url": args.source_url or None,
            "description": readme_path.read_text(encoding="utf-8") if readme_path.exists() else info.get("description"),
        }

    print(f"Uploading {zip_path.name}...")
    result = post_multipart(upload_url, extra_fields, "file", zip_path)
    if result.get("success"):
        print(f"Success! Mod page: {MOD_PORTAL_URL}/mod/{mod_name}")
    else:
        raise RuntimeError(f"Upload failed: {result}")


if __name__ == "__main__":
    main()
