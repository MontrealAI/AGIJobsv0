'use strict';

const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {createHash} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const schema = 'agijobsv0/sovereign-integration-protected-scope/v1';
const controls = Object.freeze({
  manifestSha256: 'config/sovereign-integration-source-v1.json',
  verifierSha256: 'scripts/release/sovereign-integration-source.py',
  scopeVerifierSha256: 'tools/security/sovereign-integration-protected-scope.cjs',
});

function selected(readGit, source) {
  const paths = [controls.manifestSha256, controls.verifierSha256].sort();
  const present = readGit('ls-tree', '--name-only', source, '--', ...paths).trim();
  if (!present) return false;
  assert.deepEqual(present.split('\n'), paths, 'Incomplete SOVEREIGN integration profile');
  return true;
}

function verify(root, source, readGit, changes) {
  assert.match(source, /^[0-9a-f]{40}$/);
  assert.equal(readGit('rev-parse', 'HEAD').trim(), source);
  const pin = process.env.JOBS_SOVEREIGN_MANIFEST_SHA256;
  assert.match(pin || '', /^[0-9a-f]{64}$/, 'An independently supplied SOVEREIGN manifest digest is required');
  const digests = {};
  let manifest;
  for (const [key, name] of Object.entries(controls)) {
    const file = path.join(root, name);
    assert.equal(fs.realpathSync(file), file, 'Indirect SOVEREIGN control: ' + name);
    const descriptor = fs.openSync(file, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW | fs.constants.O_NONBLOCK);
    try {
      const before = fs.fstatSync(descriptor, {bigint: true});
      assert.ok(before.isFile() && before.size <= 2_000_000n && (before.mode & 0o111n) === 0n,
        'SOVEREIGN control must be a bounded nonexecutable regular file: ' + name);
      const buffer = Buffer.alloc(Number(before.size) + 1);
      let size = 0, read;
      while (size < buffer.length && (read = fs.readSync(descriptor, buffer, size, buffer.length - size, null))) size += read;
      const raw = buffer.subarray(0, size);
      const after = fs.fstatSync(descriptor, {bigint: true});
      for (const field of ['dev', 'ino', 'mode', 'size', 'mtimeNs', 'ctimeNs']) assert.equal(after[field], before[field]);
      assert.equal(BigInt(size), before.size);
      const blob = createHash('sha1').update('blob ' + size + '\0').update(raw).digest('hex');
      assert.equal(readGit('ls-tree', source, '--', name).trim(), '100644 blob ' + blob + '\t' + name,
        'SOVEREIGN control differs from committed bytes: ' + name);
      digests[key] = createHash('sha256').update(raw).digest('hex');
      if (key === 'manifestSha256') manifest = raw;
    } finally { fs.closeSync(descriptor); }
  }
  assert.equal(digests.manifestSha256, pin, 'SOVEREIGN manifest differs from external selection');
  const {changes: expected} = JSON.parse(manifest.toString('utf8'));
  for (const key of ['verifierSha256', 'scopeVerifierSha256']) {
    const entry = expected[controls[key]];
    assert.ok(entry && entry.mode === '100644' && entry.workflowPin === false, 'Unpinned SOVEREIGN verifier');
    assert.equal(entry.sha256, digests[key], 'SOVEREIGN verifier differs from the externally selected manifest');
  }
  const env = Object.fromEntries(Object.entries(process.env).filter(([key]) =>
    !key.startsWith('GIT_') && key !== 'NODE_OPTIONS' && key !== 'NODE_PATH'));
  Object.assign(env, {GIT_CONFIG_NOSYSTEM: '1', GIT_CONFIG_GLOBAL: '/dev/null', GIT_ALLOW_PROTOCOL: '',
    GIT_NO_REPLACE_OBJECTS: '1', GIT_NO_LAZY_FETCH: '1', GIT_OPTIONAL_LOCKS: '0', GIT_TERMINAL_PROMPT: '0'});
  const result = JSON.parse(execFileSync('python3', ['-I', controls.verifierSha256,
    '--source', source, '--manifest-sha256', pin, '--mode', 'tracked'], {
    cwd: root, env, encoding: 'utf8', timeout: 180_000, maxBuffer: 2_000_000,
  }));
  assert.equal(result.scope, 'tracked');
  assert.equal(result.state, 'INTEGRATION_SOURCE_VERIFIED');
  assert.equal(result.generatedFilesOutOfScope, true);
  assert.equal(result.manifestSha256, pin);
  assert.equal(result.sourceCommit, source);
  assert.equal(result.sourceTree, readGit('rev-parse', source + '^{tree}').trim());
  assert.equal(result.gitAndIndexVerified, true);
  assert.ok(Number.isSafeInteger(result.inputCount) && result.inputCount > 0);
  assert.ok(Number.isSafeInteger(result.sourceBytes) && result.sourceBytes > 0);
  assert.ok(Array.isArray(result.holds));
  for (const key of ['releaseQualified', 'publicationApproved', 'executionApproved', 'settlementApproved'])
    assert.equal(result[key], false);
  return {...result, ...digests, schema, admitted: [...changes].sort(),
    completeTrackedSourceVerified: true, generatedFilesOutOfScope: true, packageSourceProofRequiredSeparately: true};
}

module.exports = {schema, controls, selected, verify};
