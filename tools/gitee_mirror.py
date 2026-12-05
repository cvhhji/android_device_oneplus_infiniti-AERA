import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import uuid


REPOSITORIES = {
    "infiniti": "zaomi/android_device_oneplus_infiniti-AERA",
    "art": "zaomi/android_device_oneplus_art-AERA",
}
BATCH_BYTES = 8 * 1024 * 1024
PREFIX_BYTES = 8 * 1024 * 1024
MAX_PUSH_PACK_BYTES = 12 * 1024 * 1024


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
    command = ["git", "-C", str(directory), "-c", "credential.helper=", "-c", "http.version=HTTP/1.1",
               "-c", "http.postBuffer=524288000", "-c", "pack.window=50", "-c", "pack.depth=50"]
    if authenticated:
        command += ["-c", 'credential.helper=!f() { printf "username=zaomi\\npassword=%s\\n" "$GITEE_TOKEN"; }; f']
    pushing = bool(arguments) and arguments[0] == "push"
    arguments = ("push", "--progress", *arguments[1:]) if pushing else arguments
    try:
        result = subprocess.run(command + list(arguments), input=data, capture_output=True, env=environment,
                                timeout=900 if pushing else 240)
    except subprocess.TimeoutExpired as error:
        detail = (error.stderr or b"").decode("utf-8", "replace")
        detail = detail.replace(environment.get("GITEE_TOKEN", "\0"), "[REDACTED]")
        raise RuntimeError("Git operation timed out; inspect remote refs before retrying. " + detail[-2500:]) from None
    if result.returncode:
        output = result.stderr.decode("utf-8", "replace").replace(environment.get("GITEE_TOKEN", "\0"), "[REDACTED]")
        raise RuntimeError(output)
    if pushing:
        output = result.stderr.decode("utf-8", "replace").replace(environment.get("GITEE_TOKEN", "\0"), "[REDACTED]")
        print(output[-3500:], flush=True)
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


def remote_ref(directory, branch):
    value = git(directory, "ls-remote", "origin", "refs/heads/" + branch).decode().split()
    return value[0] if value else None


def publish_index(directory, branch, parent, message):
    changed = list(filter(None, git(directory, "diff", "--cached", "--name-only", "-z").decode().split("\0")))
    if not changed:
        if parent is None:
            raise ValueError("Cannot publish an empty mirror")
        return {"commit": parent, "batches": [], "incremental_pack_bytes": 0, "staging_ref_removed": True}
    expected_tree = git(directory, "write-tree").decode().strip()
    metadata = {"catalog.json", "catalog-nightly.json", "GITEE-SOURCE.json", "assets-manifest.txt"}
    changed.sort(key=lambda name: (name in metadata, name))
    batches, batch, size, prefixes = [], [], 0, {}
    for name in changed:
        path = directory / name
        amount = path.stat().st_size if path.is_file() else 0
        if amount > PREFIX_BYTES:
            if batch:
                batches.append({"names": batch})
                batch, size = [], 0
            mode = git(directory, "ls-files", "-s", "--", name).decode().split()[0]
            payload = git(directory, "show", ":" + name)
            prefixes[name] = {"mode": mode, "data": payload}
            end = PREFIX_BYTES
            while True:
                batches.append({"names": [name], "prefix_bytes": end})
                if end == len(payload):
                    break
                end = min(len(payload), end + min(PREFIX_BYTES, max(1, end // 2)))
            continue
        if batch and size + amount > BATCH_BYTES:
            batches.append({"names": batch})
            batch, size = [], 0
        batch.append(name)
        size += amount
    if batch:
        batches.append({"names": batch})
    git(directory, "read-tree", "HEAD" if parent else "--empty")
    staging = "aera-upload-" + uuid.uuid4().hex[:20]
    if remote_ref(directory, staging) is not None:
        raise ValueError("The unique upload staging branch already exists")
    print(json.dumps({"upload_staging_branch": staging, "target_branch": branch,
                      "target_parent": parent, "planned_batches": len(batches)}), flush=True)
    prepared = []
    previous = parent
    for index, batch in enumerate(batches, 1):
        names = batch["names"]
        if "prefix_bytes" in batch:
            name = names[0]
            prefix = prefixes[name]
            blob = git(directory, "hash-object", "-w", "--stdin", data=prefix["data"][:batch["prefix_bytes"]]).decode().strip()
            git(directory, "update-index", "--add", "--cacheinfo", prefix["mode"] + "," + blob + "," + name)
        else:
            git(directory, "add", "--all", "--", *names)
            normalizable = [name for name in names if (directory / name).is_file()]
            if normalizable:
                git(directory, "add", "--renormalize", "--", *normalizable)
        if not git(directory, "diff", "--cached", "--name-only").strip():
            continue
        git(directory, "commit", "--quiet", "-m", f"{message} ({index}/{len(batches)})")
        commit = git(directory, "rev-parse", "HEAD").decode().strip()
        pack = git(directory, "pack-objects", "--revs", "--thin", "--stdout", "--delta-base-offset",
                   data=(commit + "\n" + ("^" + previous + "\n" if previous else "")).encode())
        if len(pack) > MAX_PUSH_PACK_BYTES:
            raise ValueError("A mirror upload batch is too large; split its source files before publishing")
        record = {"batch": index, "commit": commit, "parent": previous, "files": len(names), "pack_bytes": len(pack)}
        if "prefix_bytes" in batch:
            record["prefix_bytes"] = batch["prefix_bytes"]
        prepared.append(record)
        previous = commit
    commit = git(directory, "rev-parse", "HEAD").decode().strip()
    if git(directory, "rev-parse", "HEAD^{tree}").decode().strip() != expected_tree:
        raise ValueError("The staged batches do not reconstruct the reviewed complete tree")
    total_pack_bytes = sum(item["pack_bytes"] for item in prepared)
    budget_text = os.environ.get("AERA_MIRROR_PACK_BUDGET_BYTES", "")
    if budget_text and (not budget_text.isdecimal() or int(budget_text) <= 0):
        raise ValueError("The mirror pack budget must be a positive byte count")
    print(json.dumps({"prepared_batches": len(prepared), "incremental_pack_bytes": total_pack_bytes,
                      "pack_budget_bytes": int(budget_text) if budget_text else None,
                      "verified_tree": expected_tree}), flush=True)
    if budget_text and total_pack_bytes > int(budget_text):
        raise ValueError("The complete mirror exceeds its verified capacity budget; nothing was uploaded")
    if remote_ref(directory, branch) != parent:
        raise ValueError("The published branch changed during preparation")
    uploaded = []
    for record in prepared:
        uploaded_commit = record["commit"]
        print(json.dumps(record), flush=True)
        try:
            git(directory, "push", "origin", uploaded_commit + ":refs/heads/" + staging, authenticated=True)
        except RuntimeError:
            if remote_ref(directory, staging) != uploaded_commit:
                raise
        if remote_ref(directory, staging) != uploaded_commit:
            raise ValueError("The uploaded batch commit differs from the staging branch")
        uploaded.append(record)
    current = remote_ref(directory, branch)
    if current not in (parent, commit):
        raise ValueError("The published branch changed during upload; refusing to replace its history")
    if current != commit:
        try:
            git(directory, "push", "origin", "HEAD:refs/heads/" + branch, authenticated=True)
        except RuntimeError:
            if remote_ref(directory, branch) != commit:
                raise
    if remote_ref(directory, branch) != commit:
        raise ValueError("The atomic mirror branch update did not match its prepared commit")
    if remote_ref(directory, staging) != commit:
        raise ValueError("The owned upload branch changed; refusing to remove it")
    git(directory, "push", "origin", ":refs/heads/" + staging, authenticated=True)
    if remote_ref(directory, staging) is not None:
        raise ValueError("The completed upload staging branch remains")
    return {"commit": commit, "batches": uploaded,
            "incremental_pack_bytes": sum(item["pack_bytes"] for item in uploaded),
            "verified_tree": expected_tree, "atomic_branch_update": True, "staging_ref_removed": True}


def publish_source(target, source, checkout, revision):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Source mirror requires an exact commit")
    if git(source, "rev-parse", "HEAD").decode().strip() != revision:
        raise ValueError("The checked out source differs from the requested commit")
    repository = REPOSITORIES[target]
    branch = "aera-16.0" if target == "infiniti" else "aera-art-17.0"
    url = f"https://gitee.com/{repository}.git"
    if target == "art":
        ensure_art()
    if target == "infiniti":
        refs = git(source, "ls-remote", url, "refs/heads/" + branch).decode().split()
        if len(refs) < 2:
            raise ValueError("The existing infiniti source branch is missing")
        parent = refs[0]
        git(source, "merge-base", "--is-ancestor", parent, revision)
        pack = git(source, "pack-objects", "--revs", "--stdout", "--delta-base-offset",
                   data=(revision + "\n^" + parent + "\n").encode())
        print(json.dumps({"source_parent": parent, "source_commit": revision,
                          "incremental_pack_bytes": len(pack)}), flush=True)
        if parent != revision:
            git(source, "push", url, revision + ":refs/heads/" + branch, authenticated=True)
        remote = git(source, "ls-remote", url, "refs/heads/" + branch).decode().split()[0]
        if remote != revision:
            raise ValueError("The infiniti source mirror commit differs")
        return {"source_commit": revision, "mirror_commit": remote, "source_parent": parent,
                "fast_forward_only": True, "incremental_pack_bytes": len(pack)}
    if checkout.exists():
        raise ValueError("Source mirror staging must be new")
    checkout.mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", branch)
    git(checkout, "config", "core.autocrlf", "false")
    git(checkout, "config", "user.name", "ZAOMI")
    git(checkout, "config", "user.email", "206011819+cvhhji@users.noreply.github.com")
    git(checkout, "remote", "add", "origin", url)
    refs = git(checkout, "ls-remote", "origin", "refs/heads/" + branch).decode().split()
    parent = refs[0] if refs else None
    if parent:
        git(checkout, "fetch", "--depth=1", "origin", "refs/heads/" + branch)
        git(checkout, "checkout", "--quiet", "-B", branch, "FETCH_HEAD")
    names = list(filter(None, git(source, "ls-files", "-z").decode().split("\0")))
    desired = set(names) | {"GITEE-SOURCE.json"}
    for name in filter(None, git(checkout, "ls-files", "-z").decode().split("\0")):
        if name not in desired:
            candidate = checkout / name
            if checkout.resolve() not in candidate.resolve().parents or not candidate.is_file():
                raise ValueError("Unsafe source mirror removal")
            candidate.unlink()
    records = []
    for name in names:
        file = checkout / name
        if checkout.resolve() not in file.resolve().parents or file.is_symlink():
            raise ValueError("Unsafe source mirror path")
        payload = git(source, "show", "HEAD:" + name)
        if len(payload) > 50000000:
            raise ValueError("The source contains a file larger than Gitee accepts: " + name)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(payload)
        mode = git(source, "ls-files", "-s", "--", name).decode().split()[0]
        if mode == "120000":
            raise ValueError("Source symlinks need explicit mirror support")
        if mode not in ("100644", "100755"):
            raise ValueError("Unsupported source mirror mode")
        file.chmod(0o755 if mode == "100755" else 0o644)
        records.append({"path": name, "mode": mode, "bytes": len(payload), "sha256": digest(file)})
    metadata = {"github_repository": "cvhhji/android_device_oneplus_art-AERA", "source_commit": revision,
                "mirror_history": "Independent source snapshots preserve the existing Gitee branch history",
                "files": records}
    (checkout / "GITEE-SOURCE.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    git(checkout, "add", "--all")
    for record in records:
        if hashlib.sha256(git(checkout, "show", ":" + record["path"])).hexdigest() != record["sha256"]:
            raise ValueError("Source mirror index bytes differ")
    uploaded = publish_index(checkout, branch, parent, "Mirror art AERA source " + revision)
    for record in records:
        if hashlib.sha256(git(checkout, "show", "HEAD:" + record["path"])).hexdigest() != record["sha256"]:
            raise ValueError("Committed source mirror bytes differ")
    return {"source_commit": revision, "mirror_commit": uploaded["commit"], "source_parent": parent,
            "files": len(records), "file_hashes_verified": True, "fast_forward_only": True, **uploaded}


def github_api(path):
    result = subprocess.run(["gh", "api", "-H", "Cache-Control: no-cache", path],
                            capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise RuntimeError("GitHub release metadata is unavailable")
    return json.loads(result.stdout)


def prepare_release(target, revision, tag, run_id, destination):
    if not re.fullmatch(r"[0-9a-f]{40}", revision) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", tag):
        raise ValueError("Release source or tag is invalid")
    repository = f"cvhhji/android_device_oneplus_{target}-AERA"
    run = github_api(f"repos/{repository}/actions/runs/{run_id}")
    if run["head_sha"] != revision or run["status"] != "completed" or run["conclusion"] != "success":
        raise ValueError("The exact release source has not passed its cloud build")
    reference = github_api(f"repos/{repository}/git/ref/tags/{tag}")["object"]
    if reference["type"] == "tag":
        reference = github_api(f"repos/{repository}/git/tags/{reference['sha']}")["object"]
    if reference["type"] != "commit" or reference["sha"] != revision:
        raise ValueError("The release tag does not point to the compiled source")
    destination.mkdir(parents=True, exist_ok=True)
    image = f"AERA-{target}-aera-17.0-" + ("vendor_boot.img" if target == "art" else "recovery.img")
    package = f"AERA-{target}-aera-17.0-recovery.zip"
    patterns = [image, package, "SHA256SUMS", "SOURCE_COMMIT", "catalog.json", "catalog-nightly.json"]
    command = ["gh", "release", "download", tag, "--repo", repository, "--dir", str(destination)]
    for name in patterns:
        command += ["--pattern", name]
    result = subprocess.run(command, capture_output=True, timeout=240)
    if result.returncode:
        raise RuntimeError("Cannot download all reviewed GitHub release assets")
    if (destination / "SOURCE_COMMIT").read_text().strip() != revision:
        raise ValueError("The release source metadata differs from the build")
    checksums = dict((line.split(maxsplit=1)[1].lstrip("*"), line.split(maxsplit=1)[0])
                     for line in (destination / "SHA256SUMS").read_text().splitlines())
    for name in (image, package):
        if checksums.get(name) != digest(destination / name):
            raise ValueError("A release payload failed its checksum")
    assets = destination.parent / "mirror-assets"
    subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("prepare_aera_gitee_recovery_assets.py")),
                    str(destination), str(assets), REPOSITORIES[target], repository, tag, target], check=True)
    for name in ("catalog.json", "catalog-nightly.json"):
        if (assets / name).read_bytes() != (destination / name).read_bytes():
            raise ValueError("The reviewed GitHub and Gitee catalogs differ")
    files = sorted(assets.iterdir())
    (assets / "assets-manifest.txt").write_text(
        "".join(digest(path) + "  ./" + path.name + "\n" for path in files), encoding="utf-8", newline="\n")
    return assets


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
    uploaded = publish_index(directory, branch, parent, "Publish verified AERA update assets")
    for path in files:
        if hashlib.sha256(git(directory, "show", "HEAD:" + path.name)).hexdigest() != digest(path):
            raise ValueError("Committed mirror asset differs from the verified input")
    return {"repository": repository, "branch": branch, "parent": parent, "files": len(files),
            "fast_forward_only": True, "remote_commit_verified": True, **uploaded}


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("initialize-art")
    mirror = commands.add_parser("publish-assets")
    mirror.add_argument("target", choices=tuple(REPOSITORIES))
    mirror.add_argument("files", type=Path)
    mirror.add_argument("checkout", type=Path)
    mirror.add_argument("--report", type=Path, required=True)
    source = commands.add_parser("publish-source")
    source.add_argument("target", choices=tuple(REPOSITORIES))
    source.add_argument("source", type=Path)
    source.add_argument("checkout", type=Path)
    source.add_argument("revision")
    source.add_argument("--report", type=Path, required=True)
    release = commands.add_parser("publish-release")
    release.add_argument("target", choices=tuple(REPOSITORIES))
    release.add_argument("revision")
    release.add_argument("tag")
    release.add_argument("run_id", type=int)
    release.add_argument("directory", type=Path)
    release.add_argument("--report", type=Path, required=True)
    options = parser.parse_args()
    if options.action == "initialize-art":
        print(json.dumps(ensure_art(), ensure_ascii=False), flush=True)
    elif options.action == "publish-source":
        result = publish_source(options.target, options.source, options.checkout, options.revision)
        options.report.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result), flush=True)
    elif options.action == "publish-release":
        assets = prepare_release(options.target, options.revision, options.tag, options.run_id, options.directory / "release")
        result = publish(options.directory / "assets-checkout", "aera-recovery-assets", sorted(assets.iterdir()),
                         REPOSITORIES[options.target])
        options.report.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result), flush=True)
    else:
        if options.target == "art":
            ensure_art()
        result = publish(options.checkout, "aera-recovery-assets", sorted(options.files.iterdir()),
                         REPOSITORIES[options.target])
        options.report.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
