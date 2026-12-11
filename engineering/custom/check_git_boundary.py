"""Check the AGIS index or enable management sharing for a verified public source."""

import argparse
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import quote

from check_onboarding import is_directory_link


SLUG = r"[a-zA-Z0-9][a-zA-Z0-9_-]*"
PART = r"[a-zA-Z0-9_][a-zA-Z0-9._-]*"
HOST = r"(github\.com|gitlab\.com|bitbucket\.org)"
MARKER = "# public-management "


def git(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.DEVNULL)


def canonical_url(remote):
    # Convert Git's scp-like SSH form before matching ordinary clone URLs.
    remote = re.sub(rf"^git@{HOST}:", r"ssh://git@\1/", remote, flags=re.IGNORECASE)
    match = re.fullmatch(
        rf"(?:https://|ssh://git@){HOST}/({PART}(?:/{PART})+)/?",
        remote, flags=re.IGNORECASE | re.ASCII,
    )
    if not match:
        return None
    host, repo = match[1].lower(), match[2].lower().removesuffix(".git")
    if host != "gitlab.com" and repo.count("/") != 1:
        return None
    return f"https://{host}/{repo}"


def github_public_git(repo):
    # Public GitHub clone URLs advertise upload-pack without a login. Read only
    # the protocol header, since refs and objects are unnecessary for this check.
    mime = "application/x-git-upload-pack-advertisement"
    header = b"001e# service=git-upload-pack\n0000"
    connection = HTTPSConnection("github.com", timeout=10)
    try:
        connection.request("GET", f"/{repo}.git/info/refs?service=git-upload-pack",
                           headers={"User-Agent": "AGIS", "Accept": mime})
        response = connection.getresponse()
        return (response.status == 200 and response.getheader("Content-Type", "").lower() == mime
                and response.read(len(header)) == header)
    finally:
        connection.close()


def is_public(url):
    host, repo = url.removeprefix("https://").split("/", 1)
    if host == "github.com":
        api, path, name = "api.github.com", "/repos/" + repo, "full_name"
    elif host == "gitlab.com":
        api, path, name = host, "/api/v4/projects/" + quote(repo, safe=""), "path_with_namespace"
    elif host == "bitbucket.org":
        api, path, name = "api.bitbucket.org", "/2.0/repositories/" + repo, "full_name"
    else:
        return False
    connection = HTTPSConnection(api, timeout=10)
    try:
        connection.request("GET", path, headers={"User-Agent": "AGIS", "Accept": "application/json"})
        response = connection.getresponse()
        if host == "github.com" and (response.status == 429 or (
                response.status == 403 and response.getheader("X-RateLimit-Remaining") == "0")):
            return github_public_git(repo)
        if response.status != 200:
            return False
        metadata = json.loads(response.read(256 * 1024))
        if not isinstance(metadata, dict) or str(metadata.get(name)).lower() != repo:
            return False
        if host == "bitbucket.org":
            return metadata.get("is_private") is False
        return metadata.get("visibility") == "public"
    finally:
        connection.close()


def sharing_rules(slug, url):
    return [f"{MARKER}{slug} {url}", f"!/management/{slug}/", f"!/management/{slug}/*.md"]


def declarations(ignore):
    sources = {}
    lines = ignore.splitlines()
    for index, line in enumerate(lines):
        if line.startswith(MARKER):
            parts = line[len(MARKER):].split(" ")
            if len(parts) != 2:
                raise ValueError("Malformed public-management declaration.")
            slug, url = parts
            if (not re.fullmatch(SLUG, slug) or Path(slug).is_reserved()
                    or canonical_url(url) != url or slug.lower() in sources
                    or lines[index:index + 3] != sharing_rules(slug, url)):
                raise ValueError("Invalid or duplicate public-management declaration.")
            sources[slug.lower()] = (slug, url)
    return sources


def remotes(source):
    if (not source.is_dir() or is_directory_link(source)
            or not (source / ".git").is_dir() or is_directory_link(source / ".git")
            or Path(os.fsdecode(git("-C", source, "rev-parse", "--show-toplevel")).strip()).resolve()
            != source.resolve()):
        raise ValueError("Select the root of the operating product repository.")
    result = {}
    for name in git("-C", source, "remote").decode().splitlines():
        if re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/-]*", name):
            value = git("-C", source, "remote", "get-url", name).decode().strip()
            result[name] = canonical_url(value)
    return result


def verify_source(slug, url):
    project = Path("projects") / slug
    if os.path.lexists(project) and (is_directory_link(project.parent) or url not in remotes(project).values()):
        raise ValueError("The workspace remote differs from the public-management source.")
    if not is_public(url):
        raise ValueError("Public visibility and source identity could not be verified. Keep management local.")


def share(slug, remote, source):
    if not re.fullmatch(SLUG, slug) or Path(slug).is_reserved():
        raise ValueError("Invalid project name.")
    operating = source if source is not None else Path("projects") / slug
    url = remotes(operating).get(remote)
    if not url:
        raise ValueError("Select the product's source remote on a supported host.")
    verify_source(slug, url)
    path = Path(".gitignore")
    ignore = path.read_bytes()
    previous = declarations(ignore.decode("utf-8")).get(slug.lower())
    if previous is not None:
        if previous != (slug, url):
            raise ValueError("A different source is already declared. Review the existing management documents.")
        return
    newline = b"\r\n" if b"\r\n" in ignore else b"\n"
    block = newline.join(line.encode() for line in sharing_rules(slug, url))
    with path.open("ab") as stream:
        stream.write(newline + block + newline)


def check_index():
    ignored = git("ls-files", "--cached", "--ignored", "--exclude-from=.gitignore", "-z")
    sources = declarations(git("show", ":.gitignore").decode("utf-8"))
    for slug, url in sources.values():
        verify_source(slug, url)
    empty = subprocess.check_output(["git", "hash-object", "--stdin"], input=b"").strip()
    for entry in git("ls-files", "--stage", "-z").split(b"\0"):
        if not entry:
            continue
        metadata, path = entry.split(b"\t", 1)
        if path == b"projects/.gitkeep" and metadata.split() == [b"100644", empty, b"0"]:
            continue
        parts = os.fsdecode(path).split("/")
        if len(parts) == 3 and parts[0] == "management" and parts[1].lower() in sources:
            slug, _ = sources[parts[1].lower()]
            mode, _, stage = metadata.split()
            if (parts[1] == slug and parts[2].endswith(".md") and not parts[2].startswith(".")
                    and mode == b"100644" and stage == b"0"):
                continue
        if path.lower().split(b"/", 1)[0] in (b"management", b"projects"):
            print("FAIL: remove product assets from the AGIS index with git rm --cached.")
            return 1
    if ignored:
        print("FAIL: the AGIS index contains paths outside the .gitignore allowlist.")
        return 1
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--share", nargs=2, metavar=("PROJECT", "REMOTE"))
    parser.add_argument("--source", type=Path, help="operating checkout when the project is outside AGIS")
    args = parser.parse_args(argv)
    try:
        if args.share:
            share(*args.share, args.source)
            return 0
        if args.source:
            parser.error("--source requires --share")
        return check_index()
    except ValueError as error:
        print(f"FAIL: {error}")
    except (OSError, HTTPException, subprocess.CalledProcessError):
        print("FAIL: the staged Git boundary or public source could not be verified.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
