"""Verify both complete source trees and package the SOVEREIGN TEST work-order compiler."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
from zipfile import BadZipFile, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = "config/jobs-sovereign-work-orders-v1.1.json"
HISTORICAL_MANIFEST = "config/jobs-sovereign-work-orders-v1.json"
BUILDER = "scripts/release/sovereign-work-order-successor.py"
WORKFLOW = ".github/workflows/sovereign-work-order-successor.yml"
GUIDES = ("docs/sovereign-work-orders/README.md", "docs/sovereign-work-orders/README.fr.md")
ADDITIONS = {
    MANIFEST, BUILDER, *GUIDES,
    WORKFLOW,
    ".github/workflows/sovereign-work-order-successor-scan.yml",
    ".github/codeql/sovereign-work-order-successor.yml",
}
MAX_ARCHIVE = 1_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=ROOT)


def digest(data):
    return sha256(data).hexdigest()


def read_bounded(path):
    with path.open("rb") as handle:
        data = handle.read(MAX_ARCHIVE + 1)
    require(len(data) <= MAX_ARCHIVE, "Archive exceeds the work-order package size limit")
    return data


def tree_entries(revision):
    entries = {}
    for row in git("ls-tree", "-rz", revision).split(b"\0"):
        if row:
            metadata, name = row.split(b"\t", 1)
            entries[name.decode("utf-8", "surrogateescape")] = metadata
    return entries


def changed_paths(left, right):
    return {name for name in left.keys() | right.keys() if left.get(name) != right.get(name)}


def source_policy(source, manifest_sha256):
    require(re.fullmatch("[0-9a-f]{40}", source) and git("rev-parse", "HEAD").decode().strip() == source,
            "Check out the exact selected successor source commit")
    manifest_raw = git("show", f"{source}:{MANIFEST}")
    require(digest(manifest_raw) == manifest_sha256, "Successor manifest differs from the independent pin")
    manifest = json.loads(manifest_raw)
    require(manifest["schema"] == "agijobsv0/sovereign-work-orders/v1.1" and manifest["version"] == "1.1.0",
            "Unexpected successor release profile")
    require(Path(__file__).read_bytes() == git("show", f"{source}:{BUILDER}"),
            "Running builder differs from the selected source")
    inventories = {}
    for role in ("base", "compiler", "dependencies"):
        selected = manifest[role]
        revision = selected["source"]
        require(re.fullmatch("[0-9a-f]{40}", revision)
                and git("rev-parse", revision + "^{tree}").decode().strip() == selected["tree"],
                f"Unexpected {role} source tree")
        git("merge-base", "--is-ancestor", revision, source)
        if role != "base":
            git("merge-base", "--is-ancestor", manifest["base"]["source"], revision)
        inventories[role] = tree_entries(revision)
    base = inventories["base"]
    compiler_delta = changed_paths(base, inventories["compiler"])
    dependency_delta = changed_paths(base, inventories["dependencies"])
    require(len(compiler_delta) == 6 and compiler_delta.isdisjoint(dependency_delta),
            "Expected the original six-file compiler and disjoint dependency changes")
    combined = dict(inventories["dependencies"])
    for name in compiler_delta:
        if name in inventories["compiler"]:
            combined[name] = inventories["compiler"][name]
        else:
            combined.pop(name)
    require(combined == tree_entries(manifest["combined_parent_tree"]),
            "Combined parent tree differs from the exact union of both contributions")
    current = tree_entries(source)
    require(changed_paths(current, combined) == ADDITIONS and ADDITIONS.isdisjoint(combined)
            and all(current.get(name, b"").startswith(b"100644 blob ") for name in ADDITIONS),
            "Unexpected additions, modes or changes in the complete successor source tree")
    controls = {}
    for name in sorted(ADDITIONS - {MANIFEST}):
        content = git("show", f"{source}:{name}")
        if name == WORKFLOW:
            # The workflow selects this manifest. Hash every other byte without a circular digest.
            anchor = b"  MANIFEST: " + manifest_sha256.encode("ascii") + b"\n"
            require(content.count(anchor) == 1, "Workflow did not select the authenticated manifest")
            content = content.replace(anchor, b"  MANIFEST: " + b"0" * 64 + b"\n")
        controls[name] = digest(content)
    require(controls == manifest["controls_sha256"],
            "Successor controls differ from their independently pinned bytes")
    return manifest, manifest_raw, len(current)


def package(source, manifest_sha256, previous):
    policy, policy_raw, count = source_policy(source, manifest_sha256)
    historical = policy["compiler"]
    old_archive = read_bounded(previous)
    require(digest(old_archive) == historical["archive_sha256"],
            "Original 1.0.0 compiler archive differs from its independent pin")
    with ZipFile(BytesIO(old_archive)) as bundle:
        raw = bundle.read(HISTORICAL_MANIFEST)
        require(digest(raw) == historical["manifest_sha256"], "Original compiler manifest differs")
        original_files = json.loads(raw)["files"]
        require(sorted(bundle.namelist()) == sorted([*original_files, HISTORICAL_MANIFEST, "SOURCE.json"]),
                "Historical work-order archive inventory differs")
        files = {name: bundle.read(name) for name in original_files}
        for name, data in files.items():
            require(digest(data) == original_files[name] and data == git("show", f"{source}:{name}"),
                    f"Selected and historically installed compiler differ at {name}")
        files[HISTORICAL_MANIFEST] = raw
        files["SOURCE.v1.json"] = bundle.read("SOURCE.json")
    for name in GUIDES:
        files[name] = git("show", f"{source}:{name}")
    files[MANIFEST] = policy_raw
    receipt = {
        "profile": "jobs-sovereign-work-orders", "version": "1.1.0",
        "scope": "unsigned SOVEREIGN TEST catalog work orders",
        "source": source, "tree": git("rev-parse", source + "^{tree}").decode().strip(),
        "tracked_files": count, "manifest_sha256": manifest_sha256,
        "compiler_source": historical["source"], "compiler_v1_sha256": historical["archive_sha256"],
        "dependencies_source": policy["dependencies"]["source"],
        "combined_parent_tree": policy["combined_parent_tree"],
    }
    files["SOURCE.json"] = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode()
    buffer = BytesIO()
    with ZipFile(buffer, "w") as output:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            output.writestr(entry, data)
    return receipt, buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--historical-archive", required=True, type=Path)
    commands = parser.add_subparsers(dest="operation", required=True)
    commands.add_parser("build").add_argument("archive", type=Path)
    verify = commands.add_parser("verify")
    verify.add_argument("archive", type=Path)
    verify.add_argument("--archive-sha256", required=True)
    args = parser.parse_args()
    try:
        receipt, data = package(args.source, args.manifest_sha256, args.historical_archive)
        if args.operation == "build":
            with args.archive.open("xb") as handle:
                handle.write(data)
        else:
            actual = read_bounded(args.archive)
            require(digest(actual) == args.archive_sha256 and actual == data,
                    "Successor archive differs from its independent pin or reproduced contents")
        print(json.dumps({**receipt, "archive_sha256": digest(data), "archive_bytes": len(data)}, sort_keys=True))
    except (BadZipFile, KeyError, OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
