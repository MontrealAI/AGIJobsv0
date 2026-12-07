FROM node:22.23.3-bookworm-slim AS base

WORKDIR /app

ENV CYPRESS_INSTALL_BINARY=0
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 make g++ \
    && rm -rf /var/lib/apt/lists/*
COPY package.json package-lock.json ./
COPY vendor/braces/braces-3.0.4-agi.1.tgz ./vendor/braces/braces-3.0.4-agi.1.tgz
COPY vendor/native-adapters/decode-uri-component-0.5.1.tgz vendor/native-adapters/agijobs-node-gyp-tar-1.0.0.tgz ./vendor/native-adapters/
RUN npm ci

COPY apps ./apps

RUN npx tsc -p apps/operator/tsconfig.json \
  && npm prune --omit=dev

FROM node:22.23.3-bookworm-slim

WORKDIR /app

ENV NODE_ENV=production

COPY --from=base /app/node_modules ./node_modules
COPY --from=base /app/apps/operator/dist ./apps/operator/dist
COPY apps/operator/telemetry.ts ./apps/operator/telemetry.ts
COPY apps/operator/tsconfig.json ./apps/operator/tsconfig.json

VOLUME ["/data/logs", "/data/state"]
ENV ENERGY_LOG_DIR=/data/logs
ENV TELEMETRY_STATE_FILE=/data/state/operator-telemetry-state.json

CMD ["node", "apps/operator/dist/telemetry.js"]
