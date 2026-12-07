# Decoder compatibility adapter

The `index.js`, `index.d.ts` and `license` files are unmodified from decode-uri-component 0.5.1, which decodes successive percent-encoded runs in one pass. The package is MIT licensed.

The legacy Web3 query parser calls this package through CommonJS. `index.cjs` only exposes the upstream default export through that interface; the decoding algorithm is unchanged. The Jobs runtime uses Node 22.23.3.

Source: https://www.npmjs.com/package/decode-uri-component/v/0.5.1

Upstream npm archive integrity: `sha512-vWHQkXgg2cE3BB4rR0c+PYw9BCQzLoNIRMI7AunIkZst74tw/vpPp7VLoYtsR/cy1f55g3XDWUslfeCZjiZJyA==`

Upstream index.js SHA-256: `6a86ac891edf15c5efa0841ebb31935e3669d58b98318b57d7b08a4530317cb0`

Remove the override when the wallet dependency chain directly supports the patched upstream ES module.
