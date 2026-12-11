import os
import subprocess
import sqlite3
import tempfile
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from check_onboarding import copy_workspace, fingerprint, verify, verify_baseline


def directory_link(link: Path, target: Path) -> None:
    if os.name == "nt":
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "$ErrorActionPreference='Stop'; New-Item -ItemType Junction "
             "-Path $env:AGIS_TEST_LINK -Target $env:AGIS_TEST_TARGET | Out-Null"],
            env={**os.environ, "AGIS_TEST_LINK": str(link), "AGIS_TEST_TARGET": str(target)},
            check=True,
        )
    else:
        link.symlink_to(target, target_is_directory=True)


class OnboardingTest(unittest.TestCase):
    def test_parent_git_keeps_product_assets_local(self):
        root = Path(__file__).resolve().parents[2]
        checker = root / "engineering/custom/check_git_boundary.py"
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            (repo / ".gitignore").write_bytes((root / ".gitignore").read_bytes())
            assets = ["management/example/SPEC.md", "management/CURRENT.md",
                      "projects/example/records/vault.db"]
            for name in [*assets, "projects/.gitkeep", "README.md"]:
                target = repo / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"" if name.endswith(".gitkeep") else b"fixture")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            tracked = subprocess.check_output(["git", "ls-files"], cwd=repo).splitlines()
            self.assertEqual(tracked, [b".gitignore", b"README.md", b"projects/.gitkeep"])
            subprocess.run([sys.executable, checker], cwd=repo, check=True)
            for name in assets:
                with self.subTest(name=name):
                    subprocess.run(["git", "add", "-f", "--", name], cwd=repo, check=True)
                    self.assertEqual(subprocess.run([sys.executable, checker], cwd=repo).returncode, 1)
                    subprocess.run(["git", "rm", "-q", "--cached", "--", name], cwd=repo, check=True)
                    self.assertEqual((repo / name).read_bytes(), b"fixture")

    def test_history_cannot_hide_missing_active_transcripts_or_conversations(self):
        cases = [
            ("day.jsonl", b'{"id":1}\n{"id":1}\n', b'{"id":1}\n', "transcript"),
            ("conversations.json", b'[{"thread_id":"a"}]', b'[]', "conversations"),
        ]
        for name, original, incomplete, error in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                base, live = Path(tmp) / "base", Path(tmp) / "live"
                rel = Path("records/transcripts/new-service") / name
                for root, data in ((base, original), (live, incomplete)):
                    (root / rel).parent.mkdir(parents=True)
                    (root / rel).write_bytes(data)
                archive = live / ".local/onboarding-history" / fingerprint(base / rel).hex() / rel
                archive.parent.mkdir(parents=True)
                archive.write_bytes(original)
                with self.assertRaisesRegex(ValueError, error):
                    verify_baseline(base, live)
                (live / rel).write_bytes(original)
                verify_baseline(base, live)

    def test_baseline_rejects_missing_agent_data_and_decisions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            projects = root / "agis/projects"
            base = projects / ".baselines/pre-live-workspaces/product"
            base.mkdir(parents=True)
            live = root / "operating"
            subprocess.run(["git", "init", "-q", str(live)], check=True)
            for rel in ("AGENTS.md", "context/STATE.md", "context/DECISIONS.md",
                        "context/handoffs/last.md", ".agents/skills/read/SKILL.md",
                        ".agents/playbooks/checkin.md", "records/transcripts/day.jsonl",
                        ".local/cursor.json", "records/decisions.tsv"):
                source, target = base / rel, live / rel
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_bytes(b"old\n")
                with self.assertRaises(ValueError):
                    verify_baseline(base, live)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"old\n")
            target.write_bytes(b"new\n")
            with self.assertRaisesRegex(ValueError, "decision rows"):
                verify_baseline(base, live)
            target.write_bytes(b"old\nnew\n")
            verify_baseline(base, live)
            self.assertEqual(target.read_bytes(), b"old\nnew\n")

    def test_archived_database_does_not_cover_missing_live_message(self):
        with tempfile.TemporaryDirectory() as directory:
            base, live = (Path(directory) / name for name in ("baseline", "live"))
            for folder, rows in [(base, [(1, "old"), (2, "baseline only")]),
                                 (live, [(1, "updated"), (3, "live only")])]:
                folder.mkdir()
                db = sqlite3.connect(folder / "messages.db")
                with db:
                    db.execute("create table messages(id integer primary key, body text)")
                    db.executemany("insert into messages values (?, ?)", rows)
                db.close()
            source = base / "messages.db"
            archive = live / ".local/onboarding-history" / fingerprint(source).hex() / source.name
            archive.parent.mkdir(parents=True)
            archive.write_bytes(source.read_bytes())
            with self.assertRaisesRegex(ValueError, "records missing"):
                verify_baseline(base, live)
            db = sqlite3.connect(live / source.name)
            with db:
                db.execute("insert into messages values (2, 'baseline only')")
            self.assertEqual(db.execute("select * from messages order by id").fetchall(),
                             [(1, "updated"), (2, "baseline only"), (3, "live only")])
            db.close()
            verify_baseline(base, live)
            archive.unlink()
            with self.assertRaisesRegex(ValueError, "records missing"):
                verify_baseline(base, live)

    def test_physical_copy_preserves_assets_and_rejects_conflicts(self):
        with tempfile.TemporaryDirectory(prefix="AGIS onboarding ") as directory:
            root = Path(directory)
            projects = root / "new clone" / "projects"
            projects.mkdir(parents=True)
            live = root / "operating workspace"
            wrong = root / "other workspace"
            for repo in (live, wrong, projects / "stale"):
                subprocess.run(["git", "init", "-q", str(repo)], check=True)
            (live / ".gitignore").write_text("sync.db\n")
            (live / "sync.db").write_bytes(b"sync cursor")
            (live / "AGENTS.md").write_text("next action")
            subprocess.run(["git", "-C", str(live), "add", "AGENTS.md", ".gitignore"], check=True)
            subprocess.run(["git", "-C", str(live), "-c", "user.name=Fixture",
                            "-c", "user.email=fixture@example.invalid", "commit", "-qm", "baseline"], check=True)
            subprocess.run(["git", "-C", str(live), "branch", "retained"], check=True)
            (live / "AGENTS.md").write_text("stash me")
            subprocess.run(["git", "-C", str(live), "-c", "user.name=Fixture",
                            "-c", "user.email=fixture@example.invalid", "stash", "push", "-q"], check=True)
            (live / "AGENTS.md").write_text("dirty next action")
            (live / "staged.txt").write_text("staged state")
            subprocess.run(["git", "-C", str(live), "add", "staged.txt"], check=True)
            (live / "untracked.txt").write_text("untracked state")
            with self.assertRaises(ValueError):
                verify(projects, "stale", live, copy=True)
            self.assertTrue((projects / "stale/.git").is_dir())
            with self.assertRaises(ValueError):
                verify(projects, "product", live)
            for _ in range(2):
                verify(projects, "product", live, copy=True)
            with self.assertRaises(ValueError):
                verify(projects, "product", wrong, copy=True)
            with self.assertRaises(ValueError):
                verify(projects, "other", projects / "stale", copy=True)
            verify(projects, "product", live)
            entry = projects / "product"
            self.assertFalse((entry / "sync.db").samefile(live / "sync.db"))
            (live / "sync.db").write_bytes(b"source changed")
            with self.assertRaisesRegex(ValueError, "Destination differs"):
                verify(projects, "product", live)
            with self.assertRaisesRegex(ValueError, "Destination differs"):
                verify(projects, "product", live, copy=True)
            self.assertEqual((entry / "sync.db").read_bytes(), b"sync cursor")
            self.assertEqual((live / "sync.db").read_bytes(), b"source changed")
            live.rename(root / "original retired")
            verify(projects, "product")
            self.assertEqual((entry / "AGENTS.md").read_text(), "dirty next action")
            refs = subprocess.check_output(["git", "-C", str(entry), "show-ref"], text=True)
            self.assertIn("refs/stash", refs)
            self.assertIn("refs/heads/retained", refs)
            status = subprocess.check_output(["git", "-C", str(entry), "status", "--porcelain"], text=True)
            self.assertIn("A  staged.txt", status)
            self.assertIn("?? untracked.txt", status)

    def test_user_selected_folder_and_cloned_url(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            projects = root / "agis/projects"
            projects.mkdir(parents=True)
            folder = root / "working notes"
            folder.mkdir()
            (folder / "local.txt").write_text("existing data")
            verify(projects, "notes", folder, copy=True)
            self.assertEqual((projects / "notes/local.txt").read_text(), "existing data")
            self.assertFalse((projects / "notes/local.txt").samefile(folder / "local.txt"))
            self.assertFalse((folder / ".git").exists())
            remote = root / "example.git"
            subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
            checkout = root / "example"
            subprocess.run(["git", "clone", "-q", "--", remote.as_uri(), str(checkout)], check=True)
            verify(projects, "example", checkout, copy=True)
            self.assertFalse((projects / "example").samefile(checkout))
            self.assertEqual({p.name for p in projects.iterdir()}, {"notes", "example"})

    def test_blocks_source_absolute_config_without_creating_destination(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            projects = root / "agis/projects"
            projects.mkdir(parents=True)
            live = root / "source"
            live.mkdir()
            (live / ".env").write_text(f"DATA_DIR={live / 'records'}")
            with self.assertRaisesRegex(ValueError, "refers to the source workspace"):
                verify(projects, "product", live, copy=True)
            self.assertFalse((projects / "product").exists())

    def test_legacy_junction_is_replaced_only_after_dependencies_are_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            projects = root / "agis/projects"
            projects.mkdir(parents=True)
            source = root / "source"
            source.mkdir()
            external = root / "external"
            external.mkdir()
            entry = projects / "product"
            linked_asset = source / "external"
            directory_link(entry, source)
            directory_link(linked_asset, external)
            with self.assertRaisesRegex(ValueError, "physical directory"):
                verify(projects, "product")
            with self.assertRaisesRegex(ValueError, "Nested link"):
                verify(projects, "product", source, copy=True)
            self.assertTrue(entry.samefile(source))
            if os.name == "nt":
                linked_asset.rmdir()
            else:
                linked_asset.unlink()
            (source / "state.txt").write_text("existing state")
            verify(projects, "product", source, copy=True)
            verify(projects, "product")
            self.assertFalse(entry.samefile(source))
            self.assertEqual((source / "state.txt").read_text(), "existing state")

    def test_source_change_aborts_promotion(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            projects = root / "agis/projects"
            projects.mkdir(parents=True)
            source = root / "source"
            source.mkdir()
            state = source / "state.txt"
            state.write_text("before")

            def copy_then_write(operating: Path, stage: Path) -> None:
                copy_workspace(operating, stage)
                state.write_text("concurrent update")

            with patch("check_onboarding.copy_workspace", side_effect=copy_then_write):
                with self.assertRaisesRegex(ValueError, "Source changed during copy"):
                    verify(projects, "product", source, copy=True)
            self.assertEqual(state.read_text(), "concurrent update")
            self.assertFalse((projects / "product").exists())

    def test_mismatched_entry_stops_before_workspace_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            projects = root / "agis/projects"
            projects.mkdir(parents=True)
            source, other = root / "source", root / "other"
            source.mkdir()
            other.mkdir()
            entry = projects / "product"
            directory_link(entry, other)
            with patch("check_onboarding.copy_workspace", side_effect=AssertionError("copy started")):
                with self.assertRaisesRegex(ValueError, "existing link targets a different workspace"):
                    verify(projects, "product", source, copy=True)
            self.assertTrue(entry.samefile(other))

    def test_parent_git_must_ignore_product_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            projects = root / "agis/projects"
            projects.mkdir(parents=True)
            source = root / "source"
            source.mkdir()
            (source / ".env").write_text("synthetic fixture")
            subprocess.run(["git", "init", "-q", str(projects.parent)], check=True)
            with self.assertRaisesRegex(ValueError, "excluded from the parent Git"):
                verify(projects, "product", source, copy=True)
            self.assertEqual(list(projects.iterdir()), [])
            (projects.parent / ".gitignore").write_text("/projects/*\n")
            verify(projects, "product", source, copy=True)
            self.assertEqual((projects / "product/.env").read_text(), "synthetic fixture")


if __name__ == "__main__":
    unittest.main()
