import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request


REPOSITORIES = {
    "infiniti": "zaomi/android_device_oneplus_infiniti-AERA",
    "art": "zaomi/android_device_oneplus_art-AERA",
}


def request(path, data=None, authenticated=False, method=None):
    values = dict(data or {})
    if authenticated:
        values["access_token"] = os.environ["GITEE_TOKEN"]
    body = urllib.parse.urlencode(values).encode() if data is not None else None
    url = "https://gitee.com/api/v5/" + path
    query = urllib.parse.urlencode(values) if body is None else ""
    if query:
        url += "?" + query
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, method=method), timeout=45) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404 and data is None:
            return None
        detail = error.read().decode("utf-8", "replace")
        detail = detail.replace(os.environ.get("GITEE_TOKEN", "\0"), "[REDACTED]")
        raise RuntimeError("Gitee request failed with HTTP " + str(error.code) + ": " + detail[:1200]) from None


def git(directory, *arguments, data=None, authenticated=False):
    environment = os.environ.copy()
    environment["GIT_TERMINAL_PROMPT"] = "0"
    command = ["git", "-C", str(directory), "-c", "credential.helper=", "-c", "http.version=HTTP/1.1"]
    if authenticated:
        command += ["-c", 'credential.helper=!f() { printf "username=zaomi\\npassword=%s\\n" "$GITEE_TOKEN"; }; f']
    result = subprocess.run(command + list(arguments), input=data, capture_output=True, env=environment, timeout=240)
    if result.returncode:
        output = result.stderr.decode("utf-8", "replace").replace(environment.get("GITEE_TOKEN", "\0"), "[REDACTED]")
        raise RuntimeError(output)
    return result.stdout


def ensure_art():
    repository = REPOSITORIES["art"]
    value = request("repos/" + repository)
    if value is None:
        value = request("repos/" + repository, authenticated=True)
    created = False
    if value is None:
        identity = request("user", authenticated=True)
        if identity is None or identity.get("login") != "zaomi":
            raise ValueError("The configured Gitee credential does not own the zaomi namespace")
        value = request("user/repos", {"name": repository.split("/")[1], "path": repository.split("/")[1],
                        "description": "AERA Recovery for OnePlus 16 art: source mirror and verified update assets",
                        "private": "false", "auto_init": "false"}, authenticated=True)
        created = True
    if value is not None and value.get("full_name", "").lower() == repository.lower() and value.get("private"):
        with tempfile.TemporaryDirectory(prefix="aera-art-mirror-") as temporary:
            directory = Path(temporary)
            git(directory, "init", "--quiet", "--initial-branch", "aera-art-17.0")
            git(directory, "remote", "add", "origin", f"https://gitee.com/{repository}.git")
            heads = git(directory, "ls-remote", "origin", "refs/heads/*", authenticated=True)
            if not heads.strip():
                git(directory, "config", "user.name", "ZAOMI")
                git(directory, "config", "user.email", "206011819+cvhhji@users.noreply.github.com")
                (directory / "README.md").write_text(
                    "# OnePlus 16 AERA Recovery\n\n"
                    "Source: https://github.com/cvhhji/android_device_oneplus_art-AERA\n\n"
                    "Verified updates are published on the aera-recovery-assets branch.\n",
                    encoding="utf-8")
                git(directory, "add", "README.md")
                git(directory, "commit", "--quiet", "-m", "Initialize the art recovery mirror")
                git(directory, "push", "origin", "HEAD:refs/heads/aera-art-17.0", authenticated=True)
        value = request("repos/" + repository, {"name": repository.split("/")[1], "private": "false"},
                        authenticated=True, method="PATCH")
    if value is None or value.get("full_name", "").lower() != repository.lower() or value.get("private"):
        safe = {key: value.get(key) for key in ("id", "full_name", "path", "html_url", "private", "public")} if isinstance(value, dict) else {}
        raise ValueError("The art Gitee mirror identity differs: " + json.dumps(safe))
    return {"repository": repository, "public": True, "created": created, "url": value["html_url"]}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def publish(directory, branch, files, repository):
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", branch) or ".." in branch:
        raise ValueError("Invalid mirror branch")
    if directory.exists():
        raise ValueError("The mirror staging checkout must be new")
    directory.mkdir(parents=True)
    git(directory, "init", "--quiet", "--initial-branch", branch)
    git(directory, "config", "user.name", "ZAOMI")
    git(directory, "config", "user.email", "206011819+cvhhji@users.noreply.github.com")
    git(directory, "config", "core.autocrlf", "false")
    url = f"https://gitee.com/{repository}.git"
    git(directory, "remote", "add", "origin", url)
    refs = git(directory, "ls-remote", "origin", "refs/heads/" + branch).decode().split()
    parent = refs[0] if refs else None
    if parent:
        git(directory, "fetch", "--depth=1", "origin", "refs/heads/" + branch)
        git(directory, "checkout", "--quiet", "-B", branch, "FETCH_HEAD")
    listed = git(directory, "ls-files", "-z").decode().split("\0")
    wanted = {path.name for path in files}
    if len(wanted) != len(files) or not files:
        raise ValueError("Mirror asset names must be unique")
    for path in files:
        if not path.is_file() or path.stat().st_size > 50000000:
            raise ValueError("Mirror asset is missing or exceeds the Gitee file size limit")
    for name in filter(None, listed):
        path = directory / name
        if name not in wanted:
            if path.parent.resolve() != directory.resolve() or not path.is_file():
                raise ValueError("Unexpected nested file in the mirror asset branch")
            path.unlink()
    for path in files:
        (directory / path.name).write_bytes(path.read_bytes())
    git(directory, "add", "--all")
    git(directory, "add", "--renormalize", "--all")
    for path in files:
        staged = git(directory, "show", ":" + path.name)
        if hashlib.sha256(staged).hexdigest() != digest(path):
            raise ValueError("Mirror index differs from the verified source asset")
    changed = bool(git(directory, "diff", "--cached", "--name-only").strip())
    if changed:
        git(directory, "commit", "--quiet", "-m", "Publish verified AERA update assets")
    commit = git(directory, "rev-parse", "HEAD").decode().strip()
    pack = git(directory, "pack-objects", "--revs", "--stdout", "--delta-base-offset",
               data=(commit + "\n" + ("^" + parent + "\n" if parent else "")).encode())
    print(json.dumps({"repository": repository, "branch": branch, "parent": parent,
                      "commit": commit, "incremental_pack_bytes": len(pack), "files": len(files)}), flush=True)
    if changed:
        git(directory, "push", "origin", "HEAD:refs/heads/" + branch, authenticated=True)
    remote = git(directory, "ls-remote", "origin", "refs/heads/" + branch).decode().split()[0]
    if remote != commit:
        raise ValueError("The remote mirror commit does not match the prepared commit")
    return {"repository": repository, "branch": branch, "parent": parent, "commit": commit,
            "incremental_pack_bytes": len(pack), "files": len(files), "fast_forward_only": True,
            "remote_commit_verified": True}


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("initialize-art")
    mirror = commands.add_parser("publish-assets")
    mirror.add_argument("target", choices=tuple(REPOSITORIES))
    mirror.add_argument("files", type=Path)
    mirror.add_argument("checkout", type=Path)
    mirror.add_argument("--report", type=Path, required=True)
    options = parser.parse_args()
    if options.action == "initialize-art":
        print(json.dumps(ensure_art(), ensure_ascii=False), flush=True)
    else:
        if options.target == "art":
            ensure_art()
        result = publish(options.checkout, "aera-recovery-assets", sorted(options.files.iterdir()),
                         REPOSITORIES[options.target])
        options.report.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
