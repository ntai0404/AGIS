"""Copy a local workspace into AGIS and verify the copy against its baseline."""

import argparse
from collections import Counter
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sqlite3
import subprocess
import sys
import tempfile


def is_directory_link(path: Path) -> bool:
    if path.is_symlink():
        return True
    return getattr(path.lstat(), "st_reparse_tag", 0) == getattr(
        stat, "IO_REPARSE_TAG_MOUNT_POINT", -1
    )


def fingerprint(path: Path) -> bytes:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").digest()


def sqlite_coverage(source: Path, target: Path, historical: bool) -> None:
    """Every baseline key must be active, even if an older value is archived."""
    with closing(sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("attach ? as old", (source.as_uri() + "?mode=ro",))
        db.execute("begin")
        for schema in ("old", "main"):
            if db.execute(f"pragma {schema}.quick_check").fetchone() != ("ok",):
                raise ValueError(f"Invalid SQLite database: {target.name}")
        for _, name, kind, *_ in db.execute("pragma old.table_list"):
            if kind == "shadow" or name.startswith("sqlite_"):
                continue
            table = '"' + name.replace('"', '""') + '"'
            cols = db.execute(f"pragma old.table_info({table})").fetchall()
            primary = [r[1] for r in cols if r[5]]
            if kind == "virtual" and name == "messages_fts":
                primary = ["message_id"]
            fields = ", ".join('"' + c.replace('"', '""') + '"' for c in primary)
            select = fields if historical and fields else "*"
            query = (f"select {select} from old.{table} except "
                     f"select {select} from main.{table} limit 1")
            if db.execute(query).fetchone() is not None:
                raise ValueError(f"Baseline records missing in {target.name}/{name}")


def verify_baseline(base: Path, operating: Path) -> None:
    def raise_error(error: OSError) -> None:
        raise error

    for folder, dirs, files in os.walk(base, onerror=raise_error):
        parent = Path(folder)
        if ".git" in dirs:
            dirs.remove(".git")
        for name in dirs + files:
            source = parent / name
            rel = source.relative_to(base)
            target = operating / rel
            if is_directory_link(source) or is_directory_link_if_present(target):
                raise ValueError(f"Review linked baseline asset: {rel}")
            if name in dirs:
                if not target.is_dir():
                    raise ValueError(f"Missing baseline directory: {rel}")
                continue
            if name == ".git":
                continue
            if name.endswith(("-wal", "-shm")):
                main = parent / name[:-4]
                if main.is_file():
                    with main.open("rb") as stream:
                        if stream.read(16) == b"SQLite format 3\0":
                            if name.endswith("-wal") and source.stat().st_size:
                                if not target.is_file() or fingerprint(source) != fingerprint(target):
                                    raise ValueError(f"Reconcile SQLite WAL using a consistent snapshot: {rel}")
                            continue
            if not target.is_file():
                raise ValueError(f"Restore missing baseline asset: {rel}")
            digest = fingerprint(source)
            equal = source.stat().st_size == target.stat().st_size and fingerprint(target) == digest
            with source.open("rb") as stream:
                database = stream.read(16) == b"SQLite format 3\0"
            if equal:
                active_wal = Path(str(target) + "-wal")
                base_wal = Path(str(source) + "-wal")
                if not database or not active_wal.exists() or not active_wal.stat().st_size:
                    continue
                if base_wal.is_file() and fingerprint(base_wal) == fingerprint(active_wal):
                    continue
            history = operating / ".local/onboarding-history" / digest.hex() / rel
            historical = history.is_file() and fingerprint(history) == digest
            if database:
                sqlite_coverage(source.resolve(), target.resolve(), historical)
                continue
            decisions = rel.as_posix() == "records/decisions.tsv"
            transcript = "transcripts" in rel.parts and source.suffix in {".jsonl", ".ndjson"}
            if decisions or transcript:
                with source.open("rb") as old, target.open("rb") as live:
                    missing = Counter(line.rstrip(b"\r\n") for line in old)
                    missing.subtract(line.rstrip(b"\r\n") for line in live)
                if +missing:
                    kind = "decision" if decisions else "transcript"
                    raise ValueError(f"Restore missing {kind} rows: {rel}")
                continue
            if "transcripts" in rel.parts and name == "conversations.json":
                original = json.loads(source.read_bytes())
                if isinstance(original, list) and original and all(
                    isinstance(row, dict) and "thread_id" in row for row in original
                ):
                    active = json.loads(target.read_bytes())
                    ids = {row["thread_id"] for row in original}
                    if not isinstance(active, list) or ids - {
                        row["thread_id"] for row in active if isinstance(row, dict) and "thread_id" in row
                    }:
                        raise ValueError(f"Restore missing active conversations: {rel}")
            if historical:
                continue
            if source.stat().st_size < 8_000_000:
                data = source.read_bytes()
                if b"\0" not in data and data.replace(b"\r\n", b"\n") == target.read_bytes().replace(b"\r\n", b"\n"):
                    continue
            raise ValueError(f"Reconcile baseline content and preserve conflicting versions: {rel}")


def is_directory_link_if_present(path: Path) -> bool:
    return os.path.lexists(path) and is_directory_link(path)


def inventory(root: Path, *, hash_files: bool = True) -> dict[Path, tuple[int, bytes] | None]:
    """Include hidden, ignored and Git files. Refuse indirection and special files."""
    result = {}
    pending = [root]
    while pending:
        folder = pending.pop()
        for item in folder.iterdir():
            rel = item.relative_to(root)
            info = item.lstat()
            if item.is_symlink() or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError(f"Nested link or reparse point requires independent migration: {rel}")
            if stat.S_ISDIR(info.st_mode):
                result[rel] = None
                pending.append(item)
            elif stat.S_ISREG(info.st_mode):
                result[rel] = (info.st_size, fingerprint(item) if hash_files else b"")
            else:
                raise ValueError(f"Unsupported filesystem entry: {rel}")
    return result


def require_match(baseline: dict, actual: dict, reason: str) -> None:
    different = {path for path in baseline.keys() | actual.keys() if baseline.get(path, ()) != actual.get(path, ())}
    if different:
        sample = ", ".join(sorted(path.as_posix() for path in different)[:5])
        raise ValueError(f"{reason}: {len(different)} differing entries ({sample})")


def check_dependencies(root: Path, original: Path | None, baseline: dict, *, alias: Path | None = None) -> None:
    if (root / ".git").is_file() or any(
        (root / rel / "commondir").exists()
        or (root / rel / "objects/info/alternates").exists()
        or (root / rel / "objects/info/http-alternates").exists()
        or (root / rel / "worktrees").exists()
        for rel in baseline if rel.name == ".git"
    ):
        raise ValueError("Git uses an external worktree, common directory or object store.")
    # Windows temp directories may be supplied under their short (8.3) name.
    source_names = {p.as_posix().casefold() for p in (original, alias) if p is not None}
    source_path = "(?:" + "|".join(map(re.escape, source_names)) + ")" if source_names else None
    config_suffixes = {".json", ".toml", ".yaml", ".yml", ".ini", ".cfg"}
    script_suffixes = {".ps1", ".cmd", ".bat", ".sh", ".py", ".js", ".mjs"}
    for rel, data in baseline.items():
        if data is None:
            continue
        if rel.name == ".git":
            raise ValueError(f"Git pointer requires independent migration: {rel}")
        if rel.parts[:2] == (".local", "onboarding-history") or "node_modules" in rel.parts:
            continue
        git_config = rel.name == "config" and ".git" in rel.parts
        runtime_config = (
            rel.name.startswith(".env")
            or (rel.suffix in config_suffixes and (
                len(rel.parts) <= 2 or rel.parts[0] in {".codex", ".cursor", "config"}
            ))
            or (rel.suffix in script_suffixes and (
                len(rel.parts) == 1 or rel.parts[0] in {"tools", "app", "mcp", "scripts", "src"}
            ))
        )
        if not git_config and (not source_path or not runtime_config or data[0] > 8_000_000):
            continue
        content = (root / rel).read_text(encoding="utf-8", errors="ignore").casefold()
        if source_path and re.search(source_path + r"""(?=$|[/\s'"<>])""", re.sub(r"[\\/]+", "/", content)):
            raise ValueError(f"Runtime configuration refers to the source workspace: {rel}")
        if git_config:
            if re.search(r"(?mi)^\s*(worktree|alternaterefscommand|hookspath)\s*=", content):
                raise ValueError(f"Git runtime path needs review: {rel}")
            if re.search(r"(?mi)^\s*\[include(?:if)?\b", content):
                raise ValueError(f"Git config includes another file: {rel}")


def copy_workspace(source: Path, stage: Path) -> None:
    if os.name == "nt":
        # Windows data copies include alternate streams. Never follow junctions.
        result = subprocess.run(
            ["robocopy", str(source), str(stage), "/E", "/COPY:DAT", "/DCOPY:DAT",
             "/XJ", "/SL", "/R:0", "/W:0", "/NFL", "/NDL", "/NJH", "/NJS", "/NP"],
            capture_output=True,
        )
        if result.returncode >= 8:
            raise ValueError(f"Workspace copy incomplete (robocopy exit {result.returncode}).")
    else:
        shutil.copytree(source, stage, symlinks=True)


def promote_copy(projects: Path, entry: Path, source: Path, baseline: dict) -> None:
    # A temporary sibling keeps promotion on the same filesystem.
    with tempfile.TemporaryDirectory(prefix=".onboarding-", dir=projects) as temporary:
        staging = Path(temporary) / "workspace"
        if (projects.parent / ".git").exists():
            require_git_ignored(projects.parent, Path(temporary))
        copy_workspace(source, staging)
        require_match(baseline, inventory(staging), "Copy differs from pre-copy baseline")
        require_match(baseline, inventory(source), "Source changed during copy; retry or use a consistent snapshot")
        check_dependencies(staging, source, baseline)
        if not is_directory_link_if_present(entry):
            if os.path.lexists(entry):
                raise ValueError("An independent destination already exists; review conflicts.")
            staging.rename(entry)
            return
        if not entry.samefile(source):
            raise ValueError("The existing link targets a different workspace.")
        # Move the directory link itself so a failed promotion can restore it.
        legacy = Path(temporary) / "legacy-link"
        entry.rename(legacy)
        try:
            staging.rename(entry)
        except OSError:
            if not os.path.lexists(entry):
                legacy.rename(entry)
            raise
        if legacy.is_symlink():
            legacy.unlink()
        else:
            legacy.rmdir()


def require_git_ignored(workspace: Path, entry: Path) -> None:
    rel = entry.relative_to(workspace).as_posix()
    ignored = subprocess.run(
        ["git", "check-ignore", "-q", "--", rel], cwd=workspace, check=False,
    )
    if ignored.returncode != 0:
        raise ValueError("Workspace files must be excluded from the parent Git repository.")
    tracked = subprocess.check_output(["git", "ls-files", "-z", "--", rel], cwd=workspace)
    if tracked:
        raise ValueError("The parent Git repository tracks files under the destination.")


def verify(projects: Path, name: str, operating: Path | None = None, *, copy: bool = False) -> None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name) or Path(name).is_reserved():
        raise ValueError("Use a project name containing letters, digits, underscores or hyphens.")
    if not projects.is_dir() or is_directory_link(projects):
        raise ValueError("projects/ must be a physical directory.")
    entry = projects / name
    workspace = projects.resolve(strict=True).parent
    if not copy and (not entry.is_dir() or is_directory_link(entry)):
        raise ValueError("The project must be an independent physical directory under projects/.")
    if (workspace / ".git").exists():
        require_git_ignored(workspace, workspace / "projects" / name)
    if operating is None:
        if copy:
            raise ValueError("Supply the source workspace for --copy.")
        check_dependencies(entry, None, inventory(entry, hash_files=False))
        return
    supplied_path = operating.absolute()
    operating = operating.resolve(strict=True)
    if operating.is_relative_to(workspace) or workspace.is_relative_to(operating):
        raise ValueError("Select the independent operating workspace outside AGIS.")
    if not operating.is_dir():
        raise ValueError("Supply an existing workspace directory.")

    if copy and is_directory_link_if_present(entry):
        if not entry.exists() or not entry.samefile(operating):
            raise ValueError("The existing link targets a different workspace or is broken.")

    for directory in (projects / ".baselines", projects / ".baselines/pre-live-workspaces"):
        base = directory / name
        if base.exists():
            verify_baseline(base, operating)
    baseline = inventory(operating)
    check_dependencies(operating, operating, baseline, alias=supplied_path)
    promoted = copy and (not os.path.lexists(entry) or is_directory_link(entry))
    if promoted:
        promote_copy(projects, entry, operating, baseline)
    if not entry.is_dir() or is_directory_link(entry) or entry.samefile(operating):
        raise ValueError("The project must be an independent physical directory under projects/.")
    if not promoted:
        require_match(baseline, inventory(entry), "Destination differs; preserve both workspaces and review")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--copy", action="store_true", help="copy into AGIS or replace a link to this source")
    parser.add_argument("project")
    parser.add_argument("operating_workspace", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        verify(Path(__file__).resolve().parents[2] / "projects",
               args.project, args.operating_workspace, copy=args.copy)
    except (OSError, ValueError, sqlite3.Error, subprocess.CalledProcessError) as error:
        sys.exit(f"FAIL: {error}")
    evidence = "physical copy matches filesystem baseline" if args.operating_workspace else "physical workspace check"
    print(f"PASS: {args.project} {evidence}")
