# Jobs native source scans and dependency audits

This directory preserves 21 original GitHub Actions ZIPs with their public verification receipts. Each original retains its exact service SHA-256 and canonical Git blob identity. The index links each result to the producer job, immutable application commit and independent acquisition job.

Fifteen CodeQL archives cover three scopes on five application commits. Both Python scopes reported two unused imports and a test fixture file mode on 436d0f2 and f860b81. All three scopes recorded zero findings on 6de2271, 0cbcdf6, and 8f20f36. Each JavaScript scan covered 17 source files with 201 distinct rules. Each Python scan covered its 22 required files with 172 distinct rules.

Six dependency audit archives cover root full and production scopes for three commits. Production checks initially failed for 15 of 22 tracked lockfiles. After the first repair, one pnpm check still returned a nonzero status. On 8f20f36 all 22 production lockfiles passed. The root production audit still reports 19 low and 39 moderate findings. The root full audit reports 25 low and 86 moderate findings. Both root reports record zero high and critical findings. The original negative reports and precise exit statuses are preserved alongside the later passes.

Run `sha256sum --check SHA256SUMS` after extracting the portable ZIP. The per-scope verified JSON documents retain the raw finding locations or lockfile-specific results. Each raw CodeQL or audit report remains individually available in its original ZIP.
