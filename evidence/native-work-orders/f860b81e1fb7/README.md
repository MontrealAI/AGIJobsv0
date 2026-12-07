# SOVEREIGN Ω native application qualification

AGIJobsv0 source `f860b81e1fb74fc9f1c474edd6399190e2078e32` produced the enclosed unsigned Work Orders 1.2.0 archive. Its SHA-256 is `46289da9f4c8ddf033da7254999d5e2081eb0ef166d84dc4b9c8c923d6ab2aaf`. Both application runs loaded the compiler extracted from these bytes. The four application revisions and frozen RC.12 wallet identity are in `provenance.json`.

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

The portable archive is `AGIJobs-SOVEREIGN-Work-Orders-1.2.0-native-TEST-evidence-f860b81e1fb7.zip` (8,052,500 bytes). Its SHA-256 is `10092110c35307f3bc29b1a71befb420dce5c94df788e53dbbe7e25b45c28810`. Its internal `SHA256SUMS` SHA-256 is `72d110b53404319a186674da05d3c77ce4a214760d98909a40e43afd81cab9e8`.
