FROM node:22.23.3-alpine

WORKDIR /app

COPY package.json package-lock.json ./
COPY vendor/braces/braces-3.0.4-agi.1.tgz ./vendor/braces/braces-3.0.4-agi.1.tgz
COPY vendor/native-adapters/decode-uri-component-0.5.1.tgz vendor/native-adapters/agijobs-node-gyp-tar-1.0.0.tgz ./vendor/native-adapters/
# The root lockfile includes native modules without Alpine prebuilt binaries.
RUN apk add --no-cache --virtual .build-deps python3 make g++ \
    && npm ci --omit=dev \
    && apk del .build-deps

COPY services/alpha-bridge ./services/alpha-bridge

ENV NODE_ENV=production
EXPOSE 50052
CMD ["node", "services/alpha-bridge/src/server.js"]
