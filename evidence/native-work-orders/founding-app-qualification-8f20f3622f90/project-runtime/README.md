# Ethereum client regression on ten repaired package graphs

This replay installs each project from the Git objects of AGIJobsv0 commit `8f20f3622f909754c117db35a077d4fbe9c3efd5`. It verifies each package manifest and lockfile against the exact high-severity production audit, runs native npm lifecycle hooks, and resolves the Ethereum client and its ws dependency within the independent installation. [Candidate source](https://github.com/MontrealAI/AGIJobsv0/tree/8f20f3622f909754c117db35a077d4fbe9c3efd5) · [Hosted audit](https://github.com/MontrealAI/AGIJobsv0/actions/runs/47760320779)

The local WebSocket server accepts read-only Ethereum JSON-RPC calls. Every client reads chain ID 31337 and block height 42, encodes the `value()` selector, and decodes a uint256 of 42. The server checks the selector and destination address. Each receipt records the observed RPC methods, detected Ethereum library version, selected ws version, source digests and install command. Economic-Power and Validator Constellation also exercise their committed original tests with development dependencies installed. The other eight projects exercise their production installation. The separate Onebox directory covers the eleventh repaired project with a real Chromium mount and update.

Use Python 3, Git, tar, the referenced complete Git checkout, Node 22.23.3 and npm 10.8.2. An npm cache may be shared across sequential installations. Each installation has an independent, disposable project directory. This command writes new output to `replay-results/`.

```sh
python3 run.py --repo /path/to/AGIJobsv0 \
  --node /path/to/node-22.23.3/bin/node \
  --npm-cli /path/to/npm-10.8.2/bin/npm-cli.js \
  --cache /path/to/npm-cache
```

The first Economic-Power harness isolated only the demo folder. Its original test recorded a missing release configuration because the scenario looks up `deployment-config/mainnet.json` from the repository root. The completed replay supplies the whole committed repository. An initial production-only Phase 8 install encountered an unrelated ambient Playwright installation through the host's `NODE_PATH`. The isolated replay clears that variable and executes the ordinary project lifecycle. The first standalone Validator Constellation extraction also lacked its inherited root TypeScript configuration. Its replay uses the full source archive. All three initial observations are retained under `fixture-diagnostics/`.
