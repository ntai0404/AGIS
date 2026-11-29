"""Local structure checks only; no AI runtime or external service is invoked."""

import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_workspace", ROOT / "scripts/check_workspace.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="agis-check-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "AGIS"
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns(".git", "__pycache__"))

    def test_workspace_with_optional_entry(self):
        self.assertEqual([], checker.check(self.root, True, "native-skill"))

    def test_core_without_native_entry(self):
        (self.root / ".agents/skills/chief-of-staff/SKILL.md").unlink()
        self.assertEqual([], checker.check(self.root, True))

    def test_requested_native_entry_must_exist(self):
        (self.root / ".agents/skills/chief-of-staff/SKILL.md").unlink()
        self.assertIn("Missing or empty: .agents/skills/chief-of-staff/SKILL.md",
                      checker.check(self.root, True, "native-skill"))

    def test_missing_core_file(self):
        (self.root / "prompt.md").unlink()
        self.assertIn("Missing or empty: prompt.md", checker.check(self.root, True))

    def test_broken_link(self):
        with (self.root / "prompt.md").open("a", encoding="utf-8") as stream:
            stream.write("\n[Missing](does-not-exist.md)\n")
        self.assertTrue(any("Broken link: prompt.md" in issue
                            for issue in checker.check(self.root, True)))

    def test_unexpected_bot_file(self):
        (self.root / "bots/unintegrated.md").write_text("Fixture", encoding="utf-8")
        self.assertIn("Expected only bots/README.md in the initial workspace",
                      checker.check(self.root, True))

    def test_unexpected_roster_entry(self):
        with (self.root / "bots/README.md").open("a", encoding="utf-8") as stream:
            stream.write("\n| Fixture | task | none | none | pending |\n")
        self.assertIn("Expected an empty bot roster table", checker.check(self.root, True))

    def test_historical_evidence_and_canonical_workflows_preserved(self):
        record = json.loads((self.root / "docs/evidence/run-record.json").read_text(encoding="utf-8"))
        for filename, expected in record["evidence_sha256"].items():
            with self.subTest(artifact=filename):
                actual = hashlib.sha256((self.root / "docs/evidence" / filename).read_bytes()).hexdigest()
                self.assertEqual(expected, actual)
        for filename in ("skills/intake/SKILL.md", "skills/review/SKILL.md", "skills/status/SKILL.md"):
            with self.subTest(workflow=filename):
                actual = hashlib.sha256((self.root / filename).read_bytes()).hexdigest()
                self.assertEqual(record["operational_sha256"][filename], actual)


if __name__ == "__main__":
    unittest.main()