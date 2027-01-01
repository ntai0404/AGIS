import json
import os
import subprocess
import sqlite3
import tempfile
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import check_git_boundary
from check_onboarding import copy_workspace, fingerprint, verify, verify_baseline


def install_base_ignore(directory: Path) -> None:
    path = Path(__file__).resolve().parents[2] / ".gitignore"
    (directory / ".gitignore").write_bytes(path.read_bytes())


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


class PrivateBoundaryTest(unittest.TestCase):
    source_url = "https://github.com/example/public-product"
    document = "management/sample/SPEC.md"

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(directory.name)
        self.git("init", "-q")
        install_base_ignore(Path.cwd())
        self.git("add", ".gitignore")
        self.git("init", "-q", "projects/sample")
        self.git("-C", "projects/sample", "remote", "add", "source", self.source_url + ".git")
        Path(self.document).parent.mkdir(parents=True)
        Path(self.document).write_text("Private project specification.\n", encoding="utf-8")

    def git(self, *args):
        return subprocess.check_output(["git", *args])

    def test_all_management_and_project_files_stay_strictly_local_to_agis(self):
        self.git("add", ".")
        self.assertEqual(self.git("ls-files", "--", "management", "projects"), b"")
        self.assertEqual(check_git_boundary.main([]), 0)

        for name in (self.document, "management/CURRENT.md", "management/sample/records/vault.db",
                     "projects/other/README.md"):
            with self.subTest(name=name):
                path = Path(name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"private fixture")
                self.git("add", "-f", "--", name)
                self.assertEqual(check_git_boundary.main([]), 1)
                self.git("rm", "-q", "--cached", "--", name)
        self.assertEqual(check_git_boundary.main([]), 0)

    def test_local_spec_survives_untracking_and_restores_outside_the_index(self):
        # Two users update at different times. A pull can include later commits.
        spec_tools = Path(__file__).resolve().parent / "project-spec"
        example = (spec_tools / "SPEC.template.md").read_text(encoding="utf-8")
        spec = Path(self.document)
        spec.write_text(example.replace("<ID ổn định>", "DEMO-01"), encoding="utf-8")
        original = spec.read_bytes()
        commit = ("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                  "-c", "commit.gpgsign=false", "commit", "-q")
        self.git("add", "-f", "--", self.document)
        self.git(*commit, "-m", "Previously shared spec")
        self.git("clone", "-q", "--no-hardlinks", ".", "second")
        other = Path("second") / self.document
        before_pull = other.read_bytes()

        self.git("rm", "-q", "--cached", "--", self.document)
        self.assertEqual(check_git_boundary.main([]), 0)
        self.git(*commit, "-m", "Keep specs local")
        self.git(*commit, "--allow-empty", "-m", "Later work")
        self.assertEqual(spec.read_bytes(), original)
        self.git("-C", "second", "pull", "--ff-only", "-q")
        self.assertFalse(other.parent.exists())
        self.git("-C", "second", "check-ignore", "-q", "--", self.document)
        removed = self.git("-C", "second", "log", "-1", "--format=%H", "--diff-filter=D",
                           "--", self.document).decode().strip()
        self.assertTrue(removed)
        self.git("-C", "second", "restore", f"--source={removed}^", "--worktree", "--", self.document)
        self.assertEqual(other.read_bytes(), before_pull)
        subprocess.run([sys.executable, "-B", spec_tools / "check_spec_structure.py", other], check=True)
        self.assertEqual(self.git("-C", "second", "ls-files", "--", "management"), b"")
        self.assertEqual(self.git("-C", "second", "status", "--porcelain"), b"")

    def test_rejects_any_management_allowlist_rule_in_staged_gitignore(self):
        original = Path(".gitignore").read_bytes()
        for bad_rule in (
            b"\n# public-management sample https://github.com/example/product\n!/management/sample/\n!/management/sample/*.md\n",
            b"\n# shared-management-file sample SPEC.md\n!/management/sample/\n!/management/sample/SPEC.md\n",
            b"\n!/management/sample/SPEC.md\n",
            b"\n!management/**\n",
            b"\n!/Management/**\n",
            b"\n!/manage[m]ent/**\n",
            b"\n!/manage\\ment/**\n",
            b"\n!CURRENT.md\n",
            b"\n!sample/\n!SPEC.md\n",
            b"\n!/projects/other/\n",
            b"\n!/projects/sample/**\n",
            b"\n!*.md\n",
        ):
            with self.subTest(bad_rule=bad_rule):
                Path(".gitignore").write_bytes(original + bad_rule)
                self.git("add", ".gitignore")
                self.assertEqual(check_git_boundary.main([]), 1)
        Path(".gitignore").write_bytes(original)
        self.git("add", ".gitignore")
        self.assertEqual(check_git_boundary.main([]), 0)

    def test_check_index_uses_only_staged_gitignore_not_working_tree(self):
        extra = Path("extra.txt")
        extra.write_text("unlisted file\n", encoding="utf-8")
        self.git("add", "-f", "extra.txt")
        self.assertEqual(check_git_boundary.main([]), 1)
        # Modifying working-tree .gitignore without staging it must NOT turn FAIL into PASS.
        original = Path(".gitignore").read_bytes()
        Path(".gitignore").write_bytes(original + b"\n!/extra.txt\n")
        self.assertEqual(check_git_boundary.main([]), 1)
        # Staging the allowlist rule makes it pass.
        self.git("add", ".gitignore")
        self.assertEqual(check_git_boundary.main([]), 0)

    def test_bind_rejects_agis_as_destination_including_push_url(self):
        self.git("remote", "add", "origin", "https://github.com/example/workspace-fetch")
        clone_with_push = Path("agis-mirror").resolve()
        self.git("init", "-q", str(clone_with_push))
        self.git("-C", str(clone_with_push), "remote", "add", "origin", "https://github.com/example/workspace-push")
        main = check_git_boundary.main
        with patch.object(check_git_boundary, "verify_destination") as provider:
            self.assertEqual(main(["--bind", "sample", "source", "--to", "agis", "--public"]), 1)
            self.assertEqual(main(["--bind", "sample", "source", "--to", str(Path.cwd()), "--public"]), 1)
            for url in ("https://github.com/example/workspace-push",
                        "https://fixture@github.com:443/example/workspace-push.git",
                        "ssh://git@github.com:22/Example/Workspace-Push.git"):
                with self.subTest(url=url):
                    self.git("remote", "set-url", "--push", "origin", url)
                    self.assertEqual(main(["--bind", "sample", "source", "--to", str(clone_with_push),
                                           "--public"]), 1)
            provider.assert_not_called()
        self.assertIsNone(check_git_boundary.saved_route("sample", "SPEC.md"))

    def test_prepare_rechecks_agis_remote_aliases_and_additional_urls(self):
        main = check_git_boundary.main
        args = ["--bind", "sample", "source", "--to", "source"]
        with patch.object(check_git_boundary, "verify_destination") as provider:
            self.assertEqual(main(args), 0)
            provider.reset_mock()
            self.git("remote", "add", "_mirror", "https://github.com/example/workspace")
            self.git("remote", "set-url", "--push", "_mirror", "git@github.com:example/public-product.git")
            self.assertEqual(main(["--prepare", "sample"]), 1)
            self.assertEqual(main(args), 1)
            self.git("remote", "remove", "_mirror")
            self.git("remote", "add", "origin", "https://github.com/example/workspace")
            self.git("-C", "projects/sample", "remote", "set-url", "--push", "source", self.source_url)
            self.git("-C", "projects/sample", "remote", "set-url", "--add", "source",
                     "git@github.com:example/workspace.git")
            self.assertEqual(main(["--prepare", "sample"]), 1)
            self.assertEqual(main(args), 1)
            provider.assert_not_called()
        self.assertFalse((Path("projects/sample") / self.document).exists())

    def test_saved_external_destination_drives_later_updates_without_touching_agis(self):
        # Real repositories, remotes and branches. Only provider metadata is simulated.
        self.git("remote", "add", "origin", "https://github.com/example/workspace")
        product = Path("projects/sample").resolve()
        docs = Path("team-docs").resolve()
        self.git("init", "-q", str(docs))
        self.git("-C", str(docs), "remote", "add", "team", "https://github.com/example/docs")
        main = check_git_boundary.main
        for target, checkout, remote in (("source", product, "source"), (str(docs), docs, "team")):
            with self.subTest(target=target), patch.object(check_git_boundary, "verify_destination") as verify:
                args = ["--bind", "sample", "source", "--to", target, "--target-remote", remote]
                self.assertEqual(main(args), 0)
                url = self.git("-C", str(checkout), "remote", "get-url", remote).decode().strip()
                verify.assert_called_with(url.removesuffix(".git"), False)
                dst = checkout / self.document
                self.assertFalse(dst.exists())
                self.assertTrue(self.git("config", "--local", "--get", "agis-share.sample/SPEC.md.route"))
                self.assertEqual(main(["--prepare", "sample"]), 0)
                self.assertEqual(dst.read_bytes(), Path(self.document).read_bytes())
                Path(self.document).write_text(f"Updated for {remote}.\n")
                self.assertEqual(main(["--prepare", "sample"]), 0)
                self.assertEqual(dst.read_bytes(), Path(self.document).read_bytes())
                self.assertEqual(self.git("-C", str(checkout), "diff", "--cached"), b"")
                self.assertEqual(self.git("ls-files", "--", "management"), b"")
                dst.write_text("Independent edit")
                self.assertEqual(main(["--prepare", "sample"]), 1)
                self.assertEqual(dst.read_text(), "Independent edit")
                self.git("-C", str(checkout), "remote", "set-url", "--push", remote, self.source_url + "-other")
                self.assertEqual(main(["--prepare", "sample"]), 1)
        self.assertFalse((docs / "management/sample/OTHER.md").exists())

    def test_private_target_requires_positive_authenticated_identity_and_visibility(self):
        for name, visibility in (("example/docs", "private"), ("else/docs", "private"),
                                 ("example/docs", "public"), ("example/docs", None)):
            metadata = json.dumps(dict(full_name=name, visibility=visibility)).encode()
            with self.subTest(name=name, visibility=visibility), patch.object(
                    check_git_boundary.subprocess, "check_output", return_value=metadata):
                if name == "example/docs" and visibility == "private":
                    check_git_boundary.verify_destination("https://github.com/example/docs", False)
                else:
                    with self.assertRaises(ValueError):
                        check_git_boundary.verify_destination("https://github.com/example/docs", False)

    def test_private_gitlab_and_bitbucket_require_provider_confirmation(self):
        for visibility in ("private", "internal"):
            data = {"path_with_namespace": "group/team/docs", "visibility": visibility}
            with patch.object(check_git_boundary.subprocess, "check_output",
                              return_value=json.dumps(data).encode()):
                url = "https://gitlab.com/group/team/docs"
                if visibility == "private":
                    check_git_boundary.verify_destination(url, False)
                else:
                    with self.assertRaises(ValueError):
                        check_git_boundary.verify_destination(url, False)
        for private in (True, False):
            with patch.dict(os.environ, {"BITBUCKET_ACCESS_TOKEN": "fixture"}), \
                    patch.object(check_git_boundary, "HTTPSConnection") as conn:
                response = conn.return_value.getresponse.return_value
                response.status = 200
                response.read.return_value = json.dumps({"full_name": "example/docs", "is_private": private}).encode()
                url = "https://bitbucket.org/example/docs"
                if private:
                    check_git_boundary.verify_destination(url, False)
                else:
                    with self.assertRaises(ValueError):
                        check_git_boundary.verify_destination(url, False)
                conn.assert_called_once_with("api.bitbucket.org", timeout=10)

    def test_destination_branch_or_visibility_change_blocks_preparation(self):
        main = check_git_boundary.main
        dest = Path("projects/sample") / self.document
        with patch.object(check_git_boundary, "verify_destination"):
            self.assertEqual(main(["--bind", "sample", "source", "--to", "source"]), 0)
        with patch.object(check_git_boundary, "verify_destination", side_effect=ValueError("visibility changed")):
            self.assertEqual(main(["--prepare", "sample"]), 1)
        self.git("-C", "projects/sample", "switch", "--orphan", "different-branch")
        with patch.object(check_git_boundary, "verify_destination"):
            self.assertEqual(main(["--prepare", "sample"]), 1)
        self.assertFalse(dest.exists())

    def test_visibility_requires_anonymous_metadata_for_the_same_repository(self):
        providers = [
            ("github.com", "full_name", "visibility", "public", "private"),
            ("gitlab.com", "path_with_namespace", "visibility", "public", "internal"),
            ("bitbucket.org", "full_name", "is_private", False, True),
        ]
        repo = "example/public-product"
        for host, identity, visibility, public, private in providers:
            valid = {identity: repo, visibility: public}
            for status, data, expected in [
                (200, valid, True),
                (200, {**valid, visibility: private}, False),
                (200, {**valid, identity: "another/product"}, False),
                (200, {identity: repo}, False),
                (404, valid, False),
                (302, valid, False),
            ]:
                with self.subTest(host=host, status=status, data=data), \
                        patch.object(check_git_boundary, "HTTPSConnection") as connection:
                    client = connection.return_value
                    response = client.getresponse.return_value
                    response.status = status
                    response.read.return_value = json.dumps(data).encode()
                    self.assertEqual(check_git_boundary.is_public(f"https://{host}/{repo}"), expected)
                    self.assertEqual(client.request.call_args.args[0], "GET")
                    headers = {key.lower() for key in client.request.call_args.kwargs["headers"]}
                    self.assertFalse({"authorization", "cookie", "private-token"} & headers)

    def test_github_git_fallback_only_on_rate_limit(self):
        repo = "example/public-product"
        # A successful Git advertisement must never override a private API result.
        for status, remaining, retry in [(403, "0", True), (429, None, True),
                                         (403, "10", False), (404, None, False),
                                         (200, None, False)]:
            with self.subTest(status=status, remaining=remaining), \
                    patch.object(check_git_boundary, "HTTPSConnection") as connection, \
                    patch.object(check_git_boundary, "github_public_git", return_value=True) as fallback:
                response = connection.return_value.getresponse.return_value
                response.status = status
                response.getheader.return_value = remaining
                response.read.return_value = json.dumps({"full_name": repo, "visibility": "private"}).encode()
                self.assertEqual(check_git_boundary.is_public(self.source_url), retry)
                if retry:
                    fallback.assert_called_once_with(repo)
                else:
                    fallback.assert_not_called()

    def test_github_git_fallback_requires_anonymous_upload_pack_advertisement(self):
        repo = "example/public-product"
        mime = "application/x-git-upload-pack-advertisement"
        header = b"001e# service=git-upload-pack\n0000"
        for status, content_type, data, expected in [
            (200, mime, header, True),
            (200, "text/html", header, False),
            (200, mime, b"<html>Sign in</html>", False),
            (200, mime, header[:-4], False),
            (401, mime, header, False),
            (302, mime, header, False),
        ]:
            with self.subTest(status=status, content_type=content_type, data=data), \
                    patch.object(check_git_boundary, "HTTPSConnection") as connection:
                client = connection.return_value
                response = client.getresponse.return_value
                response.status = status
                response.getheader.return_value = content_type
                response.read.return_value = data
                self.assertEqual(check_git_boundary.github_public_git(repo), expected)
                self.assertEqual(client.request.call_args.args[:2],
                                 ("GET", "/example/public-product.git/info/refs?service=git-upload-pack"))
                headers = {key.lower() for key in client.request.call_args.kwargs.get("headers", {})}
                self.assertFalse({"authorization", "cookie"} & headers)


class OnboardingTest(unittest.TestCase):
    def test_parent_git_keeps_product_assets_local(self):
        root = Path(__file__).resolve().parents[2]
        checker = root / "engineering/custom/check_git_boundary.py"
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            install_base_ignore(repo)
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
