"""Build and verify the versioned, offline SOVEREIGN TEST work-order compiler."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
from zipfile import BadZipFile, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[2]
BASE = "4e51d6aee7b901e42115d44380a15caacb44e940"
BASE_TREE = "e001d9200e5d67e27e7e97f1fe64f32e0d75338f"
PROFILE = "jobs-sovereign-work-orders-v1"
VERSION = "1.0.0"
MANIFEST = "config/jobs-sovereign-work-orders-v1.json"
BUILDER = "scripts/release/sovereign-work-order-profile.py"
WORKFLOW = ".github/workflows/sovereign-work-orders.yml"
GUIDE = "integrations/alpha-agent/README.md"
ORDER = "integrations/alpha-agent/sovereign-work-order.mjs"
TEST = "packages/successor-core/test/sovereign-work-order.test.mjs"
PACKAGE_FILES = (
    "LICENSE", GUIDE, ORDER, TEST,
    *("packages/successor-core/src/" + name + ".mjs"
      for name in ("compiler", "domain", "integrity", "invoice", "json-file", "templates")),
)
MAX_ARCHIVE_BYTES = 1_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=ROOT)


def digest(data):
    return sha256(data).hexdigest()


def ordinary_blob(source, path):
    entries = git("ls-tree", "-z", source, "--", path).split(b"\x00")
    require(len(entries) == 2 and not entries[1], f"Missing or ambiguous Git path: {path}")
    listing, name = entries[0].split(b"\t", 1)
    require(listing.startswith(b"100644 blob ") and name.decode() == path, f"Unexpected Git file mode: {path}")
    return git("show", source + ":" + path)


def package(source, manifest_sha256):
    require(re.fullmatch(r"[a-f0-9]{40}", source) and git("rev-parse", "HEAD").decode().strip() == source,
            "Check out the selected exact source commit")
    require(git("rev-parse", BASE + "^{tree}").decode().strip() == BASE_TREE,
            "The historical AGI Jobs source tree differs")
    delta = git("diff", "--no-renames", "--name-status", "-z", BASE, source).decode().split("\0")
    expected = {("M", GUIDE)} | {("A", path) for path in (MANIFEST, BUILDER, WORKFLOW, ORDER, TEST)}
    require(delta[-1] == "" and len(delta) == 2 * len(expected) + 1
            and set(zip(delta[::2], delta[1::2])) == expected,
            "Selected source differs from the reviewed finite work-order change set")

    builder = ordinary_blob(source, BUILDER)
    require(Path(__file__).read_bytes() == builder, "Running builder differs from the selected source")
    raw_manifest = ordinary_blob(source, MANIFEST)
    require(digest(raw_manifest) == manifest_sha256, "Work-order manifest differs from the independent pin")
    files = {name: ordinary_blob(source, name) for name in PACKAGE_FILES}
    expected_manifest = {"schema": "agijobsv0/sovereign-work-orders/v1", "profile": PROFILE, "version": VERSION,
                         "historical_source": BASE, "historical_tree": BASE_TREE,
                         "files": {name: digest(data) for name, data in files.items()}}
    require(json.loads(raw_manifest) == expected_manifest, "Manifest differs from the complete work-order package")
    receipt = {
        "profile": PROFILE,
        "version": VERSION,
        "source": source,
        "tree": git("rev-parse", source + "^{tree}").decode().strip(),
        "manifest_sha256": manifest_sha256,
        "builder_sha256": digest(builder),
        "scope": "offline unsigned SOVEREIGN TEST work orders",
    }
    source_record = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("ascii")
    return receipt, {**files, MANIFEST: raw_manifest, "SOURCE.json": source_record}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    actions = parser.add_subparsers(dest="operation", required=True)
    build = actions.add_parser("build")
    build.add_argument("archive", type=Path)
    verify = actions.add_parser("verify")
    verify.add_argument("archive", type=Path)
    verify.add_argument("--archive-sha256", required=True)
    args = parser.parse_args()
    try:
        receipt, members = package(args.source, args.manifest_sha256)
        if args.operation == "build":
            with ZipFile(args.archive, "x") as archive:
                for name, data in sorted(members.items()):
                    archive.writestr(ZipInfo(name), data)
        with args.archive.open("rb") as result:
            raw = result.read(MAX_ARCHIVE_BYTES + 1)
        require(len(raw) <= MAX_ARCHIVE_BYTES, "Work-order archive exceeds its byte limit")
        if args.operation == "verify":
            require(digest(raw) == args.archive_sha256, "Work-order archive differs from the independent pin")
        with ZipFile(BytesIO(raw)) as archive:
            require(sorted(archive.namelist()) == sorted(members), "Work-order archive member inventory differs")
            for name, data in members.items():
                require(archive.getinfo(name).file_size == len(data) and archive.read(name) == data,
                        f"Work-order archive member differs: {name}")
        print(json.dumps({**receipt, "archive_sha256": digest(raw), "archive_bytes": len(raw)}, sort_keys=True))
    except (BadZipFile, OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
