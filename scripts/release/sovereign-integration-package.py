"""Build the source-bound unsigned Work Orders edition from the compiled 1.1.0 predecessor."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from zipfile import BadZipFile, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
PROFILE = "config/sovereign-integration-source-v1.json"
CHECKER = "scripts/release/sovereign-integration-source.py"
PREDECESSOR = "e87905a922a98ee358721375b5af63d17f88ee19f05960e6319db41661bc147d"
GUIDES = ("docs/sovereign-integration/README.md", "docs/sovereign-integration/README.fr.md")
MAX_BYTES = 2_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_bounded(path):
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "Package or profile exceeds its byte limit")
    return raw


def source_guard(pin):
    manifest = read_bounded(ROOT / PROFILE)
    require(re.fullmatch("[a-f0-9]{64}", pin) and sha256(manifest).hexdigest() == pin,
            "Integration manifest differs from the selected external pin")
    raw = read_bounded(ROOT / CHECKER)
    required = json.loads(manifest)["changes"][CHECKER]
    require(required["workflowPin"] is False and required["mode"] == "100644"
            and sha256(raw).hexdigest() == required["sha256"], "Integration verifier differs")
    implementation = {"__name__": "selected_integration_source", "__file__": str(ROOT / CHECKER)}
    exec(compile(raw, implementation["__file__"], "exec"), implementation)
    return implementation, manifest


def build(source, pin, predecessor):
    guard, manifest = source_guard(pin)
    proof = guard["qualify"](ROOT, source, pin, "installed")
    previous_bytes = read_bounded(predecessor)
    require(sha256(previous_bytes).hexdigest() == PREDECESSOR, "Work Orders 1.1.0 archive differs")
    guard_read = guard["original_guard"](ROOT)["read"]
    with ZipFile(BytesIO(previous_bytes)) as prior:
        names = prior.namelist()
        require(len(names) == len(set(names)) and "SOURCE.json" in names, "Ambiguous predecessor archive")
        files = {}
        for name in names:
            previous = prior.read(name)
            if name in ("SOURCE.json", "SOURCE.v1.json"):
                files["SOURCE.v1.1.json" if name == "SOURCE.json" else name] = previous
            else:
                mode, data = guard_read(ROOT, name)
                require(mode == "100644" and data == previous, "Installed predecessor input changed: " + name)
                files[name] = data
    for name in GUIDES:
        mode, data = guard_read(ROOT, name)
        require(mode == "100644", "Unexpected guide mode")
        files[name] = data
    files[PROFILE] = manifest
    receipt = {"profile": "jobs-sovereign-work-orders", "version": "1.2.0",
               "source": source, "tree": proof["sourceTree"], "tracked_files": proof["inputCount"],
               "manifest_sha256": pin, "predecessor_sha256": PREDECESSOR,
               "scope": "unsigned SOVEREIGN TEST catalog work orders", "authority": "none"}
    files["SOURCE.json"] = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode()
    stream = BytesIO()
    with ZipFile(stream, "w") as target:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            target.writestr(entry, data)
    return receipt, stream.getvalue()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", required=True)
    cli.add_argument("--manifest-sha256", required=True)
    cli.add_argument("--predecessor", type=Path, required=True)
    sub = cli.add_subparsers(dest="operation", required=True)
    sub.add_parser("build").add_argument("archive", type=Path)
    verify = sub.add_parser("verify")
    verify.add_argument("archive", type=Path)
    verify.add_argument("--archive-sha256", required=True)
    args = cli.parse_args()
    try:
        receipt, data = build(args.source, args.manifest_sha256, args.predecessor)
        if args.operation == "build":
            with args.archive.open("xb") as handle:
                handle.write(data)
        else:
            observed = read_bounded(args.archive)
            require(sha256(observed).hexdigest() == args.archive_sha256 and observed == data,
                    "Package differs from the external hash or reproduced bytes")
        print(json.dumps({**receipt, "archive_bytes": len(data), "archive_sha256": sha256(data).hexdigest()},
                         sort_keys=True))
    except (BadZipFile, KeyError, OSError, ValueError) as error:
        cli.exit(2, str(error) + "\n")


if __name__ == "__main__":
    main()
