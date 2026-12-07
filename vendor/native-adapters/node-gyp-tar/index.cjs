'use strict';

const { Duplex, Readable } = require('node:stream');
const { finished } = require('node:stream/promises');
const upstream = require('upstream-tar');

exports.extract = function extract(options) {
  if (options.file) return upstream.extract(options);
  return Duplex.from(async (source) => {
    const input = Readable.from(source, { objectMode: false });
    try {
      await upstream.extract({ ...options, input: input.iterator({ destroyOnReturn: false }) });
      // node-gyp hashes the entire download, including bytes after the archive terminator.
      await finished(input.resume());
    } finally {
      input.destroy();
    }
  });
};
