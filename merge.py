#!/usr/bin/env python3
"""Merge upstream Shadowrocket config with custom [General] overrides and [Rule] entries."""

from __future__ import annotations

import argparse
import os
import sys
import urllib.request
from pathlib import Path

UPSTREAM_URL = (
    "https://johnshall.github.io/Shadowrocket-ADBlock-Rules-Forever/"
    "sr_top500_banlist_ad.conf"
)
OUTPUT_NAME = "samshadowrocket.conf"


def parse_custom_general(path: Path) -> list[tuple[str, str]]:
    """Read key = value pairs from custom_general.conf, preserving order."""
    entries: list[tuple[str, str]] = []
    if not path.exists():
        return entries
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        entries.append((key.strip(), f"{key.strip()} = {value.strip()}"))
    return entries


def parse_custom_rules(path: Path) -> list[str]:
    """Read non-empty, non-comment rule lines from custom_rules.txt."""
    if not path.exists():
        return []
    rules: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        rules.append(line)
    return rules


def fetch_upstream(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Shadowrocket-Config-Sync/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read().decode("utf-8")
    if "[General]" not in data or "[Rule]" not in data:
        raise ValueError("Downloaded upstream config is missing [General] or [Rule] section.")
    return data


def merge_config(
    upstream_text: str,
    general_overrides: list[tuple[str, str]],
    custom_rules: list[str],
    update_url: str | None = None,
) -> str:
    overrides = list(general_overrides)
    if update_url:
        overrides = [(k, v) for k, v in overrides if k.lower() != "update-url"]
        overrides.append(("update-url", f"update-url = {update_url}"))

    override_map = {k.lower(): v for k, v in overrides}
    override_order = [k.lower() for k, _ in overrides]
    seen_keys: set[str] = set()

    out_lines: list[str] = []
    section: str | None = None
    rules_inserted = False
    header_done = False

    for raw in upstream_text.splitlines():
        line = raw.rstrip("\r")
        stripped = line.strip()

        if stripped.startswith("[") and stripped.endswith("]"):
            if section == "general":
                for key in override_order:
                    if key not in seen_keys:
                        out_lines.append(override_map[key])
                out_lines.append("")

            section = stripped[1:-1].strip().lower()
            out_lines.append(line)

            if section == "rule" and not rules_inserted and custom_rules:
                out_lines.append("# === Custom Rules (auto-prepended) ===")
                out_lines.extend(custom_rules)
                out_lines.append("# === Upstream Rules ===")
                rules_inserted = True
            continue

        if not header_done and section is None:
            if stripped.startswith("#"):
                out_lines.append(line)
                continue
            out_lines.append(f"# Auto-merged with custom overrides from {UPSTREAM_URL}")
            out_lines.append(line)
            header_done = True
            continue

        if section == "general" and "=" in stripped and not stripped.startswith("#"):
            key = stripped.split("=", 1)[0].strip().lower()
            if key in override_map:
                if key not in seen_keys:
                    out_lines.append(override_map[key])
                    seen_keys.add(key)
                continue

        out_lines.append(line)

    if section == "general":
        for key in override_order:
            if key not in seen_keys:
                out_lines.append(override_map[key])

    if not rules_inserted:
        raise ValueError("Failed to insert custom rules: [Rule] section not found.")

    return "\n".join(out_lines) + "\n"


def resolve_update_url(explicit_url: str | None) -> str | None:
    if explicit_url:
        return explicit_url
    repo = os.environ.get("GITHUB_REPOSITORY")
    ref = os.environ.get("GITHUB_REF_NAME", "main")
    if repo:
        return f"https://raw.githubusercontent.com/{repo}/{ref}/{OUTPUT_NAME}"
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Read upstream config from a local file.")
    parser.add_argument("--upstream-url", default=UPSTREAM_URL)
    parser.add_argument("--custom-general", type=Path, default=Path("custom_general.conf"))
    parser.add_argument("--custom-rules", type=Path, default=Path("custom_rules.txt"))
    parser.add_argument("--output", type=Path, default=Path(OUTPUT_NAME))
    parser.add_argument("--update-url", default=None, help="Override update-url in [General].")
    args = parser.parse_args()

    if args.input:
        upstream_text = args.input.read_text(encoding="utf-8")
        if "[General]" not in upstream_text or "[Rule]" not in upstream_text:
            raise ValueError("Local upstream file is missing [General] or [Rule] section.")
    else:
        upstream_text = fetch_upstream(args.upstream_url)

    merged = merge_config(
        upstream_text=upstream_text,
        general_overrides=parse_custom_general(args.custom_general),
        custom_rules=parse_custom_rules(args.custom_rules),
        update_url=resolve_update_url(args.update_url),
    )

    tmp_path = args.output.with_suffix(args.output.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(merged)
    tmp_path.replace(args.output)
    print(f"Wrote {args.output} ({len(merged.splitlines())} lines, {args.output.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
