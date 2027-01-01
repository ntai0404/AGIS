"""Offline tests for the thin codex-worker wrapper."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import run_worker as worker


MODEL = "gpt-test"
JOB = {"task": "Lọc mã trùng", "input": ["Đỏ", "Đỏ", "Xanh"]}


def stream(*events):
    return b"\n".join(json.dumps(e).encode() for e in events)


ANSWER = {"type": "agent_message", "phase": "final_answer", "text": "Đỏ, Xanh"}
SUCCESS = stream(
    {"type": "thread.started"},
    {"type": "turn.started"},
    {"type": "item.completed", "item": {"type": "command_execution", "command": "pytest"}},
    {"type": "item.completed", "item": {"type": "mcp_tool_call", "name": "zalo"}},
    {"type": "item.completed", "item": ANSWER},
    {"type": "turn.completed"},
)


class WorkerTests(unittest.TestCase):
    def cli(self, *args, raw=None):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, CODEX_HOME=home, PATH=home,
                       CODEX_CLI_PATH=str(Path(home, "missing-codex.exe")))
            Path(home, "config.toml").write_text('model="gpt-local"\nmodel_reasoning_effort="medium"\n', encoding="utf-8")
            return subprocess.run(
                [sys.executable, "-B", worker.__file__, *args], cwd=home, env=env,
                input=json.dumps(JOB).encode() if raw is None else raw,
                capture_output=True, timeout=10,
            )

    def test_without_run_reports_ready_model_effort_and_sandbox(self):
        for args, expected_model, expected_effort in [
            ((), "gpt-local", "medium"),
            (("--model", MODEL, "--effort", "high"), MODEL, "high"),
        ]:
            with patch.object(worker, "find_cli", return_value="codex.exe"):
                with tempfile.TemporaryDirectory() as home:
                    Path(home, "config.toml").write_text('model="gpt-local"\nmodel_reasoning_effort="medium"\n', encoding="utf-8")
                    skill_md = Path(home, "skills", ".system", "imagegen", "SKILL.md")
                    skill_md.parent.mkdir(parents=True, exist_ok=True)
                    skill_md.write_text("# imagegen\n", encoding="utf-8")
                    with patch.dict(os.environ, {"CODEX_HOME": home}, clear=False), \
                         patch.object(sys, "argv", ["run_worker.py", "--check", "--cwd", home, *args]):
                        from io import BytesIO
                        buf = BytesIO()
                        fake_out = type("Out", (), {"buffer": buf})()
                        with patch.object(sys, "stdout", fake_out):
                            worker.main()
                        out = json.loads(buf.getvalue())
            self.assertEqual(out["status"], "ready")
            self.assertEqual(out["cli"], "codex.exe")
            self.assertEqual(out["model"], expected_model)
            self.assertEqual(out["effort"], expected_effort)
            self.assertEqual(out["sandbox"], "workspace-write")
            self.assertTrue(out["capabilities"]["builtin_imagegen"])

    def test_prompt_and_prompt_file_flags_work_without_stdin(self):
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(worker, "find_cli", return_value="codex.exe"), \
             patch.object(worker, "invoke", return_value="done-from-file") as inv:
            pfile = Path(tmp, "task.txt")
            pfile.write_text("Vẽ keyframe F48 chuẩn Settei", encoding="utf-8")
            from io import BytesIO
            for extra in [("--prompt", "Vẽ keyframe F48 chuẩn Settei"), ("--prompt-file", str(pfile))]:
                buf = BytesIO()
                fake_out = type("Out", (), {"buffer": buf})()
                with patch.object(sys, "argv", ["run_worker.py", "--cwd", tmp, *extra, "--run"]), \
                     patch.object(sys, "stdout", fake_out):
                    worker.main()
                out = json.loads(buf.getvalue())
                self.assertEqual(out["status"], "completed")
                self.assertEqual(out["result"], "done-from-file")
            self.assertEqual(inv.call_count, 2)
            with patch.object(sys, "argv", ["run_worker.py", "--cwd", tmp, "--prompt", "a", "--prompt-file", str(pfile)]):
                with self.assertRaisesRegex(worker.WorkerError, "at most one"):
                    worker.main()

    def test_missing_cli_and_shortened_run_flag_fail(self):
        for args, reason in [(("--run",), b"CODEX_CLI_PATH"), (("--ru",), b"unrecognized")]:
            p = self.cli(*args)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn(reason, p.stderr)
            self.assertFalse(p.stdout)

    def test_read_prompt_accepts_json_task_and_plain_text(self):
        self.assertIn("Lọc mã trùng", worker.read_prompt(json.dumps(JOB).encode()))
        self.assertIn("Xanh", worker.read_prompt(json.dumps(JOB).encode()))
        self.assertEqual(worker.read_prompt("Kiểm tra repo giúp tôi".encode()), "Kiểm tra repo giúp tôi")
        for bad in [b"", b"   ", b"\xff", b'{"task":" "}']:
            with self.subTest(bad=bad), self.assertRaises(worker.WorkerError):
                worker.read_prompt(bad)

    def test_choose_model_and_effort_validate_overrides(self):
        self.assertEqual(worker.choose_model("gpt-6.3-astra"), "gpt-6.3-astra")
        for bad in ["", "   ", "--help", "gpt-x y"]:
            with self.subTest(bad=bad), self.assertRaises(worker.WorkerError):
                worker.choose_model(bad)
        self.assertEqual(worker.choose_effort("HIGH"), ("high", True))
        self.assertEqual(worker.choose_effort("xhigh"), ("xhigh", True))
        for bad in ["", "   ", "--help", "low;echo", '"high"']:
            with self.subTest(bad=bad), self.assertRaises(worker.WorkerError):
                worker.choose_effort(bad)

    @patch.object(worker, "find_cli", return_value="codex.exe")
    def test_invoke_runs_in_target_cwd_without_timeout_or_tool_restrictions(self, _):
        with tempfile.TemporaryDirectory() as proj:
            def fake(args, **kwargs):
                self.assertEqual(args, [
                    "codex.exe", "--ask-for-approval", "never", "exec",
                    "--sandbox", "workspace-write", "--skip-git-repo-check", "--json",
                    "--model", MODEL, "-c", 'model_reasoning_effort="low"', "-",
                ])
                self.assertEqual(kwargs["cwd"], proj)
                self.assertNotIn("timeout", kwargs)
                self.assertNotIn("env", kwargs)
                self.assertEqual(kwargs["input"], b"Fix bug")
                return subprocess.CompletedProcess(args, 0, SUCCESS, b"")

            with patch.object(subprocess, "run", side_effect=fake) as run:
                self.assertEqual(worker.invoke(MODEL, "Fix bug", Path(proj), "workspace-write", effort="low"), ANSWER["text"])
                run.assert_called_once()

    def test_final_text_allows_tools_and_reports_failures(self):
        self.assertEqual(worker.final_text(SUCCESS), ANSWER["text"])
        comment_only = stream({"type": "item.completed", "item": {"type": "agent_message", "phase": "commentary", "text": "ok"}})
        self.assertEqual(worker.final_text(comment_only), "ok")
        for bad in [b"", stream({"type": "turn.failed", "error": {"message": "quota exceeded"}})]:
            with self.subTest(bad=bad), self.assertRaises(worker.WorkerError):
                worker.final_text(bad)

    def test_find_cli_override_and_compatibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_exe = Path(tmp, "codex.exe")
            fake_exe.write_bytes(b"")
            with patch.dict(os.environ, {"CODEX_CLI_PATH": str(fake_exe)}, clear=False), \
                 patch.object(worker, "_is_executable", return_value=True), \
                 patch.object(worker, "_supports_required_flags", return_value=True):
                self.assertEqual(worker.find_cli(), str(fake_exe))
            with patch.dict(os.environ, {"CODEX_CLI_PATH": str(fake_exe)}, clear=False), \
                 patch.object(worker, "_is_executable", return_value=True), \
                 patch.object(worker, "_supports_required_flags", return_value=False):
                with self.assertRaisesRegex(worker.WorkerError, "required flags"):
                    worker.find_cli()
            with patch.dict(os.environ, {"CODEX_CLI_PATH": str(Path(tmp, "absent.exe"))}, clear=False):
                with self.assertRaisesRegex(worker.WorkerError, "CODEX_CLI_PATH"):
                    worker.find_cli()

    def test_desktop_registry_filters_publisher_arch_and_sorts_versions(self):
        if os.name != "nt":
            self.skipTest("Windows registry discovery only")
        import winreg
        packages = {
            "OpenAI.Codex_26.1215.9999.0_x64__evilpublisher": r"C:\evil",
            f"OpenAI.Codex_26.1215.5000.0_arm64__{worker.OPENAI_CODEX_PUBLISHER_ID}": r"C:\arm64",
            f"OpenAI.Codex_26.1215.4000.0_x64__{worker.OPENAI_CODEX_PUBLISHER_ID}": r"C:\old",
            f"OpenAI.Codex_26.1215.4371.0_x64__{worker.OPENAI_CODEX_PUBLISHER_ID}": r"C:\new",
            "Other.App_1.0.0.0_x64__abc": r"C:\other",
        }
        names = list(packages)

        class FakeKey:
            def __init__(self, name=None):
                self.name = name
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        def open_key(root, sub):
            return FakeKey(sub if sub in packages else None)

        def enum_key(key, idx):
            if idx < len(names):
                return names[idx]
            raise OSError("no more")

        def query_val(key, value_name):
            return (packages[key.name], 1)

        with patch.object(winreg, "OpenKey", side_effect=open_key), \
             patch.object(winreg, "EnumKey", side_effect=enum_key), \
             patch.object(winreg, "QueryValueEx", side_effect=query_val):
            result = worker._desktop_windows_candidates("x64")
        self.assertEqual(result, [
            Path(r"C:\new\app\resources\codex.exe"),
            Path(r"C:\old\app\resources\codex.exe"),
        ])

    def test_vscode_filters_exact_name_arch_version_and_handles_missing_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            ext = Path(tmp, ".vscode", "extensions")
            for rel in [
                "openai.chatgpt-26.1215.9999-win32-x64/bin/windows-x86_64/codex.exe",
                "openai.chatgpt-26.1215.41732-win32-x64/bin/windows-x86_64/codex.exe",
                "openai.chatgpt-26.1215.40051-win32-x64/bin/windows-x86_64/codex.exe",
                "openai.chatgpt-evil-99.0-win32-x64/bin/windows-x86_64/codex.exe",
                "openai.chatgpt-26.1215.99999-win32-arm64/bin/windows-aarch64/codex.exe",
            ]:
                p = ext / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"")
            with patch.object(Path, "home", return_value=Path(tmp)):
                found = worker._vscode_windows_candidates("x64", "windows-x86_64")
            self.assertEqual([p.parents[2].name for p in found], [
                "openai.chatgpt-26.1215.41732-win32-x64",
                "openai.chatgpt-26.1215.40051-win32-x64",
                "openai.chatgpt-26.1215.9999-win32-x64",
            ])
        with patch.object(Path, "home", side_effect=RuntimeError("no home")):
            self.assertEqual(worker._vscode_windows_candidates("x64", "windows-x86_64"), [])

    def test_windows_fallback_short_circuits_and_rejects_incompatible_cli(self):
        if os.name != "nt":
            self.skipTest("Windows fallback test only")
        with tempfile.TemporaryDirectory() as tmp:
            desktop = Path(tmp, "desktop", "codex.exe")
            vscode = Path(tmp, "vscode", "codex.exe")
            npm = Path(tmp, "npm", "codex.exe")
            for p in (desktop, vscode, npm):
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"")

            with patch.dict(os.environ, {"CODEX_CLI_PATH": ""}, clear=False), \
                 patch.object(os, "get_exec_path", return_value=[]), \
                 patch.object(worker, "_windows_arch", return_value=("x64", "windows-x86_64", "x86_64-pc-windows-msvc")), \
                 patch.object(worker, "_desktop_windows_candidates", return_value=[desktop]), \
                 patch.object(worker, "_vscode_windows_candidates", side_effect=AssertionError("should not scan vscode")), \
                 patch.object(worker, "_npm_windows_candidates", side_effect=AssertionError("should not scan npm")), \
                 patch.object(worker, "_is_executable", return_value=True), \
                 patch.object(worker, "_supports_required_flags", return_value=True):
                self.assertEqual(worker.find_cli(), str(desktop))

            with patch.dict(os.environ, {"CODEX_CLI_PATH": ""}, clear=False), \
                 patch.object(os, "get_exec_path", return_value=[]), \
                 patch.object(worker, "_windows_arch", return_value=("x64", "windows-x86_64", "x86_64-pc-windows-msvc")), \
                 patch.object(worker, "_desktop_windows_candidates", return_value=[desktop]), \
                 patch.object(worker, "_vscode_windows_candidates", return_value=[vscode]), \
                 patch.object(worker, "_npm_windows_candidates", side_effect=AssertionError("should not scan npm")), \
                 patch.object(worker, "_is_executable", return_value=True), \
                 patch.object(worker, "_supports_required_flags", side_effect=lambda p: p == vscode):
                self.assertEqual(worker.find_cli(), str(vscode))

            with patch.dict(os.environ, {"CODEX_CLI_PATH": ""}, clear=False), \
                 patch.object(os, "get_exec_path", return_value=[]), \
                 patch.object(worker, "_windows_arch", return_value=("x64", "windows-x86_64", "x86_64-pc-windows-msvc")), \
                 patch.object(worker, "_desktop_windows_candidates", return_value=[]), \
                 patch.object(worker, "_vscode_windows_candidates", return_value=[]), \
                 patch.object(worker, "_npm_windows_candidates", return_value=[npm]), \
                 patch.object(worker, "_is_executable", return_value=True), \
                 patch.object(worker, "_supports_required_flags", return_value=False):
                with self.assertRaisesRegex(worker.WorkerError, "required flags"):
                    worker.find_cli()

    def test_supports_required_flags_checks_exec_help(self):
        good_help = " ".join(worker.REQUIRED_EXEC_FLAGS)
        bad_help = " ".join(f for f in worker.REQUIRED_EXEC_FLAGS if f != "--sandbox")
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, good_help, "")):
            self.assertTrue(worker._supports_required_flags(Path("codex.exe")))
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, bad_help, "")):
            self.assertFalse(worker._supports_required_flags(Path("codex.exe")))


if __name__ == "__main__":
    unittest.main()
