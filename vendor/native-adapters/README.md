# Native dependency adapters

The original Web3 query parser uses CommonJS. Its decoder includes the unmodified upstream decode-uri-component 0.5.1 implementation, type declarations and MIT license. A CommonJS entry exposes the same function. The upstream archive integrity and source digest are recorded in [the decoder provenance](decode-uri-component/UPSTREAM.md).

Node-gyp 11.5.0 extracts Node headers either from a local archive or through a writable stream. The node-gyp adapter delegates extraction to the exact patched upstream tar 8.1.4 package and drains the original stream so node-gyp hashes the entire response. Node-gyp independently checks that digest against the Node release checksums. The npm lock retains the registry archive integrity for tar.

Rebuild both local packages from the repository root with Node 22.23.3 and npm 10.8.2. The lockfile records the integrity of each packed result.

```sh
for package in decode-uri-component node-gyp-tar; do
  npm pack "./vendor/native-adapters/$package" --ignore-scripts --pack-destination ./vendor/native-adapters
done
npm ci
node --test scripts/security/test/native-dependency-adapters.test.cjs
```
