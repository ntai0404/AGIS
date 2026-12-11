"""Reject private workspace entries in the parent Git index before publication."""

import subprocess


def git(*args):
    return subprocess.check_output(["git", *args])


def main():
    ignored = git("ls-files", "--cached", "--ignored", "--exclude-from=.gitignore", "-z")
    empty = subprocess.check_output(["git", "hash-object", "--stdin"], input=b"").strip()
    for entry in git("ls-files", "--stage", "-z").split(b"\0"):
        if not entry:
            continue
        metadata, path = entry.split(b"\t", 1)
        if path == b"projects/.gitkeep" and metadata.split() == [b"100644", empty, b"0"]:
            continue
        if path.lower().split(b"/", 1)[0] in (b"management", b"projects"):
            print("FAIL: remove product assets from the AGIS index with git rm --cached.")
            return 1
    if ignored:
        print("FAIL: the AGIS index contains paths outside the .gitignore allowlist.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
