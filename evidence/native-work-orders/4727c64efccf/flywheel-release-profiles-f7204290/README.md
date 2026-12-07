# Five-application TEST histories on the two released wallets

These are two independent local qualification runs of Flywheel `f7204290e5c35b196c908c6d3e803f792a834368` and Manager `557542b9b6f1f3c12b4e487053bc25f284396b19` with the packaged Jobs compiler from merged main `4727c64efccf0461cbc04c6f28e501f80de69566`. Both runs used isolated, source-only Python interpreters and the exact published wallets. The corrected RC.13 operator authenticated the installed release files before native imports. Each archive records its own fresh signed chain. The GitHub-hosted workflow produces separate receipts with independent source and run identities. [Flywheel source](https://github.com/MontrealAI/AGI-Alpha-Invention-Flywheel-Lab/commit/f7204290e5c35b196c908c6d3e803f792a834368) · [Manager source](https://github.com/MontrealAI/AGIJobManager/commit/557542b9b6f1f3c12b4e487053bc25f284396b19) · [Jobs source](https://github.com/MontrealAI/AGIJobsv0/commit/4727c64efccf0461cbc04c6f28e501f80de69566)

| Archive | Foundation source | Authenticated wallet files | Signed blocks | SHA-256 |
| --- | --- | ---: | ---: | --- |
| `rc12.zip` | `86b5dbd2a4f0d455a1c33411423fd4a91e31b2aa` | 709 | 22 | `f62f2e9fa3e64c91f791c4a828e6fac9fbed2a874201d625a2d23b2557424b26` |
| `rc13.zip` | `8aa36391db8cadd0fc80e74527261f6de66e31f9` | 810 | 22 | `8dd3660b7dd9d5978ca7a6ef5a908c66dc6b4e4c48babb81418946aafdbf0a42` |

Each native wallet verified the original signed commission and two distinct licence-funded successor Jobs against its retained checkpoint. The origin received 11 TEST units. Each licence sold for 12,000 TEST units and each successor received 3,200 TEST units. The qualified asset retained its owner, both buyers retained their operating rights and 260,544 total TEST units were conserved with zero final Job escrow. The origin certificate rejected the other release’s trusted source. Substituting that source in either successor agreement changes its committed specification. All participants and values are fixtures controlled by one administrator. The direct normalization baseline produced the same output.

`index.json` identifies the components, each independently retained head, the wheel digests and the SHA-256 of every archive member. The archives contain the normal producer’s stdout, original report, public genesis, sealed blocks, source-bound work orders and synthetic disclosures. A read-only Python profiler captured the actual native certificate, asset description and Manager return values so the historical RC.12 report could retain its original format. Both executions used the unchanged Flywheel entry point. RC.13 also retained an identical certificate through its new ordinary output. The fixture kept its signing keys in memory.

## Reproduce the verification

In two clean Python 3.12 environments, install the official wheel for each selected release together with Wasmtime 51.0.0. Keep both original wheel files. Run each command using the interpreter for the matching release.

```sh
sha256sum --check SHA256SUMS
"$RC12_PYTHON" -I -B -X pycache_prefix=/dev/null verify-release-profile.py --profile rc12 --wheel "$RC12_WHEEL"
"$RC13_PYTHON" -I -B -X pycache_prefix=/dev/null verify-release-profile.py --profile rc13 --wheel "$RC13_WHEEL"
```

The verifier checks the genuine release wheel and its complete installed wallet contents, enforces the indexed archive digest and member manifest, then replays all seals and checks the three obligations, asset rights and opposite-source controls. Compare the output with `rc12-readback.json` or `rc13-readback.json`. The original archives use the public source revisions and synthetic fixed-input test described in `index.json`. [RC.12 release](https://github.com/MontrealAI/CRYPTOGENESIS/releases/tag/sovereign-testnet-v0.1.0-rc.12) · [RC.13 release](https://github.com/MontrealAI/CRYPTOGENESIS/releases/tag/sovereign-testnet-v0.1.0-rc.13)

## Prior source qualification

`previous-source-qualification.json` identifies the earlier signed fixtures, exact program revisions and ZIP digests. The first pair also has a permanent evidence directory. Between Flywheel `c70dad89` and `f7204290`, only the hosted artifact workflow changed. Between Manager `6f9ec0bb` and `557542b9`, only its hosted release workflow and source inventory changed. A separate comparison matched all 26 files in Manager’s integration directory. The archives above were freshly commissioned from the final pair of Git objects. [Earlier evidence](https://github.com/MontrealAI/AGIJobsv0/tree/30574d12a4febdb668fc457089b6f81e4cb95a7c/evidence/native-work-orders/4727c64efccf/flywheel-release-profiles-2ed1a31a)

`ordinary-acceptance/` contains the separate output of the application’s uninstrumented release-profile acceptance command. The default historic form, explicit RC.12 and source-qualified RC.13 each produced a fresh 22-block history. Its controls rejected the wrong wallet, missing or substituted trusted source, an opposite-source origin and a substituted successor. Its head and receipt digests are kept separate from the two archived runs.
