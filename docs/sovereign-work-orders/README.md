# SOVEREIGN TEST work orders 1.1.0

This package turns one sealed evidence order from AGI Alpha into an unsigned catalog reconciliation order for SOVEREIGN TEST. The sponsor sets the native TEST amount, authorized roles and certified deadline separately in AGIJobManager.

Verify the downloaded archive's SHA-256 against its producer receipt. Extract it into a new directory, then run the following commands there with Node 22.23.3 or 24.22.3. The distributed compiler uses Node's built-in modules.

```sh
node --test packages/successor-core/test/sovereign-work-order.test.mjs
node integrations/alpha-agent/sovereign-work-order.mjs alpha-order.json EVIDENCE-JOB-ID > work-order.json
```

Supply the verified Alpha export in `alpha-order.json` and the exact evidence order ID. A successful command writes the sealed parent order's digest and its handoff and source hashes. Inspect its exit status before using the output. The original budget retains its original currency.

`SOURCE.json` identifies the combined source, both contributing revisions and the historical package digest. `SOURCE.v1.json` records the original 1.0.0 build. This package signs no transactions and carries no financial authority.
