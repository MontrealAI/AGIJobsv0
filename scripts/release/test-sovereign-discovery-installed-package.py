# SPDX-License-Identifier: MIT
"""Regressions for the SOVEREIGN TEST Discovery producer's source boundary."""

from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "sovereign_discovery_producer", ROOT / "scripts/release/sovereign-discovery-installed-package.py")
PACKAGE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PACKAGE)
DISCOVERY = runpy.run_path(str(ROOT / "scripts/release/discovery-installed-package.py"))


class CurrentDiscoverySource(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="sovereign-discovery-source-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        scoped_root = patch.object(PACKAGE, "ROOT", self.root)
        scoped_root.start()
        self.addCleanup(scoped_root.stop)
        for name in (PACKAGE.THIS_SCRIPT, PACKAGE.SOURCE_POLICY, "runtime.mjs"):
            path = self.root / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(b"inert fixture\n")
        self.manifest = self.root / PACKAGE.SOURCE_MANIFEST
        self.manifest.parent.mkdir(exist_ok=True, parents=True)
        digest = sha256(b"inert fixture\n").hexdigest()
        self.manifest.write_text(json.dumps({"changes": {name: {"sha256": digest}
                                                  for name in (PACKAGE.THIS_SCRIPT, PACKAGE.SOURCE_POLICY)}}))
        self.pin = sha256(self.manifest.read_bytes()).hexdigest()
        self.git("init", "--quiet")
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "--quiet", "-m", "Inert source fixture")
        self.commit = self.git("rev-parse", "HEAD")
        self.policy = {**DISCOVERY, "RUNTIME_FILES": ("runtime.mjs",)}

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args], text=True).strip()

    def test_bootstrap_refuses_external_sha_or_changed_verifier_before_execution(self):
        with patch.object(PACKAGE.subprocess, "check_output") as invoke:
            with self.assertRaisesRegex(ValueError, "manifest digest"):
                PACKAGE.current_source(self.commit, "0" * 64)
            (self.root / PACKAGE.SOURCE_POLICY).write_text("changed source")
            with self.assertRaisesRegex(ValueError, "bootstrap differs"):
                PACKAGE.current_source(self.commit, self.pin)
            invoke.assert_not_called()

    def test_full_source_checks_cannot_claim_publication_or_omit_holds(self):
        original = {"sourceCommit": self.commit, "manifestSha256": self.pin, "gitAndIndexVerified": True,
                    "inputCount": 4, "sourceBytes": 64, "holds": ["independent owner review"],
                    "releaseQualified": False, "publicationApproved": False,
                    "executionApproved": False, "settlementApproved": False}
        for key, value in (("holds", []), ("publicationApproved", True), ("executionApproved", True),
                           ("releaseQualified", True), ("settlementApproved", True), ("gitAndIndexVerified", False),
                           ("sourceCommit", "a" * 40), ("manifestSha256", "b" * 64)):
            with self.subTest(key=key), patch.object(PACKAGE.subprocess, "check_output",
                    return_value=json.dumps({**original, key: value}).encode()):
                with self.assertRaises(ValueError):
                    PACKAGE.current_source(self.commit, self.pin)

    def test_captured_bytes_and_modes_must_belong_to_selected_git_commit(self):
        receipt = {"sourceCommit": self.commit}
        captured = PACKAGE.capture_jobs(self.policy, receipt)
        self.assertEqual(captured["runtime.mjs"], (b"inert fixture\n", "100644"))
        name = self.root / "runtime.mjs"
        name.write_bytes(b"changed bytes\n")
        with self.assertRaisesRegex(ValueError, "differ from Git"):
            PACKAGE.capture_jobs(self.policy, receipt)
        name.write_bytes(b"inert fixture\n")
        os.chmod(name, 0o700)
        with self.assertRaisesRegex(ValueError, "differ from Git"):
            PACKAGE.capture_jobs(self.policy, receipt)


if __name__ == "__main__":
    unittest.main()
