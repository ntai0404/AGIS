"""Thin wrapper to delegate a task to local Codex CLI (exec) in workspace-write mode."""

import argparse
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tomllib


class WorkerError(Exception):
    """Raised when Codex CLI cannot be resolved or fails to complete."""


REQUIRED_EXEC_FLAGS = ("--sandbox", "--skip-git-repo-check", "--json")
OPENAI_CODEX_PUBLISHER_ID = "2p2nqsd0c76g0"


def _version_key(text):
    return tuple(int(part) for part in re.findall(r"\d+", text))


def _is_executable(path):
    return path.is_absolute() and path.is_file() and os.access(path, os.X_OK)


def _supports_required_flags(path):
    try:
        proc = subprocess.run(
            [str(path), "exec", "--help"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    if proc.returncode != 0:
        return False
    help_text = proc.stdout
    return all(re.search(rf"(?<!\S){re.escape(flag)}(?!\S)", help_text) for flag in REQUIRED_EXEC_FLAGS)


def _windows_arch():
    machine = platform.machine().lower()
    if machine in ("amd64", "x86_64"):
        return ("x64", "windows-x86_64", "x86_64-pc-windows-msvc")
    if machine in ("arm64", "aarch64"):
        return ("arm64", "windows-aarch64", "aarch64-pc-windows-msvc")
    return None


def _desktop_windows_candidates(arch):
    pattern = re.compile(
        rf"^OpenAI\.Codex_(\d+(?:\.\d+)*)_{re.escape(arch)}__{OPENAI_CODEX_PUBLISHER_ID}$",
        re.IGNORECASE,
    )
    appx = []
    try:
        import winreg
        reg_path = r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\Repository\Packages"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path) as key:
            index = 0
            while True:
                try:
                    name = winreg.EnumKey(key, index)
                    index += 1
                except OSError:
                    break
                match = pattern.fullmatch(name)
                if not match:
                    continue
                try:
                    with winreg.OpenKey(key, name) as sub:
                        root, _ = winreg.QueryValueEx(sub, "PackageRootFolder")
                    appx.append((_version_key(match.group(1)), Path(root) / "app" / "resources" / "codex.exe"))
                except OSError:
                    continue
    except OSError:
        return []
    return [path for _, path in sorted(appx, key=lambda item: item[0], reverse=True)]


def _vscode_windows_candidates(arch, bin_dir):
    try:
        ext_root = Path.home() / ".vscode" / "extensions"
    except RuntimeError:
        return []
    if not ext_root.is_dir():
        return []
    pattern = re.compile(rf"^openai\.chatgpt-(\d+(?:\.\d+)*)-win32-{re.escape(arch)}$", re.IGNORECASE)
    vscode = []
    try:
        entries = list(ext_root.iterdir())
    except OSError:
        return []
    for entry in entries:
        match = pattern.fullmatch(entry.name)
        if match and entry.is_dir():
            vscode.append((_version_key(match.group(1)), entry / "bin" / bin_dir / "codex.exe"))
    return [path for _, path in sorted(vscode, key=lambda item: item[0], reverse=True)]


def _npm_windows_candidates(arch, triple):
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return []
    candidate = (
        Path(appdata) / "npm" / "node_modules" / "@openai" / "codex" / "node_modules"
        / "@openai" / f"codex-win32-{arch}" / "vendor" / triple / "bin" / "codex.exe"
    )
    return [candidate]


def _installed_windows_cli():
    arch_info = _windows_arch()
    if not arch_info:
        return
    arch, bin_dir, triple = arch_info
    for source in (
        lambda: _desktop_windows_candidates(arch),
        lambda: _vscode_windows_candidates(arch, bin_dir),
        lambda: _npm_windows_candidates(arch, triple),
    ):
        for candidate in source():
            yield candidate


def find_cli():
    # Resolve an explicit override, PATH executable, or locally installed Codex/ChatGPT CLI on Windows.
    override = os.environ.get("CODEX_CLI_PATH")
    if override:
        candidate = Path(override)
        if not _is_executable(candidate):
            raise WorkerError("Codex executable missing at CODEX_CLI_PATH.")
        if not _supports_required_flags(candidate):
            raise WorkerError("Codex CLI at CODEX_CLI_PATH lacks required flags.")
        return str(candidate)

    saw_incompatible = False
    name = "codex.exe" if os.name == "nt" else "codex"
    for directory in os.get_exec_path():
        candidate = Path(directory) / name
        if _is_executable(candidate):
            if _supports_required_flags(candidate):
                return str(candidate)
            saw_incompatible = True

    if os.name == "nt":
        for candidate in _installed_windows_cli():
            if _is_executable(candidate):
                if _supports_required_flags(candidate):
                    return str(candidate)
                saw_incompatible = True

    if saw_incompatible:
        raise WorkerError("Installed Codex CLI lacks required flags. Update Codex CLI.")
    raise WorkerError("Codex executable missing from PATH or local Codex/ChatGPT installation.")


def read_prompt(raw):
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise WorkerError("Invalid UTF-8 input.") from None
    if not text.strip():
        raise WorkerError("A nonempty prompt or JSON task is required.")
    try:
        parsed = json.loads(text)
    except ValueError:
        return text
    if isinstance(parsed, dict) and "task" in parsed:
        task = parsed.get("task")
        if not isinstance(task, str) or not task.strip():
            raise WorkerError("A nonempty task string is required.")
        if "input" not in parsed or parsed["input"] is None:
            return task
        data = json.dumps(parsed["input"], ensure_ascii=False)
        return f"{task}\n\nInput:\n{data}"
    return text


def _read_codex_config():
    try:
        home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
        return tomllib.loads((home / "config.toml").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RuntimeError):
        return {}


def choose_model(override):
    if override is not None:
        model = override.strip()
        if not model or model.startswith("-") or any(ch.isspace() for ch in model):
            raise WorkerError("Invalid --model value.")
        return model
    model = _read_codex_config().get("model")
    if isinstance(model, str) and model.strip():
        return model.strip()
    return None


def choose_effort(override):
    if override is not None:
        effort = override.strip().lower()
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", effort):
            raise WorkerError("Invalid --effort value.")
        return effort, True
    effort = _read_codex_config().get("model_reasoning_effort")
    if isinstance(effort, str) and effort.strip():
        return effort.strip().lower(), False
    return None, False


def command(executable, model, sandbox, effort=None):
    flags = [executable, "--ask-for-approval", "never", "exec", "--sandbox", sandbox,
             "--skip-git-repo-check", "--json"]
    if model:
        flags.extend(["--model", model])
    if effort:
        flags.extend(["-c", f'model_reasoning_effort="{effort}"'])
    flags.append("-")
    return flags


def final_text(stream):
    final_answers = []
    all_messages = []
    failure_msg = None
    for line in stream.splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line.decode("utf-8"))
        except (ValueError, RecursionError):
            continue
        if not isinstance(event, dict):
            continue
        kind = event.get("type")
        if kind == "item.completed":
            item = event.get("item")
            if isinstance(item, dict) and item.get("type") == "agent_message":
                text = item.get("text")
                if isinstance(text, str) and text.strip():
                    all_messages.append(text)
                    if item.get("phase") in (None, "final_answer"):
                        final_answers.append(text)
        elif kind in ("turn.failed", "error"):
            err = event.get("error") or event.get("message")
            if isinstance(err, dict):
                failure_msg = err.get("message") or str(err)
            elif isinstance(err, str):
                failure_msg = err
    if failure_msg:
        raise WorkerError(f"Codex failed: {failure_msg}")
    chosen = final_answers[-1] if final_answers else (all_messages[-1] if all_messages else None)
    if not chosen:
        raise WorkerError("No final response from Codex.")
    return chosen


def invoke(model, prompt, cwd, sandbox, effort=None):
    args = command(find_cli(), model, sandbox, effort=effort)
    try:
        proc = subprocess.run(
            args, input=prompt.encode("utf-8"), cwd=str(cwd), capture_output=True,
        )
    except OSError as exc:
        raise WorkerError(f"Could not run Codex: {exc}") from None
    if proc.returncode:
        detail = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
        hint = detail[-1] if detail else f"exit {proc.returncode}"
        raise WorkerError(f"Codex exit {proc.returncode}: {hint}")
    return final_text(proc.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--model", help="Model override. Defaults to Codex config.toml.")
    parser.add_argument("--effort", help="Reasoning effort override (e.g. low, medium, high, xhigh).")
    parser.add_argument("--cwd", type=Path, help="Working directory for Codex. Defaults to current directory.")
    parser.add_argument(
        "--sandbox", default="workspace-write",
        choices=("read-only", "workspace-write", "danger-full-access"),
        help="Codex sandbox mode. Defaults to workspace-write.",
    )
    parser.add_argument("--prompt", help="Direct UTF-8 prompt string (avoids stdin blocking).")
    parser.add_argument("--prompt-file", type=Path, help="Read UTF-8 prompt or JSON task from file (avoids stdin/quoting issues).")
    parser.add_argument("--check", action="store_true", help="Probe Codex CLI binary, model, effort, and built-in skills without reading stdin.")
    parser.add_argument("--run", action="store_true", help="Send the prompt. Without this flag, validate only.")
    args = parser.parse_args()
    cwd = (args.cwd or Path.cwd()).resolve()
    if not cwd.is_dir():
        raise WorkerError(f"Working directory does not exist: {cwd}")
    if args.prompt is not None and args.prompt_file is not None:
        raise WorkerError("Specify at most one of --prompt and --prompt-file.")

    model = choose_model(args.model)
    effort, effort_explicit = choose_effort(args.effort)
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    has_imagegen = (home / "skills" / ".system" / "imagegen" / "SKILL.md").is_file()

    # Probe mode (when --check is set, or when --run is omitted and no prompt is supplied via flags):
    # NEVER read from sys.stdin here because non-TTY subprocess pipes (like agent tool runners)
    # often keep stdin open without EOF, which would hang bare probe calls indefinitely.
    if args.check or (not args.run and args.prompt is None and args.prompt_file is None):
        cli_path = find_cli()
        reply = {
            "status": "ready",
            "cli": cli_path,
            "model": model,
            "effort": effort,
            "cwd": str(cwd),
            "sandbox": args.sandbox,
            "capabilities": {"builtin_imagegen": has_imagegen},
        }
        sys.stdout.buffer.write((json.dumps(reply, ensure_ascii=False) + "\n").encode("utf-8"))
        return

    if args.prompt is not None:
        prompt = read_prompt(args.prompt.encode("utf-8"))
    elif args.prompt_file is not None:
        if not args.prompt_file.is_file():
            raise WorkerError(f"Prompt file does not exist: {args.prompt_file}")
        prompt = read_prompt(args.prompt_file.read_bytes())
    else:
        if sys.stdin.isatty():
            raise WorkerError("Provide --prompt, --prompt-file, or pipe a UTF-8 prompt through stdin.")
        prompt = read_prompt(sys.stdin.buffer.read())

    reply = {
        "status": "ready",
        "model": model,
        "effort": effort,
        "cwd": str(cwd),
        "sandbox": args.sandbox,
        "capabilities": {"builtin_imagegen": has_imagegen},
    }
    if args.run:
        reply.update(status="completed", result=invoke(model, prompt, cwd, args.sandbox,
                                                       effort=effort if effort_explicit else None))
    sys.stdout.buffer.write((json.dumps(reply, ensure_ascii=False) + "\n").encode("utf-8"))


if __name__ == "__main__":
    try:
        main()
    except WorkerError as exc:
        print(f"codex-worker: {exc}", file=sys.stderr)
        sys.exit(1)
