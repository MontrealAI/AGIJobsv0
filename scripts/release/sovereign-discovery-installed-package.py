# SPDX-License-Identifier: MIT
"""Build the Discovery runtime from the selected SOVEREIGN TEST integration checkout."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCE_POLICY = "scripts/release/sovereign-integration-source.py"
SOURCE_MANIFEST = "config/sovereign-integration-source-v1.json"
THIS_SCRIPT = "scripts/release/sovereign-discovery-installed-package.py"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def current_source(commit, manifest_sha256):
    manifest = (ROOT / SOURCE_MANIFEST).read_bytes()
    require(sha256(manifest).hexdigest() == manifest_sha256, "The selected integration manifest digest differs")
    changes = json.loads(manifest)["changes"]
    for path in (SOURCE_POLICY, THIS_SCRIPT):
        ordinary = ROOT / path
        require(ordinary.is_file() and ordinary.resolve() == ordinary
                and sha256(ordinary.read_bytes()).hexdigest() == changes[path]["sha256"],
                "Integration bootstrap differs from its authenticated manifest: " + path)
    receipt = json.loads(subprocess.check_output(
        [sys.executable, "-I", SOURCE_POLICY, "--source", commit, "--manifest-sha256", manifest_sha256,
         "--mode", "installed"], cwd=ROOT))
    require(receipt["sourceCommit"] == commit and receipt["manifestSha256"] == manifest_sha256
            and receipt["gitAndIndexVerified"] is True and receipt["inputCount"] > 0 and receipt["sourceBytes"] > 0,
            "A complete, source-bound installed proof is required")
    require(receipt["holds"] and all(receipt[key] is False for key in
            ("releaseQualified", "publicationApproved", "executionApproved", "settlementApproved")),
            "Integration qualification must retain its external release and authority holds")
    return receipt


def capture_jobs(producer, receipt):
    policy = producer["P"]
    files = (*producer["RUNTIME_FILES"], SOURCE_POLICY, SOURCE_MANIFEST, THIS_SCRIPT)
    captured = {}
    for name in files:
        mode, raw = policy["read"](ROOT, name)
        row = subprocess.check_output(
            ["git", "--no-replace-objects", "ls-tree", "-z", receipt["sourceCommit"], "--", name],
            cwd=ROOT, env=producer["git_environment"](), timeout=15)
        expected = f"{mode} blob {policy['blob'](raw)}\t{name}\0".encode()
        require(mode in ("100644", "100755") and row == expected,
                "Installed source bytes or executable mode differ from Git: " + name)
        captured[name] = (raw, mode)
    return captured


def build(commit, manifest_sha256, alpha_root, destination):
    require(ROOT == Path.cwd().resolve(), "Run the integration producer from its exact source checkout")
    require(not destination.is_relative_to(ROOT) and not destination.is_relative_to(alpha_root),
            "Producer output must be outside both source checkouts")
    installer_name = "install-discovery-installed.py"
    installer_path = destination.parent / installer_name
    custody_path = Path(str(destination) + ".custody.json")
    for output in (destination, installer_path, custody_path):
        require(not output.exists() and not output.is_symlink(), "Producer output already exists: " + str(output))
    receipt = current_source(commit, manifest_sha256)
    producer = runpy.run_path(str(ROOT / "scripts/release/discovery-installed-package.py"))
    policy = producer["P"]
    sha = policy["sha"]
    captured = capture_jobs(producer, receipt)
    require(sha(captured[SOURCE_MANIFEST][0]) == manifest_sha256, "Captured source profile differs")
    pin = policy["alpha_state"](ROOT)
    require(pin["status"] == "REVIEWED_FINAL_SOURCE", "A case-specific reviewed Alpha source pin is required")
    helper = captured["integrations/alpha-agent/discovery-installed-module-graph.mjs"][0]
    alpha = producer["capture_alpha"](alpha_root, pin, helper_source=helper)
    contract = "integrations/alpha-agent/discovery-lab-contract.mjs"
    require(captured[contract][0] == alpha["examples/successor-capability/discovery-lab-contract.mjs"][0],
            "Jobs and the reviewed Alpha runtime must implement the identical installed contract")
    captured.update({"alpha/" + name: value for name, value in alpha.items()})
    selection = {"profile": "jobs-sovereign-integration-v1", "manifestSha256": manifest_sha256}
    proof = {"schema": "agijobsv0/sovereign-test-discovery-producer/v1", "source": receipt,
             "selection": selection, "reviewedAlphaCommit": pin["commit"], "reviewedAlphaTree": pin["tree"]}
    captured["PRODUCER_SOURCE_PROOF.json"] = ((json.dumps(proof, indent=2, sort_keys=True) + "\n").encode(), "100644")
    captured["README.txt"] = (
        b"SOVEREIGN TEST integration evidence. This package carries the rc.21 Discovery runtime format.\n"
        b"Verify the archive, standalone installer and installed manifest against the selected producer.\n"
        b"The source receipt identifies the exact current Jobs tree and reviewed Alpha runtime.\n"
        b"Execution authority is none. The currency cap is zero. External release approvals are pending.\n", "100644")
    jobs = {"commit": receipt["sourceCommit"], "tree": receipt["sourceTree"],
            "adapterSha256": sha(captured["integrations/alpha-agent/discovery-lab-work-request.mjs"][0]),
            "contractSha256": sha(captured[contract][0])}
    # These values identify the on-disk format accepted by the unchanged installed operator.
    manifest = {"schema": "agijobsv0/discovery-installed/v1", "profile": policy["PROFILE"],
                "version": policy["PROPOSED_VERSION"], "integrationEdition": selection["profile"],
                "jobs": jobs, "alpha": {**pin, "inspectorSha256": pin["files"][producer["INSPECTOR"]]},
                "sourceSelection": selection, "sourceProof": "PRODUCER_SOURCE_PROOF.json",
                "files": {name: {"sha256": sha(raw), "bytes": len(raw), "mode": mode}
                          for name, (raw, mode) in sorted(captured.items())},
                "licenses": {"jobs": "LICENSE", "alpha": "alpha/LICENSE",
                             "moduleBoundary": {"license": "integrations/alpha-agent/vendor/alpha/LICENSE",
                                                "notice": "integrations/alpha-agent/DISCOVERY_MODULE_BOUNDARY_NOTICE.txt",
                                                "origin": "config/discovery-installed-module-graph-origin-v1.json"}},
                "authority": "none", "currencyCapBaseUnits": "0", "externalExecution": "unprovisioned",
                "productionQualified": False, "qualification": "PENDING_EXTRACTED_NATIVE_AND_HOSTED_GATES"}
    result = producer["write_archive"](destination, captured, manifest)
    raw = captured["scripts/release/" + installer_name][0]
    with installer_path.open("xb") as output:
        output.write(raw)
    custody = {"schema": "agijobsv0/sovereign-test-discovery-custody/v1", **result, "jobs": jobs,
               "jobsCommit": jobs["commit"], "jobsTree": jobs["tree"], "sourceSelection": selection,
               "alphaCommit": pin["commit"], "alphaTree": pin["tree"], "sourceHash": pin["sourceHash"],
               "alpha": {"commit": pin["commit"], "tree": pin["tree"], "sourceHash": pin["sourceHash"]},
               "installer": {"path": installer_name, "sourcePath": "scripts/release/" + installer_name,
                             "bytes": len(raw), "sha256": sha(raw)},
               "authority": "none", "productionQualified": False}
    with custody_path.open("x") as output:
        json.dump(custody, output, indent=2, sort_keys=True)
        output.write("\n")
    return custody


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--alpha-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(build(args.source, args.manifest_sha256, args.alpha_root.resolve(),
                               args.output.resolve()), sort_keys=True))
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, str(exc) + "\n")
