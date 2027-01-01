#!/usr/bin/env python3
"""Package BitChord zh-TW lazy patch zip for GitHub Releases."""

from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
INCLUDE_FILES = [
    "patch_zh_tw.py",
    "translations.json",
    "apply_zh_tw.bat",
    "restore_en.bat",
    "README.txt",
]


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--"]
    tag = args[0] if args else "dev"
    if not TAG_RE.match(tag) or ".." in tag:
        raise ValueError(f"Invalid release tag for filename: {tag!r}")

    dist_dir = (ROOT / "dist").resolve()
    dist_dir.mkdir(parents=True, exist_ok=True)
    zip_path = (dist_dir / f"BitChord-zh-TW-patch-{tag}.zip").resolve()
    if not zip_path.is_relative_to(dist_dir):
        raise ValueError(f"Unsafe output path: {zip_path}")

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in INCLUDE_FILES:
            src = ROOT / rel
            if not src.exists():
                raise FileNotFoundError(f"Missing required patch file: {src}")
            zf.write(src, arcname=f"zh-tw-patch/{rel}")

    print(f"Created patch archive: {zip_path} ({zip_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
