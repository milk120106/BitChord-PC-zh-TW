#!/usr/bin/env python3
"""Incremental AI translator for new/untranslated BitChord UI strings using GitHub Models."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

SKIP_SUBSTRINGS = (
    "shaka-player",
    "hls-",
    "analysis.worker",
    "karaoke.worker",
    "models.worker",
    "ort-wasm",
    "web-",
    "DebugPage",
)

UI_PROP_RE = re.compile(
    r'(?:title|label|detail|description|placeholder|children|"aria-label"):`([^`\n]{2,260})`'
)
INTERP_RE = re.compile(r"\$\{[^}]+\}")
CJK_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
URL_OR_PATH_RE = re.compile(r"^(?:https?://|\.{0,2}/|data:|#|[a-z0-9-]+/[a-z0-9-./]+$)")
CSS_CLASS_RE = re.compile(r"^(?:[a-z0-9:-]+\s+)*[a-z0-9:-]+(?:-\[[^\]]+\]|/[0-9]+)$")

# Common pure-technical or proper-noun strings to leave untouched
SKIP_EXACT = {
    "BitChord",
    "YouTube Music",
    "YouTube",
    "Spotify",
    "Discord",
    "Last.fm",
    "ListenBrainz",
    "Resonance",
    "Apple Music",
    "GitHub",
    "Podcast",
    "FLAC",
    "ALAC",
    "WAV",
    "PCM",
    "M4A",
    "Opus",
    "AAC",
    "WASAPI",
    "DAC",
    "ABC123",
}


def file_key_from_path(rel_path: str) -> str:
    if rel_path.startswith("renderer/assets/") and rel_path.endswith(".js"):
        name = rel_path.split("/")[-1][:-3]
        # Strip vite hash suffix: <Prefix>-<hash>
        parts = name.rsplit("-", 1)
        if len(parts) == 2 and len(parts[1]) >= 6:
            return parts[0]
        return name
    return rel_path


def looks_translatable_ui_text(text: str) -> bool:
    s = text.strip()
    if len(s) < 2:
        return False
    if s in SKIP_EXACT:
        return False
    if CJK_RE.search(s):
        return False
    if URL_OR_PATH_RE.match(s):
        return False
    if not any(c.isalpha() for c in s):
        return False
    # Skip strings that are purely ${expr} or CSS/identifiers
    without_interp = INTERP_RE.sub("", s).strip(" ·—-:,./()[]")
    if not without_interp or not any(c.isalpha() for c in without_interp):
        return False
    if " " not in without_interp and not (
        without_interp[0].isupper()
        and without_interp.isalpha()
        and len(without_interp) >= 3
    ):
        return False
    if CSS_CLASS_RE.match(s) and " " in s and all("-" in tok or ":" in tok for tok in s.split()):
        return False
    # Ignore obvious URLs / template code / SVG paths
    if any(tok in s for tok in ("=>", "className", "http://", "https://", "rgba(", "oklch(", "var(--")):
        return False
    return True


def collect_candidates(extracted_dir: Path, translations: dict) -> list[dict[str, str]]:
    """Apply existing rules in-memory and collect remaining English UI prop strings."""
    file_rules: dict[str, list[list[str]]] = translations.get("files", {})
    candidates: list[dict[str, str]] = []
    seen_pairs: set[tuple[str, str]] = set()

    assets_dir = extracted_dir / "renderer" / "assets"
    target_files: list[Path] = []
    if assets_dir.exists():
        target_files.extend(sorted(assets_dir.glob("*.js")))
    for extra in ("out/tray.html",):
        p = extracted_dir / extra
        if p.exists():
            target_files.append(p)

    for path in target_files:
        rel = path.relative_to(extracted_dir).as_posix()
        if any(s in rel for s in SKIP_SUBSTRINGS):
            continue
        key = file_key_from_path(rel)
        text = path.read_text(encoding="utf-8", errors="replace")

        # Apply existing rules for this key first so we only inspect untranslated leftovers
        for old, new in file_rules.get(key, []):
            if old in text:
                text = text.replace(old, new)

        # Skip huge index vendor prefix to avoid false positives in React internals
        scan_text = text[245000:] if key == "index" and len(text) > 250000 else text

        for m in UI_PROP_RE.finditer(scan_text):
            full = m.group(0)
            inner = m.group(1)
            if not looks_translatable_ui_text(inner):
                continue
            pair_id = (key, full)
            if pair_id in seen_pairs:
                continue
            # Also skip if exact full literal is already recorded as an `old` rule
            if any(r[0] == full for r in file_rules.get(key, [])):
                continue
            seen_pairs.add(pair_id)
            candidates.append({"key": key, "old": full, "inner": inner})

    return candidates


def call_github_models(
    batch: list[dict[str, str]],
    glossary: dict,
    token: str,
    model: str,
    endpoint: str,
) -> list[list[str]]:
    system_prompt = (
        "你是專業的軟體在地化工程師，負責將 BitChord 桌面音樂播放器的新增介面字串翻成台灣繁體中文。\n"
        f"風格規範：{glossary.get('style', '')}\n"
        f"專有名詞對照表：{json.dumps(glossary.get('terms', {}), ensure_ascii=False)}\n"
        f"保持原名的詞彙：{json.dumps(glossary.get('keep_unchanged', []), ensure_ascii=False)}\n\n"
        "嚴格規則：\n"
        "1. 輸入是 JSON 陣列，每項有 `old`（JS 屬性片段，例如 label:`Play`）。\n"
        "2. 輸出必須是純 JSON 物件：`{\"translations\": [{\"old\": \"...\", \"new\": \"...\"}]}`。\n"
        "3. `old` 必須原封不動複製；`new` 只能翻譯反引號內的英文文字。\n"
        "4. 必須完全保留前綴（例如 `label:`、`\"aria-label\":`、`children:`）、反引號 `` ` `` 以及所有 `${...}` 變數插值。\n"
        "5. 若某項是純技術名詞、品牌名或不應翻譯，請將它省略或保持原文。"
    )
    payload = {
        "model": model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": json.dumps(
                    [{"key": x["key"], "old": x["old"]} for x in batch],
                    ensure_ascii=False,
                ),
            },
        ],
    }

    endpoints = [endpoint]
    if endpoint == "https://models.github.ai/inference/chat/completions":
        endpoints.append("https://models.inference.ai.azure.com/chat/completions")

    last_err: Exception | None = None
    data = None
    status = 200
    for ep in endpoints:
        req = urllib.request.Request(
            ep,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "BitChord-PC-zh-TW-CI",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                status = getattr(resp, "status", 200)
                raw = resp.read().decode("utf-8", errors="replace").strip()
            if not raw:
                raise ValueError(f"Empty response body (HTTP {status}) from {ep}")
            data = json.loads(raw)
            break
        except Exception as exc:
            last_err = exc
            continue
    if data is None:
        raise last_err if last_err else RuntimeError("Unknown API failure")
    content = (data["choices"][0]["message"].get("content") or "").strip()
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.IGNORECASE | re.DOTALL).strip()
    if not content:
        raise ValueError(f"Empty message content in API response (HTTP {status})")
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in model content: {content[:200]!r}") from exc
    items = parsed.get("translations", [])
    return [[it["old"], it["new"]] for it in items if isinstance(it, dict) and "old" in it and "new" in it]


def validate_pair(old: str, new: str) -> bool:
    if old == new or not new:
        return False
    # Prefix before first backtick must be identical
    i_old = old.find("`")
    i_new = new.find("`")
    if i_old <= 0 or i_new != i_old or old[:i_old] != new[:i_new]:
        return False
    if not old.endswith("`") or not new.endswith("`"):
        return False
    # Inner backtick count must stay 0 (only outer two backticks)
    if new.count("`") != 2:
        return False
    # Preserve all ${...} template interpolations verbatim
    if sorted(INTERP_RE.findall(old)) != sorted(INTERP_RE.findall(new)):
        return False
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Incremental AI translator using GitHub Models")
    parser.add_argument("--extracted", type=Path, required=True, help="Extracted app.asar directory")
    parser.add_argument("--translations", type=Path, required=True, help="translations.json path")
    parser.add_argument("--glossary", type=Path, default=Path("glossary.json"), help="glossary.json path")
    parser.add_argument("--report", type=Path, default=None, help="Dry-run report.json path")
    parser.add_argument("--summary", type=Path, default=Path("ai_summary.md"), help="Markdown summary output path")
    parser.add_argument("--batch-size", type=int, default=30)
    parser.add_argument("--max-batches", type=int, default=6)
    parser.add_argument("--model", default=os.environ.get("AI_MODEL", "openai/gpt-4.1-mini"))
    parser.add_argument(
        "--endpoint",
        default=os.environ.get("AI_ENDPOINT", "https://models.github.ai/inference/chat/completions"),
    )
    args = parser.parse_args()

    translations = json.loads(args.translations.read_text(encoding="utf-8"))
    glossary = json.loads(args.glossary.read_text(encoding="utf-8")) if args.glossary.exists() else {}
    missed_count = 0
    if args.report and args.report.exists():
        report = json.loads(args.report.read_text(encoding="utf-8"))
        missed_count = len(report.get("missed_rules", []))

    candidates = collect_candidates(args.extracted, translations)
    print(f"Found {len(candidates)} candidate untranslated UI strings (missed rules: {missed_count}).")

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    added: list[tuple[str, str, str]] = []
    skipped_reason = ""

    if not candidates:
        skipped_reason = "未偵測到需要 AI 補翻的新增介面字串。"
    elif not token:
        skipped_reason = "未提供 GITHUB_TOKEN，略過 AI 增量翻譯。"
    else:
        max_items = args.batch_size * args.max_batches
        work_items = candidates[:max_items]
        by_key_old = {(c["key"], c["old"]) for c in work_items}
        old_to_keys: dict[str, list[str]] = {}
        for c in work_items:
            old_to_keys.setdefault(c["old"], []).append(c["key"])

        for start in range(0, len(work_items), args.batch_size):
            batch = work_items[start : start + args.batch_size]
            batch_olds = {b["old"] for b in batch}
            print(f"Calling GitHub Models ({args.model}) for batch {start // args.batch_size + 1} ({len(batch)} items)...")
            try:
                pairs = call_github_models(batch, glossary, token, args.model, args.endpoint)
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")[:300]
                print(f"[WARN] GitHub Models HTTP {exc.code}: {body}. Skipping remaining batches.")
                skipped_reason = f"GitHub Models API 回傳 HTTP {exc.code}，已保留現有翻譯繼續建置。"
                break
            except Exception as exc:
                print(f"[WARN] GitHub Models call failed: {exc}. Skipping remaining batches.")
                skipped_reason = f"AI 呼叫發生錯誤（{exc}），已保留現有翻譯繼續建置。"
                break

            files_dict: dict[str, list[list[str]]] = translations.setdefault("files", {})
            for old, new in pairs:
                if old not in batch_olds:
                    continue
                if not validate_pair(old, new):
                    print(f"  [REJECT] Invalid AI output: {old!r} -> {new!r}")
                    continue
                for k in old_to_keys.get(old, []):
                    if (k, old) not in by_key_old:
                        continue
                    rules = files_dict.setdefault(k, [])
                    if any(r[0] == old for r in rules):
                        continue
                    rules.append([old, new])
                    added.append((k, old, new))

        if added:
            args.translations.write_text(
                json.dumps(translations, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print(f"Added {len(added)} validated AI translations to {args.translations}.")

    lines = ["### AI 增量補翻摘要", ""]
    if added:
        lines.append(f"- 本次透過 `{args.model}` 新增 **{len(added)}** 條繁體中文譯文：")
        for k, old, new in added[:25]:
            lines.append(f"  - `[{k}]` `{old}` → `{new}`")
        if len(added) > 25:
            lines.append(f"  - ……其餘 {len(added) - 25} 條請見 `translations.json`。")
    else:
        lines.append(f"- {skipped_reason or '本次無新增譯文寫入。'}")
    if missed_count:
        lines.append(f"- 未命中的既有規則：**{missed_count}** 條（可能因官方改版調整文字，建議檢視）。")

    args.summary.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote summary to {args.summary}")


if __name__ == "__main__":
    main()
