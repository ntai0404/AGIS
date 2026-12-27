"""Check the AGIS index, bind a management document to a repository, or prepare its update."""

import argparse
import hashlib
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import quote

from check_onboarding import is_directory_link


SLUG = r"[a-zA-Z0-9][a-zA-Z0-9_-]*"
PART = r"[a-zA-Z0-9_][a-zA-Z0-9._-]*"
HOST = r"(github\.com|gitlab\.com|bitbucket\.org)"
MARKER = "# public-management "
FILE_MARKER = "# shared-management-file "
DOC = r"[a-zA-Z0-9][a-zA-Z0-9._-]*\.md"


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


def document_key(slug, asset):
    if (not re.fullmatch(SLUG, slug) or not re.fullmatch(DOC, asset)
            or Path(slug).is_reserved() or Path(asset).is_reserved()):
        raise ValueError("Select a project slug and a direct Markdown document.")
    return f"agis-share.{slug}/{asset}.route"


def file_rules(slug, asset):
    return [f"{FILE_MARKER}{slug} {asset}", f"!/management/{slug}/", f"!/management/{slug}/{asset}"]


def approved_files(ignore):
    files = set()
    lines = ignore.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(FILE_MARKER):
            slug, asset = line[len(FILE_MARKER):].split()
            document_key(slug, asset)
            if lines[i:i + 3] != file_rules(slug, asset):
                raise ValueError("Invalid public document declaration.")
            files.add((slug, asset))
    return files


def saved_route(slug, asset):
    result = subprocess.run(["git", "config", "--local", "--get", document_key(slug, asset)],
                            capture_output=True, check=False)
    if result.returncode == 1:
        return None
    result.check_returncode()
    return json.loads(result.stdout)


def save_route(slug, asset, route):
    git("config", "--local", document_key(slug, asset), json.dumps(route))


def verify_destination(url, public):
    if public:
        if is_public(url):
            return
    else:
        host, repo = url.removeprefix("https://").split("/", 1)
        if host in ("github.com", "gitlab.com"):
            if host == "github.com":
                cli, endpoint, identity = "gh", "repos/" + repo, "full_name"
            else:
                cli, endpoint, identity = "glab", "projects/" + quote(repo, safe=""), "path_with_namespace"
            data = json.loads(subprocess.check_output(
                [cli, "api", "--hostname", host, endpoint], stderr=subprocess.DEVNULL))
            if isinstance(data, dict) and str(data.get(identity)).lower() == repo and data.get("visibility") == "private":
                return
        elif host == "bitbucket.org" and os.environ.get("BITBUCKET_ACCESS_TOKEN"):
            connection = HTTPSConnection("api.bitbucket.org", timeout=10)
            try:
                connection.request("GET", "/2.0/repositories/" + repo, headers={
                    "Authorization": "Bearer " + os.environ["BITBUCKET_ACCESS_TOKEN"]})
                response = connection.getresponse()
                if response.status == 200:
                    data = json.loads(response.read(256 * 1024))
                    if isinstance(data, dict) and str(data.get("full_name")).lower() == repo and data.get("is_private") is True:
                        return
            finally:
                connection.close()
    raise ValueError("Destination identity or authorized visibility could not be verified.")


def validate_route(route):
    if remotes(Path(route["source"])).get(route["source_remote"]) != route["source_url"]:
        raise ValueError("The selected source repository has changed.")
    checkout = Path(route["checkout"])
    remote = route["target_remote"]
    if remotes(checkout).get(remote) != route["target_url"]:
        raise ValueError("The selected destination repository has changed.")
    urls = git("-C", checkout, "remote", "get-url", "--push", "--all", remote).decode().splitlines()
    if [canonical_url(url) for url in urls] != [route["target_url"]]:
        raise ValueError("The destination push URL differs from the selected repository.")
    if git("-C", checkout, "branch", "--show-current").decode().strip() != route["branch"]:
        raise ValueError("Check out the authorized destination branch.")
    verify_destination(route["target_url"], route["public"])


def shared_on_agis(slug, asset):
    path = f"management/{slug}/{asset}"
    result = subprocess.run(["git", "check-ignore", "--no-index", "-q", "--", path])
    if result.returncode not in (0, 1):
        result.check_returncode()
    return result.returncode == 1 or bool(git("ls-files", "--", path))


def bind(slug, remote, source, target, target_remote, asset, public):
    document_key(slug, asset)
    operating = (source or Path("projects") / slug).absolute()
    checkout = {"agis": Path.cwd(), "source": operating}.get(target, Path(target).absolute())
    target_remote = target_remote or (remote if target == "source" else "origin")
    src = remotes(operating).get(remote)
    dst = remotes(checkout).get(target_remote)
    if not src or not dst:
        raise ValueError("Select the actual source and destination Git remotes.")
    agis = checkout.resolve() == Path.cwd().resolve()
    if agis and not public:
        raise ValueError("Explicitly authorize this document for the public AGIS repository.")
    if not agis and dst in remotes(Path.cwd()).values():
        raise ValueError("Select agis to prepare a document for the AGIS repository.")
    if not agis and shared_on_agis(slug, asset):
        raise ValueError("Remove the previous AGIS sharing rule and index entry before switching destinations.")
    branch = git("-C", checkout, "branch", "--show-current").decode().strip()
    if not branch:
        raise ValueError("Select a destination branch before configuring sharing.")
    route = dict(source=str(operating), source_remote=remote, source_url=src,
                 checkout=str(checkout), target_remote=target_remote, target_url=dst,
                 branch=branch, public=public, agis=agis)
    validate_route(route)
    old = saved_route(slug, asset)
    if old and all(old.get(k) == v for k, v in route.items()):
        return
    save_route(slug, asset, route)


def safe_document(root, slug, asset):
    path = root
    for part in ("management", slug, asset):
        path = path / part
        if os.path.lexists(path) and is_directory_link(path):
            raise ValueError("A management document path traverses a link.")
        if (path / ".git").exists():
            raise ValueError("A management document path crosses a nested repository.")
    return path


def prepare(slug, asset):
    route = saved_route(slug, asset)
    if route is None:
        tracked = git("show", ":.gitignore").decode("utf-8")
        legacy = declarations(tracked).get(slug.lower())
        if legacy and slug == legacy[0]:
            verify_source(slug, legacy[1])
            print(f"AGIS: management/{slug}/{asset}")
            return
        raise ValueError("No sharing destination is configured. Keep the document local.")
    validate_route(route)
    src = safe_document(Path.cwd(), slug, asset)
    content = src.read_bytes()
    dst = safe_document(Path(route["checkout"]), slug, asset)
    if route["agis"]:
        path = Path(".gitignore")
        ignore = path.read_text(encoding="utf-8")
        if (slug, asset) not in approved_files(ignore) and slug.lower() not in declarations(ignore):
            with path.open("a", encoding="utf-8") as stream:
                stream.write("\n" + "\n".join(file_rules(slug, asset)) + "\n")
    else:
        if shared_on_agis(slug, asset):
            raise ValueError("The external document is also enabled for sharing on AGIS.")
        previous = dst.read_bytes() if dst.exists() else None
        if previous != content:
            if git("-C", route["checkout"], "diff", "--cached", "--name-only", "--",
                   f"management/{slug}/{asset}"):
                raise ValueError("Destination document has staged changes. Review them before preparing.")
            if previous is None and route.get("last"):
                raise ValueError("Destination document was removed. Review the deletion before preparing.")
            if previous is not None and hashlib.sha256(previous).hexdigest() != route.get("last"):
                raise ValueError("Destination document differs. Reconcile both copies before preparing.")
            dst.parent.mkdir(parents=True, exist_ok=True)
            fd, name = tempfile.mkstemp(dir=dst.parent)
            tmp = Path(name)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(content)
                os.replace(tmp, dst)
            finally:
                tmp.unlink(missing_ok=True)
        digest = hashlib.sha256(content).hexdigest()
        if digest != route.get("last"):
            route["last"] = digest
            save_route(slug, asset, route)
    print(f"Prepared {dst} for {route['target_remote']} on {route['branch']}.")


def remotes(source):
    if (not source.is_dir() or is_directory_link(source)
            or not (source / ".git").is_dir() or is_directory_link(source / ".git")):
        raise ValueError("Select the root of the operating product repository.")
    probe = subprocess.run(["git", "-C", str(source), "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, check=False)
    if probe.returncode != 0:
        if "dubious ownership" in (probe.stderr or "").lower():
            resolved = source.resolve().as_posix()
            raise ValueError(
                f"Git rejected {source} due to dubious ownership. "
                f"Run: git config --global --add safe.directory '{resolved}'"
            )
        raise ValueError("Select the root of the operating product repository.")
    if Path(probe.stdout.strip()).resolve() != source.resolve():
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


def unshare(slug, asset):
    key = document_key(slug, asset)
    path = Path(".gitignore")
    raw = path.read_bytes()
    newline = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").splitlines()
    target_file = file_rules(slug, asset)
    legacy = declarations("\n".join(lines)).get(slug.lower())
    target_legacy = sharing_rules(*legacy) if legacy and legacy[0] == slug else None
    removed_legacy = False
    kept = []
    index = 0
    while index < len(lines):
        if lines[index:index + 3] == target_file:
            if kept and kept[-1] == "":
                kept.pop()
            index += 3
            continue
        if target_legacy and lines[index:index + 3] == target_legacy:
            if kept and kept[-1] == "":
                kept.pop()
            removed_legacy = True
            index += 3
            continue
        kept.append(lines[index])
        index += 1
    while kept and kept[-1] == "":
        kept.pop()
    updated = (newline.join(kept) + (newline if raw.endswith((b"\n", b"\r\n")) else "")).encode("utf-8")
    if updated != raw:
        path.write_bytes(updated)
    if removed_legacy:
        git("rm", "-q", "--cached", "--ignore-unmatch", "-r", "--", f"management/{slug}/")
    else:
        git("rm", "-q", "--cached", "--ignore-unmatch", "--", f"management/{slug}/{asset}")
    result = subprocess.run(["git", "config", "--local", "--unset", key],
                            capture_output=True, check=False)
    if result.returncode not in (0, 5):
        result.check_returncode()
    print(f"Unshared management/{slug}/{asset} from AGIS (kept local). Stage .gitignore before committing.")


def check_index():
    ignored = git("ls-files", "--cached", "--ignored", "--exclude-from=.gitignore", "-z")
    staged_ignore = git("show", ":.gitignore").decode("utf-8")
    sources = declarations(staged_ignore)
    files = approved_files(staged_ignore)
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
        if len(parts) == 3 and parts[0] == "management":
            slug, asset = parts[1:]
            declaration = sources.get(slug.lower())
            mode, _, stage = metadata.split()
            allowed = (slug, asset) in files or (declaration and slug == declaration[0])
            if allowed and asset.endswith(".md") and not asset.startswith(".") and mode == b"100644" and stage == b"0":
                route = saved_route(slug, asset) if re.fullmatch(DOC, asset) else None
                if route and not route["agis"]:
                    raise ValueError("This document is assigned to an external sharing destination.")
                if route:
                    validate_route(route)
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
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--share", nargs=2, metavar=("PROJECT", "REMOTE"))
    action.add_argument("--bind", nargs=2, metavar=("PROJECT", "SOURCE_REMOTE"))
    action.add_argument("--prepare", metavar="PROJECT")
    action.add_argument("--unshare", metavar="PROJECT")
    parser.add_argument("--source", type=Path, help="operating checkout when the project is outside AGIS")
    parser.add_argument("--to", help="agis, source, or the chosen destination checkout")
    parser.add_argument("--target-remote")
    parser.add_argument("--asset", default="SPEC.md")
    parser.add_argument("--public", action="store_true", help="authorize the named document for a public target")
    args = parser.parse_args(argv)
    try:
        if Path(os.fsdecode(git("rev-parse", "--show-toplevel")).strip()).resolve() != Path.cwd().resolve():
            raise ValueError("Run this command from the AGIS repository root.")
        if args.bind:
            if not args.to:
                parser.error("--bind requires --to")
            bind(*args.bind, args.source, args.to, args.target_remote, args.asset, args.public)
            return 0
        if args.to or args.target_remote or args.public:
            parser.error("Destination options require --bind")
        if args.prepare:
            if args.source:
                parser.error("--prepare uses the configured source")
            prepare(args.prepare, args.asset)
            return 0
        if args.unshare:
            if args.source:
                parser.error("--unshare does not take --source")
            unshare(args.unshare, args.asset)
            return 0
        if args.asset != "SPEC.md":
            parser.error("--asset requires --bind, --prepare, or --unshare")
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
