#!/usr/bin/env python3
"""Package BitChord zh-TW lazy patch zip for GitHub Releases."""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INCLUDE_FILES = [
    "patch_zh_tw.py",
    "translations.json",
    "apply_zh_tw.bat",
    "restore_en.bat",
    "README.txt",
]


def main() -> None:
    tag = sys.argv[1] if len(sys.argv) > 1 else "dev"
    dist_dir = ROOT / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    zip_path = dist_dir / f"BitChord-zh-TW-patch-{tag}.zip"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in INCLUDE_FILES:
            src = ROOT / rel
            if not src.exists():
                raise FileNotFoundError(f"Missing required patch file: {src}")
            zf.write(src, arcname=f"zh-tw-patch/{rel}")

    print(f"Created patch archive: {zip_path} ({zip_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
