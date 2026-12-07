'use strict';

const assert = require('node:assert/strict');
const {spawnSync} = require('node:child_process');
const path = require('node:path');
const test = require('node:test');
const {controls, selected} = require('./sovereign-integration-protected-scope.cjs');

test('the original edition is distinct from either incomplete native control selection', () => {
  const source = 'b'.repeat(40);
  const paths = [controls.manifestSha256, controls.verifierSha256].sort();
  const selection = output => selected((...args) => {
    assert.deepEqual(args, ['ls-tree', '--name-only', source, '--', ...paths]);
    return output;
  }, source);
  assert.equal(selection(''), false);
  assert.equal(selection(paths.join('\n') + '\n'), true);
  for (const only of paths) assert.throws(() => selection(only), /Incomplete SOVEREIGN integration profile/);
});

test('real current dependency and inherited-ledger callers refuse missing and substituted pins', () => {
  const root = path.resolve(__dirname, '../..');
  for (const [pin, reason] of [['', /independently supplied SOVEREIGN manifest digest/],
    ['0'.repeat(64), /SOVEREIGN manifest differs from external selection/]]) {
    for (const argv of [['tools/security/validate-codeql-remediation.mjs', '--require-closed'],
      ['scripts/security/check-dependency-preservation.cjs', 'source']]) {
      const result = spawnSync(process.execPath, argv, {cwd: root, timeout: 120_000, maxBuffer: 4_000_000,
        encoding: 'utf8', env: {...process.env, JOBS_SOVEREIGN_MANIFEST_SHA256: pin}});
      assert.ifError(result.error);
      assert.equal(result.status, 1);
      assert.match(result.stderr, reason);
    }
  }
});
