# Five-application TEST histories on the two released wallets

These are two independent local qualification runs of Flywheel `2ed1a31a144ecdc25f103a735fe57176bb6ab476` and Manager `78d4dcca8fce86241123556d9598ddc4fecc164d` with the packaged Jobs compiler from merged main `4727c64efccf0461cbc04c6f28e501f80de69566`. These runs predate a later correction to Manager’s Python import verification. Their receipts apply to the sources and installations recorded here. The Flywheel pull request and its hosted workflow have separate identities. [Flywheel source](https://github.com/MontrealAI/AGI-Alpha-Invention-Flywheel-Lab/commit/2ed1a31a144ecdc25f103a735fe57176bb6ab476) · [Manager source](https://github.com/MontrealAI/AGIJobManager/commit/78d4dcca8fce86241123556d9598ddc4fecc164d) · [Jobs source](https://github.com/MontrealAI/AGIJobsv0/commit/4727c64efccf0461cbc04c6f28e501f80de69566)

| Archive | Foundation source | Authenticated wallet files | Signed blocks | SHA-256 |
| --- | --- | ---: | ---: | --- |
| `rc12.zip` | `86b5dbd2a4f0d455a1c33411423fd4a91e31b2aa` | 709 | 22 | `4a1000785422e85fb7101b8438150df7bf55c8b3de7a0c63eaac602ea259a054` |
| `rc13.zip` | `8aa36391db8cadd0fc80e74527261f6de66e31f9` | 810 | 22 | `094adb04ded59add14b9d5d29a6547e83137c85608cebd182eec05087afedad0` |

Each native wallet verified the original signed commission and two distinct licence-funded successor Jobs against its retained checkpoint. The origin received 11 TEST units. Each licence sold for 12,000 TEST units and each successor received 3,200 TEST units. The qualified asset retained its owner, both buyers retained their operating rights and 260,544 total TEST units were conserved with zero final Job escrow. The origin certificate rejected the other release’s trusted source. Substituting that source in either successor agreement changes its committed specification. All participants and values are fixtures controlled by one administrator. The direct normalization baseline produced the same output.

`index.json` identifies the components, each independently retained head, the wheel digests and the SHA-256 of every archive member. The archives contain the normal producer’s stdout, original report, public genesis, sealed blocks, source-bound work orders and synthetic disclosures. A read-only Python profiler captured the actual native certificate, asset description and Manager return values so the historical RC.12 report could retain its original format. Both executions used the unchanged Flywheel entry point. RC.13 also retained an identical certificate through its new ordinary output. The archives contain no signing keys.

## Reproduce the verification

In two clean Python 3.12 environments, install the official wheel for each selected release together with Wasmtime 51.0.0. Keep both original wheel files. Run each command using the interpreter for the matching release.

```sh
sha256sum --check SHA256SUMS
"$RC12_PYTHON" -I -B -X pycache_prefix=/dev/null verify-release-profile.py --profile rc12 --wheel "$RC12_WHEEL"
"$RC13_PYTHON" -I -B -X pycache_prefix=/dev/null verify-release-profile.py --profile rc13 --wheel "$RC13_WHEEL"
```

The verifier checks the genuine release wheel and its complete installed wallet contents, enforces the indexed archive digest and member manifest, then replays all seals and checks the three obligations, asset rights and opposite-source controls. Compare the output with `rc12-readback.json` or `rc13-readback.json`. The original archives use the public source revisions and synthetic fixed-input test described in `index.json`. [RC.12 release](https://github.com/MontrealAI/CRYPTOGENESIS/releases/tag/sovereign-testnet-v0.1.0-rc.12) · [RC.13 release](https://github.com/MontrealAI/CRYPTOGENESIS/releases/tag/sovereign-testnet-v0.1.0-rc.13)
