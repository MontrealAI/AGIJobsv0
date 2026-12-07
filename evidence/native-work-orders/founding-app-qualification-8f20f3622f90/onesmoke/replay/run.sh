#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
: "${NODE22:?Set NODE22 to a Node 22.23.3 executable}"
: "${NPM_CLI:?Set NPM_CLI to the npm 10.8.2 npm-cli.js file}"
: "${ESBUILD:?Set ESBUILD to an esbuild 0.25.12 executable}"
: "${CHROME_HEADLESS_SHELL:?Set CHROME_HEADLESS_SHELL to Chrome for Testing 151.0.7922.34}"
export PATH="$(dirname -- "$NODE22"):$PATH"
test "$("$NODE22" --version)" = v22.23.3
test "$("$NODE22" "$NPM_CLI" --version)" = 10.8.2
test "$("$ESBUILD" --version)" = 0.25.12
export ONEBOX_APP="$PWD"
export ONEBOX_OUTPUT="${ONEBOX_OUTPUT:-$PWD/result}"
mkdir -p "$ONEBOX_OUTPUT"
"$NODE22" "$NPM_CLI" ci --no-audit --no-fund
"$ESBUILD" probe.tsx --bundle --platform=browser --format=iife --jsx=automatic '--define:process.env.NODE_ENV="production"' --outfile=served/bundle.js --metafile="$ONEBOX_OUTPUT/bundle-metafile.json"
"$NODE22" "$NPM_CLI" ls --all --json mermaid dompurify > "$ONEBOX_OUTPUT/npm-ls.json"
python3 browser.py
