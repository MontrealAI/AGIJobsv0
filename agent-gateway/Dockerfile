# syntax=docker/dockerfile:1

FROM node:22.23.3-alpine3.23 AS base-build
WORKDIR /app
RUN apk upgrade --no-cache && apk add --no-cache python3 make g++ \
    && apk upgrade --no-cache \
    && ln -sf python3 /usr/bin/python
ENV PYTHON=/usr/bin/python3 \
    CYPRESS_INSTALL_BINARY=0 \
    npm_config_cypress_skip_binary_download=1 \
    NPM_CONFIG_AUDIT=false \
    NPM_CONFIG_FUND=false \
    NPM_CONFIG_FETCH_RETRIES=5 \
    NPM_CONFIG_FETCH_RETRY_MINTIMEOUT=20000 \
    NPM_CONFIG_FETCH_RETRY_MAXTIMEOUT=180000 \
    NPM_CONFIG_FETCH_TIMEOUT=600000 \
    NPM_CI_MAX_ATTEMPTS=5 \
    NPM_CI_RETRY_DELAY=10
COPY scripts/docker/npm-ci-retry.sh /usr/local/bin/npm-ci-retry.sh
RUN chmod +x /usr/local/bin/npm-ci-retry.sh

FROM base-build AS builder
COPY package.json package-lock.json ./
COPY vendor/braces/braces-3.0.4-agi.1.tgz ./vendor/braces/braces-3.0.4-agi.1.tgz
COPY vendor/native-adapters/decode-uri-component-0.5.1.tgz vendor/native-adapters/agijobs-node-gyp-tar-1.0.0.tgz ./vendor/native-adapters/
RUN npm-ci-retry.sh
COPY . .
RUN npm run build:gateway \
    && npm prune --omit=dev \
    && npm cache clean --force

FROM node:22.23.3-alpine3.23 AS runner
ENV NODE_ENV=production \
    NPM_CONFIG_AUDIT=false \
    NPM_CONFIG_FUND=false
WORKDIR /app
COPY --from=builder /app/package.json ./
COPY --from=builder /app/package-lock.json ./
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder --chown=node:node /app/agent-gateway/dist ./agent-gateway/dist
COPY --from=builder /app/scripts/start-telemetry.sh ./scripts/start-telemetry.sh
RUN apk upgrade --no-cache \
    && chmod +x ./scripts/start-telemetry.sh \
    && mkdir -p /app/storage /app/logs /app/agent-gateway/dist/storage /app/agent-gateway/dist/logs \
    && chown node:node /app/storage /app/logs /app/agent-gateway/dist/storage /app/agent-gateway/dist/logs \
    && rm -rf /usr/local/lib/node_modules/npm /usr/local/bin/npm /usr/local/bin/npx /root/.npm
USER node
CMD ["node", "agent-gateway/dist/agent-gateway/index.js"]
