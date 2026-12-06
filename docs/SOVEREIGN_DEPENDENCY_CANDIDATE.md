# AGI Jobs v0 dependency candidate

The registry reported 20 high and one critical finding on the parent lockfile. The candidate's full audit reported four high and zero critical findings. Removing the unused direct Web3 dependency confined the remaining high findings to the legacy Truffle development toolchain. The production-only audit reported zero high and critical findings, 14 moderate findings and 11 low findings. The full audit and the hosted container OS image findings still require resolution before release.

A clean dependency install ran under Node.js 22.23.3 with npm 10.9.9 and package lifecycle scripts disabled. All 94 dependency compatibility tests and 56 Discovery transport tests passed. These covered the existing Web3 storage publication entry points in their isolated modes, the Hardhat CLI and exact EAS wire encoding. The application sources and chain configuration match the parent.

The tested `package-lock.json` SHA-256 is `91040a6516a510e9047e3ce386790db99d102a703e55f1e6a69580c32430f52d`. The hosted SOVEREIGN work-order package and historical source-inventory failures have their own receipts. [Work-order PR](https://github.com/MontrealAI/AGIJobsv0/pull/4037) · [Container qualification](https://github.com/MontrealAI/AGIJobsv0/actions/runs/47673448585)
