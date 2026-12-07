# SOVEREIGN TEST Work Orders 1.2.0

This distribution compiles unsigned TEST work orders. It records the Jobs checkout used to produce the distribution. Signing, submission and settlement require separately authorized software and operators.

## Verify and run

Obtain the package SHA-256 from the authenticated release or the exact qualification run. Run the following commands in a new directory containing the downloaded ZIP, replacing the placeholder with that independently obtained digest.

```sh
printf '%s  %s\n' '<expected-sha256>' AGIJobs-SOVEREIGN-Work-Orders-1.2.0.zip | sha256sum -c -
python3 -m zipfile -e AGIJobs-SOVEREIGN-Work-Orders-1.2.0.zip installed
cd installed
node --test packages/successor-core/test/sovereign-work-order.test.mjs
```

Use Node 22.23.3 or 24.22.3 for these compiler tests. The earlier package guides are included under `docs/sovereign-work-orders/`. `SOURCE.json` identifies the current source and the SHA-256 of the 1.1.0 predecessor. `SOURCE.v1.1.json` and `SOURCE.v1.json` retain the original edition records. The source profile reports its financial and publication holds separately from the installed test results.

## Verify a source checkout

Use an ordinary checkout at the exact published source, with its recorded ancestor history available. Supply the manifest SHA-256 from the same independently authenticated source selection. Verify the manifest and the verifier's own SHA-256 against the manifest before running the verifier.

```sh
python3 -I scripts/release/sovereign-integration-source.py \
  --source '<exact-git-commit>' --manifest-sha256 '<expected-manifest-sha256>' --mode installed
```

Installed mode checks the complete filesystem, Git index and committed tree. Tracked mode permits generated output outside the tracked tree while checking all tracked file contents, modes and the index. Each installed Discovery qualification records the paired Alpha source and its separate release decision.
