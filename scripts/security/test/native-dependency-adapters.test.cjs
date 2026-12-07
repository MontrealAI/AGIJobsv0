'use strict';

const assert = require('node:assert/strict');
const { createHash, randomBytes } = require('node:crypto');
const fs = require('node:fs');
const { createRequire } = require('node:module');
const os = require('node:os');
const path = require('node:path');
const { Readable, Transform } = require('node:stream');
const { pipeline } = require('node:stream/promises');
const test = require('node:test');
const { pathToFileURL } = require('node:url');

test('legacy Web3 resolves the authenticated decoder and preserves query encoding', async () => {
  const fromRequest = createRequire(require.resolve('xhr-request'));
  const fromQuery = createRequire(fromRequest.resolve('query-string'));
  const decoderEntry = fromQuery.resolve('decode-uri-component');
  const upstream = path.join(path.dirname(decoderEntry), 'index.js');
  assert.equal(createHash('sha256').update(fs.readFileSync(upstream)).digest('hex'),
    '6a86ac891edf15c5efa0841ebb31935e3669d58b98318b57d7b08a4530317cb0');
  const decode = fromQuery('decode-uri-component');
  assert.equal(decode, (await import(pathToFileURL(upstream).href)).default);
  const query = fromRequest('query-string');
  assert.equal(query.parse('city=Montr%C3%A9al').city, 'Montréal');
  assert.equal(query.stringify({ city: 'Montréal' }), 'city=Montr%C3%A9al');
});

test('node-gyp extracts a file and a complete hashed download with tar 8', async (t) => {
  const fromGyp = createRequire(require.resolve('node-gyp/package.json'));
  const fromAdapter = createRequire(fromGyp.resolve('tar'));
  assert.equal(fromGyp('tar/package.json').name, '@agijobs/node-gyp-tar');
  assert.equal(fromAdapter('upstream-tar/package.json').version, '8.1.4');
  const adapter = fromGyp('tar');
  const tar = fromAdapter('upstream-tar');
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'node-gyp-tar-test-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const input = path.join(root, 'headers');
  fs.mkdirSync(input);
  const bytes = randomBytes(256 * 1024);
  fs.writeFileSync(path.join(input, 'node.h'), bytes);
  fs.writeFileSync(path.join(input, 'unselected.txt'), 'fixture');
  const archive = path.join(root, 'headers.tar.gz');
  await tar.create({ cwd: root, file: archive, gzip: true }, ['headers']);
  const archiveHash = createHash('sha256').update(fs.readFileSync(archive)).digest('hex');

  for (const mode of ['file', 'stream']) {
    const cwd = path.join(root, mode);
    fs.mkdirSync(cwd);
    const options = { cwd, strip: 1, filter: (name) => name.endsWith('.h') };
    if (mode === 'file') {
      await adapter.extract({ ...options, file: archive });
    } else {
      const hash = createHash('sha256');
      const checksum = new Transform({ transform(chunk, encoding, next) {
        hash.update(chunk);
        next(null, chunk);
      } });
      await pipeline(fs.createReadStream(archive, { highWaterMark: 997 }), checksum, adapter.extract(options));
      assert.equal(hash.digest('hex'), archiveHash);
    }
    assert.deepEqual(fs.readdirSync(cwd), ['node.h']);
    assert.deepEqual(fs.readFileSync(path.join(cwd, 'node.h')), bytes);
  }

  await assert.rejects(pipeline(Readable.from([Buffer.from('invalid archive')]),
    adapter.extract({ cwd: root })));
});
