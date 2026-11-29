"""Check the portable workspace files; this is not a bot runtime."""

import argparse
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


def check(root: Path, empty_roster: bool, adapter: str = None) -> list[str]:
    root = root.resolve()
    errors = []
    required = [
        "AGENTS.md", "prompt.md", "README.md", "state.md",
        "rules/operating.md", "bots/README.md", "skills/README.md",
        "skills/intake/SKILL.md", "skills/review/SKILL.md",
        "skills/status/SKILL.md",
        "docs/architecture.md", "docs/sources.md", "docs/operations.md",
        "docs/verification.md", "docs/verification-results.md",
    ]
    if adapter == "native-skill":
        required.append(".agents/skills/chief-of-staff/SKILL.md")
    for name in required:
        path = root / name
        if not path.is_file() or not path.read_text(encoding="utf-8").strip():
            errors.append(f"Missing or empty: {name}")

    names = set()
    for path in sorted(root.rglob("*.md")):
        if ".git" in path.relative_to(root).parts:
            continue
        content = path.read_text(encoding="utf-8")
        relative = path.relative_to(root)
        for target in re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)", content):
            target = target.strip("<>")
            parts = urlsplit(target)
            if parts.scheme or parts.netloc or not parts.path:
                continue
            resolved = (path.parent / unquote(parts.path)).resolve()
            if not resolved.is_relative_to(root):
                errors.append(f"Link leaves workspace: {relative}: {target}")
            elif not resolved.exists():
                errors.append(f"Broken link: {relative}: {target}")
        if path.name == "SKILL.md":
            match = re.match(r"\A---\n(.*?)\n---\n", content, re.S)
            if not match:
                errors.append(f"Missing skill frontmatter: {relative}")
                continue
            fields = dict(re.findall(r"^(name|description):\s*(.+)$", match[1], re.M))
            name = fields.get("name", "")
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
                errors.append(f"Invalid skill name: {relative}")
            if not fields.get("description"):
                errors.append(f"Missing skill description: {relative}")
            if name in names:
                errors.append(f"Duplicate skill name: {name}")
            names.add(name)

    if empty_roster:
        bot_files = {p.relative_to(root / "bots").as_posix()
                     for p in (root / "bots").rglob("*") if p.is_file()}
        if bot_files != {"README.md"}:
            errors.append("Expected only bots/README.md in the initial workspace")
        roster = root / "bots/README.md"
        if roster.exists():
            rows = [line for line in roster.read_text(encoding="utf-8").splitlines()
                    if line.startswith("|")]
            if len(rows) != 2:
                errors.append("Expected an empty bot roster table")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--empty-roster", action="store_true")
    parser.add_argument("--adapter", choices=["native-skill"])
    args = parser.parse_args()
    issues = check(args.root.resolve(), args.empty_roster, args.adapter)
    for issue in issues:
        print(f"FAIL: {issue}")
    if not issues:
        print("PASS: workspace structure, local links and skill metadata")
        if args.empty_roster:
            print("PASS: no specialist bots integrated")
    raise SystemExit(bool(issues))
