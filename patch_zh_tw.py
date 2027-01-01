#!/usr/bin/env python3
"""BitChord Desktop Traditional Chinese (zh-TW) Patcher & ASAR Tool (Cross-Platform)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

DEFAULT_APP_DIR = Path(r"D:\BitChord")
DEFAULT_ASAR_PATH = DEFAULT_APP_DIR / "resources" / "app.asar"
DEFAULT_EXE_PATH = DEFAULT_APP_DIR / "BitChord.exe"
PATCH_DIR = Path(__file__).resolve().parent
DEFAULT_TRANSLATIONS_PATH = PATCH_DIR / "translations.json"

BLOCK_SIZE = 4194304  # 4 MiB


def compute_integrity(data: bytes) -> dict[str, Any]:
    file_hash = hashlib.sha256(data).hexdigest()
    blocks: list[str] = []
    if len(data) == 0:
        blocks.append(hashlib.sha256(b"").hexdigest())
    else:
        for i in range(0, len(data), BLOCK_SIZE):
            blocks.append(hashlib.sha256(data[i : i + BLOCK_SIZE]).hexdigest())
    return {
        "algorithm": "SHA256",
        "hash": file_hash,
        "blockSize": BLOCK_SIZE,
        "blocks": blocks,
    }


def read_asar(asar_path: Path) -> tuple[dict[str, Any], dict[str, bytes]]:
    """Read ASAR header and all packed file contents into memory."""
    with asar_path.open("rb") as f:
        h0, h1, h2, h3 = struct.unpack("<4I", f.read(16))
        if h0 != 4:
            raise ValueError(f"Unexpected ASAR header pickle size: {h0}")
        header = json.loads(f.read(h3).decode("utf-8"))
        base_offset = 8 + h1

        contents: dict[str, bytes] = {}

        def walk(node: dict[str, Any], prefix: str = "") -> None:
            for name, info in node.get("files", {}).items():
                rel = f"{prefix}/{name}" if prefix else name
                if "files" in info:
                    walk(info, rel)
                elif not info.get("unpacked"):
                    offset = int(info["offset"])
                    size = int(info["size"])
                    f.seek(base_offset + offset)
                    contents[rel] = f.read(size)

        walk(header)
    return header, contents


def write_asar(asar_path: Path, orig_header: dict[str, Any], contents: dict[str, bytes]) -> None:
    """Pack header and file contents into an Electron-compatible ASAR archive."""
    new_header: dict[str, Any] = {"files": {}}
    packed_chunks: list[bytes] = []
    current_offset = 0

    def rebuild(src_node: dict[str, Any], dst_node: dict[str, Any], prefix: str = "") -> None:
        nonlocal current_offset
        dst_files: dict[str, Any] = {}
        for name in sorted(src_node.get("files", {}).keys()):
            info = src_node["files"][name]
            rel = f"{prefix}/{name}" if prefix else name
            if "files" in info:
                child: dict[str, Any] = {"files": {}}
                rebuild(info, child, rel)
                dst_files[name] = child
            elif info.get("unpacked"):
                dst_files[name] = dict(info)
            else:
                data = contents[rel]
                entry: dict[str, Any] = {
                    "size": len(data),
                    "offset": str(current_offset),
                    "integrity": compute_integrity(data),
                }
                if info.get("executable"):
                    entry["executable"] = True
                dst_files[name] = entry
                packed_chunks.append(data)
                current_offset += len(data)
        dst_node["files"] = dst_files

    rebuild(orig_header, new_header)

    header_bytes = json.dumps(new_header, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    pad = (4 - (len(header_bytes) % 4)) % 4
    h3 = len(header_bytes)
    h2 = h3 + pad + 4
    h1 = h2 + 4
    h0 = 4

    asar_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = asar_path.with_suffix(".asar.tmp")
    with tmp_path.open("wb") as f:
        f.write(struct.pack("<4I", h0, h1, h2, h3))
        f.write(header_bytes)
        if pad:
            f.write(b"\x00" * pad)
        for chunk in packed_chunks:
            f.write(chunk)
    os.replace(tmp_path, asar_path)


def match_file_key(key: str, all_paths: list[str]) -> list[str]:
    if "/" in key:
        return [p for p in all_paths if p == key]
    if key.endswith(".css"):
        stem = key[:-4]
        prefix = f"renderer/assets/{stem}-"
        return [p for p in all_paths if p.startswith(prefix) and p.endswith(".css")]
    prefix = f"renderer/assets/{key}-"
    return [p for p in all_paths if p.startswith(prefix) and p.endswith(".js")]


def _find_js_checker(asar_path: Path | None) -> tuple[list[str], dict[str, str], str]:
    """Return (cmd_prefix, env, description) for JS syntax verification."""
    node = shutil.which("node")
    if node:
        return [node, "--check"], os.environ.copy(), f"node ({node})"

    candidates: list[Path] = []
    if asar_path is not None:
        # <AppDir>/resources/app.asar -> <AppDir>/BitChord.exe
        candidates.append(asar_path.resolve().parent.parent / "BitChord.exe")
    candidates.append(DEFAULT_EXE_PATH)

    for exe in candidates:
        if exe.exists():
            env = os.environ.copy()
            env["ELECTRON_RUN_AS_NODE"] = "1"
            return [str(exe), "--check"], env, f"electron-node ({exe})"

    raise FileNotFoundError(
        "No JS syntax checker found. Install Node.js or ensure BitChord.exe exists."
    )


def verify_js_syntax(modified_files: dict[str, bytes], asar_path: Path | None = None) -> list[str]:
    """Verify JS/CJS syntax using system node or BitChord.exe with ELECTRON_RUN_AS_NODE=1."""
    errors: list[str] = []
    js_files = {k: v for k, v in modified_files.items() if k.endswith((".js", ".cjs"))}
    if not js_files:
        return errors

    cmd_prefix, env, desc = _find_js_checker(asar_path)
    print(f"Syntax checker : {desc}")

    with tempfile.TemporaryDirectory(prefix="bitchord_chk_") as tmpdir:
        tmp = Path(tmpdir)
        esm_dir = tmp / "esm"
        cjs_dir = tmp / "cjs"
        esm_dir.mkdir()
        cjs_dir.mkdir()
        (esm_dir / "package.json").write_text('{"type":"module"}', encoding="utf-8")
        (cjs_dir / "package.json").write_text('{"type":"commonjs"}', encoding="utf-8")

        for rel, data in js_files.items():
            target = (cjs_dir if rel.endswith(".cjs") else esm_dir) / rel.replace("/", "_")
            target.write_bytes(data)
            res = subprocess.run(
                [*cmd_prefix, "--", str(target.resolve())],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if res.returncode != 0:
                errors.append(f"{rel}: {res.stderr.strip() or res.stdout.strip()}")

    return errors


def is_bitchord_running() -> bool:
    if os.name != "nt":
        return False
    res = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "Get-Process -Name 'BitChord' -ErrorAction SilentlyContinue | Measure-Object | Select-Object -ExpandProperty Count",
        ],
        capture_output=True,
        text=True,
    )
    try:
        return int(res.stdout.strip() or "0") > 0
    except ValueError:
        return False


def kill_bitchord() -> None:
    if os.name != "nt":
        return
    subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "Stop-Process -Name 'BitChord' -Force -ErrorAction SilentlyContinue",
        ],
        capture_output=True,
        text=True,
    )
    for _ in range(20):
        if not is_bitchord_running():
            return
        time.sleep(0.25)


def cmd_extract(dest: Path, asar_path: Path | None) -> None:
    if asar_path is None:
        bak = DEFAULT_ASAR_PATH.with_suffix(".asar.bak")
        src = bak if bak.exists() else DEFAULT_ASAR_PATH
    else:
        src = asar_path
    if not src.exists():
        print(f"[ERROR] ASAR not found: {src}", file=sys.stderr)
        sys.exit(1)
    print(f"Extracting from: {src}")
    _, contents = read_asar(src)
    dest_root = dest.resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    for rel, data in contents.items():
        rel_path = Path(rel)
        if rel_path.is_absolute() or ".." in rel_path.parts:
            raise ValueError(f"Unsafe ASAR entry path (Zip-Slip blocked): {rel!r}")
        out = (dest_root / rel_path).resolve()
        if not out.is_relative_to(dest_root):
            raise ValueError(f"ASAR entry escapes destination directory: {rel!r}")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    print(f"Extracted {len(contents)} files to {dest}")


def cmd_restore(asar_path: Path, kill: bool) -> None:
    bak_path = asar_path.with_suffix(".asar.bak")
    if not bak_path.exists():
        print(f"[ERROR] Backup not found: {bak_path}", file=sys.stderr)
        sys.exit(1)
    if is_bitchord_running():
        if kill:
            print("Stopping running BitChord processes...")
            kill_bitchord()
        else:
            print("[ERROR] BitChord is currently running. Close it or pass --kill.", file=sys.stderr)
            sys.exit(1)
    shutil.copy2(bak_path, asar_path)
    print(f"Restored original app.asar from {bak_path}")


def cmd_apply(
    asar_path: Path | None,
    out_path: Path | None,
    translations_path: Path,
    report_path: Path | None,
    dry_run: bool,
    kill: bool,
) -> None:
    if not translations_path.exists():
        print(f"[ERROR] translations.json not found: {translations_path}", file=sys.stderr)
        sys.exit(1)

    in_place = out_path is None
    if asar_path is None:
        target_asar = DEFAULT_ASAR_PATH
        bak_path = target_asar.with_suffix(".asar.bak")
        if not bak_path.exists():
            if dry_run or not in_place:
                source_asar = target_asar
            else:
                print(f"Creating backup: {bak_path}")
                shutil.copy2(target_asar, bak_path)
                source_asar = bak_path
        else:
            source_asar = bak_path
        final_out = target_asar if in_place else out_path
    else:
        source_asar = asar_path
        if in_place:
            bak_path = source_asar.with_suffix(".asar.bak")
            if source_asar.suffix != ".bak" and not bak_path.exists() and not dry_run:
                print(f"Creating backup: {bak_path}")
                shutil.copy2(source_asar, bak_path)
                source_asar = bak_path
            elif source_asar.suffix != ".bak" and bak_path.exists():
                source_asar = bak_path
            final_out = asar_path
        else:
            final_out = out_path

    if not source_asar.exists():
        print(f"[ERROR] Source ASAR not found: {source_asar}", file=sys.stderr)
        sys.exit(1)

    print(f"Reading source ASAR: {source_asar}")
    header, contents = read_asar(source_asar)
    all_paths = list(contents.keys())

    translations = json.loads(translations_path.read_text(encoding="utf-8"))
    file_rules: dict[str, list[list[str]]] = translations.get("files", {})

    modified: dict[str, bytes] = {}
    total_rules = 0
    total_hits = 0
    missed_rules: list[dict[str, str]] = []
    unmatched_keys: list[str] = []

    for key, pairs in file_rules.items():
        targets = match_file_key(key, all_paths)
        if not targets:
            unmatched_keys.append(key)
            continue
        for rel in targets:
            text = contents[rel].decode("utf-8")
            changed = False
            for pair in pairs:
                old, new = pair[0], pair[1]
                total_rules += 1
                cnt = text.count(old)
                if cnt == 0:
                    missed_rules.append({"key": key, "file": rel, "old": old})
                else:
                    text = text.replace(old, new)
                    total_hits += cnt
                    changed = True
            if changed:
                contents[rel] = text.encode("utf-8")
                modified[rel] = contents[rel]

    # Set <html lang="zh-Hant"> in renderer/index.html
    if "renderer/index.html" in contents:
        html_txt = contents["renderer/index.html"].decode("utf-8")
        if '<html lang="en">' in html_txt:
            html_txt = html_txt.replace('<html lang="en">', '<html lang="zh-Hant">', 1)
            contents["renderer/index.html"] = html_txt.encode("utf-8")
            modified["renderer/index.html"] = contents["renderer/index.html"]

    # Add Traditional Chinese font fallback in CSS
    for rel in all_paths:
        if rel.startswith("renderer/assets/index-") and rel.endswith(".css"):
            css_txt = contents[rel].decode("utf-8")
            target_font = '"Segoe UI"'
            replacement_font = '"Segoe UI", "Microsoft JhengHei", "PingFang TC", "Noto Sans TC"'
            if target_font in css_txt and "Microsoft JhengHei" not in css_txt:
                css_txt = css_txt.replace(target_font, replacement_font)
                contents[rel] = css_txt.encode("utf-8")
                modified[rel] = contents[rel]

    print(f"Modified files : {len(modified)}")
    print(f"Total rules    : {total_rules}")
    print(f"Total hits     : {total_hits}")

    if unmatched_keys:
        print(f"[WARN] Unmatched file keys ({len(unmatched_keys)}): {unmatched_keys}")
    if missed_rules:
        print(f"[WARN] Missed rules ({len(missed_rules)}):")
        for item in missed_rules[:30]:
            old = item["old"]
            preview = old if len(old) <= 80 else old[:77] + "..."
            print(f"  - [{item['key']}] {preview!r}")
        if len(missed_rules) > 30:
            print(f"  ... and {len(missed_rules) - 30} more")

    print("Running V8 syntax check on modified JS/CJS files...")
    syntax_errors = verify_js_syntax(modified, asar_path=final_out or source_asar)
    if syntax_errors:
        print("[ERROR] Syntax check failed:", file=sys.stderr)
        for err in syntax_errors:
            print(f"  {err}", file=sys.stderr)
        sys.exit(2)
    js_checked = sum(1 for k in modified if k.endswith((".js", ".cjs")))
    print(f"Syntax check passed ({js_checked} JS/CJS files).")

    if report_path is not None:
        report_data = {
            "source_asar": str(source_asar),
            "modified_files": len(modified),
            "js_checked": js_checked,
            "total_rules": total_rules,
            "total_hits": total_hits,
            "unmatched_keys": unmatched_keys,
            "missed_rules": missed_rules,
            "syntax_passed": True,
        }
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            json.dumps(report_data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"Wrote report to: {report_path}")

    if dry_run:
        with tempfile.TemporaryDirectory(prefix="bitchord_asar_") as tmpdir:
            test_asar = Path(tmpdir) / "test.asar"
            write_asar(test_asar, header, contents)
            _, re_contents = read_asar(test_asar)
            assert len(re_contents) == len(contents)
            print(
                f"[DRY-RUN] Verified ASAR packing ({test_asar.stat().st_size:,} bytes). No changes written."
            )
        return

    assert final_out is not None
    if in_place and is_bitchord_running():
        if kill:
            print("Stopping running BitChord processes...")
            kill_bitchord()
        else:
            print("[ERROR] BitChord is currently running. Close it or pass --kill.", file=sys.stderr)
            sys.exit(1)

    write_asar(final_out, header, contents)
    print(f"Successfully wrote patched app.asar to {final_out} ({final_out.stat().st_size:,} bytes).")


def main() -> None:
    parser = argparse.ArgumentParser(description="BitChord zh-TW Patcher (Cross-Platform)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ext = sub.add_parser("extract", help="Extract app.asar to directory")
    p_ext.add_argument("dest", type=Path)
    p_ext.add_argument("--asar", type=Path, default=None, help="Input app.asar path")

    p_app = sub.add_parser("apply", help="Apply zh-TW translations")
    p_app.add_argument("--asar", type=Path, default=None, help="Input app.asar path")
    p_app.add_argument("--out", type=Path, default=None, help="Output app.asar path (does not modify input)")
    p_app.add_argument(
        "--translations",
        type=Path,
        default=DEFAULT_TRANSLATIONS_PATH,
        help="Path to translations.json",
    )
    p_app.add_argument("--report", type=Path, default=None, help="Output JSON report path")
    p_app.add_argument("--dry-run", action="store_true", help="Verify rules and syntax without writing output")
    p_app.add_argument("--kill", action="store_true", help="Stop running BitChord processes before writing (Windows)")

    p_res = sub.add_parser("restore", help="Restore original app.asar from backup")
    p_res.add_argument("--asar", type=Path, default=DEFAULT_ASAR_PATH, help="Target app.asar path")
    p_res.add_argument("--kill", action="store_true", help="Stop running BitChord processes before restoring (Windows)")

    args = parser.parse_args()
    if args.cmd == "extract":
        cmd_extract(args.dest, args.asar)
    elif args.cmd == "apply":
        cmd_apply(
            asar_path=args.asar,
            out_path=args.out,
            translations_path=args.translations,
            report_path=args.report,
            dry_run=args.dry_run,
            kill=args.kill,
        )
    elif args.cmd == "restore":
        cmd_restore(asar_path=args.asar, kill=args.kill)


if __name__ == "__main__":
    main()
