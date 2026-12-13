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
    environment["GCM_INTERACTIVE"] = "never"
    command = ["git", "-C", str(directory), "-c", "http.sslBackend=openssl", "-c", "http.version=HTTP/1.1",
               "-c", "http.postBuffer=524288000", "-c", "pack.window=50", "-c", "pack.depth=50"]
    if not authenticated or environment.get("GITEE_TOKEN"):
        command += ["-c", "credential.helper="]
    if authenticated and environment.get("GITEE_TOKEN"):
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
    changed = git(directory, "diff", "--cached", "--name-only").strip()
    if not changed:
        if parent is None:
            raise ValueError("Cannot publish an empty mirror")
        return {"commit": parent, "incremental_pack_bytes": 0, "direct_push": True}
    expected_tree = git(directory, "write-tree").decode().strip()
    git(directory, "commit", "--quiet", "-m", message)
    commit = git(directory, "rev-parse", "HEAD").decode().strip()
    if git(directory, "rev-parse", "HEAD^{tree}").decode().strip() != expected_tree:
        raise ValueError("The committed mirror differs from the reviewed complete tree")
    pack = git(directory, "pack-objects", "--revs", "--thin", "--stdout", "--delta-base-offset",
               data=(commit + "\n" + ("^" + parent + "\n" if parent else "")).encode())
    budget_text = os.environ.get("AERA_MIRROR_PACK_BUDGET_BYTES", "")
    if budget_text and (not budget_text.isdecimal() or int(budget_text) <= 0):
        raise ValueError("The mirror pack budget must be a positive byte count")
    print(json.dumps({"prepared_commit": commit, "incremental_pack_bytes": len(pack),
                      "pack_budget_bytes": int(budget_text) if budget_text else None,
                      "verified_tree": expected_tree, "direct_push": True}), flush=True)
    if budget_text and len(pack) > int(budget_text):
        raise ValueError("The complete mirror exceeds its verified capacity budget; nothing was uploaded")
    if remote_ref(directory, branch) != parent:
        raise ValueError("The published branch changed during preparation")
    try:
        git(directory, "push", "origin", "HEAD:refs/heads/" + branch, authenticated=True)
    except RuntimeError:
        if remote_ref(directory, branch) != commit:
            raise
    if remote_ref(directory, branch) != commit:
        raise ValueError("The published mirror branch differs from the prepared commit")
    return {"commit": commit, "incremental_pack_bytes": len(pack), "verified_tree": expected_tree,
            "direct_push": True, "fast_forward_only": True, "remote_commit_verified": True}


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
        git(checkout, "update-index", "--chmod=" + ("+x" if record["mode"] == "100755" else "-x"), "--", record["path"])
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


def verify_delivery_run(repository, revision, run, chain=None, read_api=github_api):
    if run["status"] != "completed" or run["conclusion"] != "success":
        raise ValueError("The exact delivery workflow has not succeeded")
    if run["head_sha"] == revision and run["path"] == ".github/workflows/build-aera.yml":
        if chain is not None:
            raise ValueError("A single-stage native build has unexpected assembly metadata")
        return {"native_run_id": run["id"], "native_run_number": run["run_number"],
                "native_source_commit": revision, "assembly_run_id": None, "build_chain_verified": True}
    if (repository != "cvhhji/android_device_oneplus_art-AERA"
            or run["path"] != ".github/workflows/assemble-native-art.yml" or chain is None):
        raise ValueError("The delivery workflow does not identify the compiled source")
    if (chain["repository"] != repository or chain["native_source_commit"] != revision
            or chain["assembly_commit"] != run["head_sha"] or chain["assembly_run_id"] != run["id"]):
        raise ValueError("The native and assembly source identifiers differ")
    native = read_api(f"repos/{repository}/actions/runs/{chain['native_run_id']}")
    if (native["head_sha"] != revision or native["status"] != "completed"
            or native["path"] != ".github/workflows/build-aera.yml"
            or native["run_number"] != chain["native_run_number"]):
        raise ValueError("The exact native build metadata differs")
    job = read_api(f"repos/{repository}/actions/jobs/{chain['native_job_id']}")
    if job["run_id"] != native["id"] or job["head_sha"] != revision:
        raise ValueError("The native job belongs to another build")
    steps = {item["name"]: item for item in job["steps"]}
    for name in ("Build AERA recovery image and installer ZIP", "Retain the native art build before final assembly"):
        if steps.get(name, {}).get("conclusion") != "success":
            raise ValueError("The native compile and checkpoint upload must have succeeded")
    expected = {"AERA-native-art-" + revision, "AERA-upstream-" + revision}
    artifacts = chain["native_artifacts"]
    if len(artifacts) != 2 or {item["name"] for item in artifacts} != expected:
        raise ValueError("The native checkpoint inventory differs")
    for artifact in artifacts:
        remote = read_api(f"repos/{repository}/actions/artifacts/{artifact['id']}")
        if (remote["workflow_run"]["id"] != native["id"] or remote["workflow_run"]["head_sha"] != revision
                or remote["digest"] != artifact["github_digest"]
                or remote["digest"] != "sha256:" + artifact["verified_download_sha256"]):
            raise ValueError("The native checkpoint digest differs")
    return {"native_run_id": native["id"], "native_run_number": native["run_number"],
            "native_source_commit": revision, "assembly_run_id": run["id"],
            "assembly_commit": run["head_sha"], "build_chain_verified": True}


def prepare_release(target, revision, tag, run_id, destination, build_chain=None):
    if not re.fullmatch(r"[0-9a-f]{40}", revision) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", tag):
        raise ValueError("Release source or tag is invalid")
    repository = f"cvhhji/android_device_oneplus_{target}-AERA"
    run = github_api(f"repos/{repository}/actions/runs/{run_id}")
    staged = target == "art" and run["path"] == ".github/workflows/assemble-native-art.yml"
    if run["status"] != "completed" or run["conclusion"] != "success":
        raise ValueError("The exact release workflow has not succeeded")
    reference = github_api(f"repos/{repository}/git/ref/tags/{tag}")["object"]
    if reference["type"] == "tag":
        reference = github_api(f"repos/{repository}/git/tags/{reference['sha']}")["object"]
    if reference["type"] != "commit" or reference["sha"] != revision:
        raise ValueError("The release tag does not point to the compiled source")
    destination.mkdir(parents=True, exist_ok=True)
    image = f"AERA-{target}-aera-17.0-" + ("vendor_boot.img" if target == "art" else "recovery.img")
    package = f"AERA-{target}-aera-17.0-recovery.zip"
    patterns = [image, package, "SHA256SUMS", "catalog.json", "catalog-nightly.json"]
    if target != "art":
        patterns.append("SOURCE_COMMIT")
    if staged and (build_chain is None or not build_chain.is_file()):
        raise ValueError("A staged release requires the retained Actions BUILD_CHAIN.json")
    command = ["gh", "release", "download", tag, "--repo", repository, "--dir", str(destination)]
    for name in patterns:
        command += ["--pattern", name]
    result = subprocess.run(command, capture_output=True, timeout=240)
    if result.returncode:
        raise RuntimeError("Cannot download all reviewed GitHub release assets")
    if target != "art" and (destination / "SOURCE_COMMIT").read_text().strip() != revision:
        raise ValueError("The release source metadata differs from the build")
    chain = json.loads(build_chain.read_text()) if staged else None
    verify_delivery_run(repository, revision, run, chain)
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
    release.add_argument("--build-chain", type=Path)
    release.add_argument("--report", type=Path, required=True)
    options = parser.parse_args()
    if options.action == "initialize-art":
        print(json.dumps(ensure_art(), ensure_ascii=False), flush=True)
    elif options.action == "publish-source":
        result = publish_source(options.target, options.source, options.checkout, options.revision)
        options.report.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result), flush=True)
    elif options.action == "publish-release":
        assets = prepare_release(options.target, options.revision, options.tag, options.run_id, options.directory / "release", options.build_chain)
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
