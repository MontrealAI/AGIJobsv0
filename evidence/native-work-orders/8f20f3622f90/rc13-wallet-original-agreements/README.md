# Released RC.13 wallet interoperability with the original five applications

The original application commands completed on four fresh, locally administered RC.13-wallet TEST histories. They retained their signed RC.12 agreement source. This package preserves the successful economics and the original RC.13 source refusal.

The official wheel SHA-256 is 546d503338fc85fbc708fac860fb5c3200ec84e320d9cd40a20f8e56439eb5de. The release source is 8aa36391db8cadd0fc80e74527261f6de66e31f9. All 810 installed wallet project files matched the official wheel. The directly installed Jobs 1.2.0 archive came from source 8f20f3622f909754c117db35a077d4fbe9c3efd5 and has SHA-256 9173b3e4f68d4dfaee77ed3db55e463325def257669345ccc6fbfcf2cc953d36.

The Flywheel produced 22 certified blocks. Its origin job paid 11 TEST. Two licences sold for 12,000 TEST each and their successors earned 3,200 TEST each. Final job escrow was zero. Manager produced five blocks for each of two 11-unit settlements and two blocks for an 11-unit refund. The direct normalization baseline matched the authored fixture.

On the same public certificate and checkpoint, the released RC.13 verifier accepted the original signed source 86b5dbd2a4f0d455a1c33411423fd4a91e31b2aa. With the actual RC.13 release source selected independently, it returned LedgerError and refused the certificate. The raw Flywheel receipt retains its own RC.12 label. This test establishes old-profile compatibility on the new wallet. A newly commissioned RC.13-source agreement requires the separately versioned application profile.

With the released wheel and Wasmtime 51.0.0 installed in Python 3.12, run `sha256sum --check SHA256SUMS` and `python -B verify_rc13_compatibility.py . --wheel /absolute/path/to/cryptogenesis_omega-0.1.0-py3-none-any.whl`. To additionally regenerate the refund proof with the Manager CLI, supply `--manager /absolute/path/to/AGIJobManager/scripts/integrations/sovereign_work.py` at the commit in provenance.json. The independent readback must reproduce verified-compatibility.json.
