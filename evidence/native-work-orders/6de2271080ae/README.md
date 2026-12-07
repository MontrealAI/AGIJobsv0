# SOVEREIGN Ω native application qualification

AGIJobsv0 source `6de2271080ae79d14971fc0a23c2c3552d7b952b` produced the enclosed unsigned Work Orders 1.2.0 archive. Its SHA-256 is `93b8d6bb5d17952b130fc0039a03dee3c579a279f575ca91646c3cb08778b85c`. Both application runs loaded the compiler extracted from these bytes. The four application revisions and frozen RC.12 wallet identity are in `provenance.json`.

The Flywheel replay contains 22 signed certificates on one locally administered TEST chain. The origin job paid 11 TEST units. Two licence purchases of 12,000 TEST units funded two successor jobs, each of which paid 3,200 TEST units. The replay ended with zero job escrow. The instrument showed no measured advantage over direct normalization.

The Manager replay ran three separate local TEST histories. The legacy and sponsor-bound routes each settled an 11-unit job in five blocks. The cancellation case refunded 11 units in two blocks. Both settlement routes exercised five negative controls. Native job identifiers, consumed order digests, terminal checkpoints, payments and refunds are recorded in `verified-outcomes.json`.

## Read back the evidence

Use Python 3.12, OpenSSL 3.5 or newer with ML-DSA-65 and SLH-DSA-SHA2-128f, and the frozen RC.12 Python wheel with Wasmtime 51.0.0. The original wheel comes from the [controlled TEST release](https://github.com/MontrealAI/CRYPTOGENESIS/releases/tag/sovereign-testnet-v0.1.0-rc.12). Compare it with the SHA-256 in `provenance.json`.

From the unpacked evidence directory, run the following.

```sh
sha256sum --check SHA256SUMS
python -B verify_public.py . > /tmp/sovereign-checked-outcomes.json
```

To also regenerate the refund proof with the original Manager CLI, add `--manager /absolute/path/to/AGIJobManager/scripts/integrations/sovereign_work.py` to the readback command. Use the Manager revision recorded in `provenance.json`.

The readback independently processes each public certificate, reconstructs the terminal state commitments, checks the signed-chain job records and capital allocation, and binds the stored orders to their receipt digests. `flywheel/certified/replay-report.json` and `manager/replay-report.json` are original producer outputs. The certificate and order directories contain only the positive fixtures' public evidence. Temporary delivery packets and signing material were excluded. This evidence covers one administrator and valueless TEST.

The portable archive is `AGIJobs-SOVEREIGN-Work-Orders-1.2.0-native-TEST-evidence-6de2271080ae.zip` (8,052,929 bytes). Its SHA-256 is `3562c99c7198659e1ffba706d0e560075c51c849ef2984d75df679ad24395b4b`. Its internal `SHA256SUMS` SHA-256 is `f2776b87b07d4eb23d39cb9af17ae9e3ea3b491b5d718215a3d96fc2a4fd891c`.
