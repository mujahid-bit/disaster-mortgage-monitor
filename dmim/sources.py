"""Download raw public source files and record what was fetched, when, and its checksum.

Raw files are cached in data/raw/. A manifest (data/raw/manifest.json) records the URL,
retrieval time, size and SHA-256 of each file so every release can be traced back to
exact inputs.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone

import requests

from .config import RAW, SOURCES

MANIFEST = RAW / "manifest.json"


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest():
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text())
    return {}


def fetch(key, force=False):
    """Download one source into data/raw/ unless already cached. Returns the local path."""
    src = SOURCES[key]
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / src["file"]
    if path.exists() and not force:
        return path
    print(f"Downloading {src['title']} ...", file=sys.stderr)
    tmp = path.with_suffix(path.suffix + ".part")
    with requests.get(src["url"], stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    tmp.replace(path)
    manifest = load_manifest()
    manifest[key] = {
        "title": src["title"],
        "url": src["url"],
        "landing": src["landing"],
        "file": src["file"],
        "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bytes": path.stat().st_size,
        "sha256": _sha256(path),
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2))
    return path


def fetch_all(force=False, only=None):
    for key in SOURCES:
        if only and key not in only:
            continue
        fetch(key, force=force)
