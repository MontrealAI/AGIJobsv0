# AGI Jobs v0 (v2) — Alpha Bridge gRPC Proxy

[![CI (v2)](https://github.com/MontrealAI/AGIJobsv0/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/MontrealAI/AGIJobsv0/actions/workflows/ci.yml)
[![Containers](https://github.com/MontrealAI/AGIJobsv0/actions/workflows/containers.yml/badge.svg?branch=main)](https://github.com/MontrealAI/AGIJobsv0/actions/workflows/containers.yml)

Alpha Bridge exposes a gRPC façade for the Alpha agent HTTP API. It normalises metadata headers, streams plan requests, and maps
HTTP errors to canonical gRPC status codes so orchestrators and validators can integrate through a single binary interface.

For bounded on-chain work, use the distinct [JobRegistry v2 integration](../../integrations/alpha-agent/README.md). This planner proxy does not verify assignments, execute missions, submit results, or prove settlement.

## Service behaviour

- Loads the protobuf definition from `proto/alpha_bridge.proto` and publishes the `AlphaBridge` service via `@grpc/grpc-js`.【F:services/alpha-bridge/src/server.js†L1-L40】
- Accepts plan requests, history payloads, and metadata, forwarding them to the configured HTTP endpoint while preserving trace
  headers and consent flags.【F:services/alpha-bridge/src/server.js†L41-L140】
- Converts HTTP error responses into gRPC statuses using an explicit map (400→INVALID_ARGUMENT, 503→UNAVAILABLE, etc.).【F:services/alpha-bridge/src/server.js†L19-L70】
- Provides helper utilities for JSON parsing, metadata normalisation, and header projection to keep the adapter deterministic.

```mermaid
flowchart LR
    gRPCClient --> AlphaBridgeServer
    AlphaBridgeServer --> AlphaHTTP[Alpha Agent HTTP API]
    AlphaBridgeServer -->|Status mapping| gRPCClient
```

## Running locally

From the repository root, install the locked dependencies and start the bridge on the loopback address used below.

```bash
npm ci
ALPHA_BRIDGE_BIND=127.0.0.1:50051 node services/alpha-bridge/src/server.js
```

Set `ALPHA_AGENT_URL` to point the proxy at your Alpha agent deployment. Use `grpcurl` to test the bridge:

```bash
grpcurl -plaintext -import-path services/alpha-bridge/proto -proto alpha_bridge.proto \
  -d '{"utterance":"summarise the job"}' localhost:50051 agi.alpha.bridge.v1.AlphaBridge/Plan
```

## Docker image

The `containers.yml` workflow builds the bridge and tests its gRPC listener. Build from the repository root so the image receives the root lockfile and its vendored packages. This command publishes the bridge’s default container port 50052 on local port 50051.

```bash
docker build -f services/alpha-bridge/Dockerfile -t alpha-bridge .
docker run --rm -p 127.0.0.1:50051:50052 -e ALPHA_AGENT_URL=https://alpha-agent alpha-bridge
```

This proxy keeps the superintelligent machine’s orchestration stack accessible to gRPC clients while retaining owner-level control
over metadata, consent flags, and error handling.
