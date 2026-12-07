"""Authenticate the finite SOVEREIGN integration checkout selected by an independent manifest digest."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

BASE = "fdfd2da848024013941c4fee9f602a84b0a7499a"
BASE_TREE = "5860b783f9cf914c5b103a717c7a832375f1abf7"
MANIFEST = "config/sovereign-integration-source-v1.json"
VERIFIER = "scripts/release/sovereign-integration-source.py"
FROZEN_GUARD = "scripts/release/discovery-installed-profile.py"
FROZEN_GUARD_SHA256 = "285f7115528fbe9fb9667f301b5dfeb54d2fbfa084c915502a213a1e60ce02e9"
PROFILE = "jobs-sovereign-integration-v1"
HOLDS = [
    "QUALIFIED_PREREQUISITE_MAIN_REQUIRED",
    "INSTALLED_ARCHIVE_NATIVE_QUALIFICATION_REQUIRED",
    "FRESH_FINAL_SOURCE_SCANNER_ACCEPTANCE_REQUIRED",
    "EIGHT_TRUE_QUALITY_OWNER_DISPOSITIONS_REQUIRED",
    "EXACT_FINAL_SOURCE_HOSTED_QUALIFICATION_REQUIRED",
    "EXPLICIT_PUBLICATION_PROFILE_APPROVAL_REQUIRED",
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def original_guard(root):
    """Only execute the independently pinned original offline Git and file readers."""
    path = root / FROZEN_GUARD
    with path.open("rb") as handle:
        raw = handle.read(1_000_001)
    require(digest(raw) == FROZEN_GUARD_SHA256, "Historical source reader differs from its independent pin")
    namespace = {"__file__": str(path), "__name__": "frozen_discovery_source_guard"}
    exec(compile(raw, str(path), "exec"), namespace)
    namespace["guard_git_metadata"](root)
    return namespace


def git(root, *args):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
               GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0",
               GIT_ALLOW_PROTOCOL="", GIT_PROTOCOL_FROM_USER="0", GIT_TERMINAL_PROMPT="0", GIT_ATTR_NOSYSTEM="1")
    return subprocess.check_output(["git", "--no-replace-objects", "--no-pager", "-C", str(root),
        "-c", "protocol.allow=never", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=" + os.devnull,
        "-c", "core.attributesFile=" + os.devnull, *args], env=env, timeout=45)


def entries(root, revision, guard, *, index=False):
    raw = git(root, "ls-files", "-z", "--stage") if index else git(root, "ls-tree", "-rz", revision)
    result = {}
    for record in raw.rstrip(b"\0").split(b"\0"):
        header, name_bytes = record.split(b"\t", 1)
        fields = header.decode("ascii").split()
        mode, object_id = (fields[0], fields[1]) if index else (fields[0], fields[2])
        name = name_bytes.decode("utf8")
        require(len(fields) == 3 and (fields[2] == "0" if index else fields[1] == "blob")
                and guard["safe_path"](name) and name not in result and mode in ("100644", "100755")
                and re.fullmatch("[0-9a-f]{40}", object_id), "Unexpected Git entry: " + name)
        result[name] = {"mode": mode, "blob": object_id}
    return result


def normalised_control(path, raw, pin, workflow_pin):
    if not workflow_pin:
        return raw
    require(path.startswith(".github/workflows/") and path.endswith(".yml"),
            "Manifest digest normalization is restricted to workflow selection")
    pattern = rb"(?m)^( +JOBS_SOVEREIGN_MANIFEST_SHA256: )" + pin.encode("ascii") + rb"$"
    normalised, count = re.subn(pattern, lambda item: item[1] + b"0" * 64, raw)
    require(count == 1, "Workflow must select exactly one independently pinned integration manifest: " + path)
    return normalised


def check_disk_inventory(root, expected, guard):
    directories = {p.as_posix() for name in expected for p in Path(name).parents if p.as_posix() != "."}
    pending = [(root, "")]
    observed = set()
    visited = 0
    while pending:
        directory, prefix = pending.pop()
        with os.scandir(directory) as rows:
            for row in rows:
                if not prefix and row.name == ".git":
                    continue
                visited += 1
                name = prefix + row.name
                require(visited <= len(expected) + len(directories) and guard["safe_path"](name),
                        "Unexpected path in installed source: " + name)
                mode = row.stat(follow_symlinks=False).st_mode
                if stat.S_ISDIR(mode):
                    require(name in directories, "Unreviewed directory in installed source: " + name)
                    pending.append((root / name, name + "/"))
                else:
                    require(stat.S_ISREG(mode) and name in expected,
                            "Unreviewed or nonregular file in installed source: " + name)
                    observed.add(name)
    require(observed == set(expected), "Installed source is missing reviewed files")


def qualify(root, source, pin, scope):
    root = Path(root).resolve()
    require(scope in ("tracked", "installed") and re.fullmatch("[0-9a-f]{40}", source)
            and re.fullmatch("[0-9a-f]{64}", pin), "Select an exact source, manifest digest and mode")
    guard = original_guard(root)
    require(Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve() == root
            and git(root, "rev-parse", "HEAD").decode().strip() == source, "Select the checked-out source commit")
    require(not git(root, "for-each-ref", "--format=%(refname)", "refs/replace").strip()
            and not (root / ".git/info/grafts").exists(), "Replaced or grafted source history is unsupported")
    require(git(root, "rev-parse", BASE + "^{tree}").decode().strip() == BASE_TREE,
            "Historical integration source tree differs")
    git(root, "merge-base", "--is-ancestor", BASE, source)
    before = entries(root, BASE, guard)
    current = entries(root, source, guard)
    require(entries(root, source, guard, index=True) == current, "Git index differs from selected source")
    mode, raw_manifest = guard["read"](root, MANIFEST)
    require(mode == "100644" and digest(raw_manifest) == pin and len(raw_manifest) <= 2_000_000,
            "Integration manifest differs from independent pin")
    policy = guard["strict_json"](raw_manifest)
    require(set(policy) == {"schema", "base", "baseTree", "changes"} and policy["schema"] == PROFILE
            and policy["base"] == BASE and policy["baseTree"] == BASE_TREE and MANIFEST not in before,
            "Unexpected integration profile or source ancestor")
    changes = policy["changes"]
    changed = {name for name in before.keys() | current.keys() if before.get(name) != current.get(name)}
    require(isinstance(changes, dict) and VERIFIER in changes and MANIFEST not in changes and
            changed == set(changes) | {MANIFEST}, "Actual Git changes differ from finite integration profile")
    require(current.get(MANIFEST) == {"mode": mode, "blob": guard["blob"](raw_manifest)},
            "Committed integration manifest differs")
    for name, change in changes.items():
        require(guard["safe_path"](name) and isinstance(change, dict)
                and set(change) == {"before", "mode", "sha256", "workflowPin"} and
                change["before"] == before.get(name) and name in current
                and change["mode"] == current[name]["mode"] and re.fullmatch("[0-9a-f]{64}", change["sha256"])
                and type(change["workflowPin"]) is bool, "Unexpected reviewed input: " + name)
    if scope == "installed":
        check_disk_inventory(root, current, guard)
    source_bytes = 0
    observed = {}
    for name, expected in current.items():
        mode, raw = guard["read"](root, name)
        actual = {"mode": mode, "blob": guard["blob"](raw)}
        require(actual == expected, "Tracked working bytes or mode differ from Git: " + name)
        if name in changes:
            change = changes[name]
            content = normalised_control(name, raw, pin, change["workflowPin"])
            require(digest(content) == change["sha256"], "Reviewed integration bytes differ: " + name)
        observed[name] = actual
        source_bytes += len(raw)
    tree = git(root, "rev-parse", source + "^{tree}").decode().strip()
    require(guard["tree_digest"](observed) == tree, "Complete source tree differs from observed file inventory")
    return {"profile": PROFILE, "baseCommit": BASE, "baseTree": BASE_TREE,
            "sourceCommit": source, "sourceTree": tree, "inputCount": len(current), "sourceBytes": source_bytes,
            "manifestSha256": pin, "gitAndIndexVerified": True, "scope": scope,
            "generatedFilesOutOfScope": scope == "tracked", "state": "INTEGRATION_SOURCE_VERIFIED",
            "holds": HOLDS, "releaseQualified": False, "publicationApproved": False,
            "executionApproved": False, "settlementApproved": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--mode", required=True, choices=["tracked", "installed"])
    args = parser.parse_args()
    try:
        result = qualify(Path.cwd(), args.source, args.manifest_sha256, args.mode)
        print(json.dumps(result, sort_keys=True))
    except (KeyError, OSError, TypeError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(2, str(error) + "\n")


if __name__ == "__main__":
    main()
