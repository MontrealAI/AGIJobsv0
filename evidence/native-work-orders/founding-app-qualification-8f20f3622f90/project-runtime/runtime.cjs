const { strict: assert } = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');
const { once } = require('node:events');
const local = createRequire(path.resolve('package.json'));
const declarations = local('./package.json').dependencies;
const library = declarations.viem ? 'viem' : 'ethers';
const loaded = local(library);
const fromClient = createRequire(local.resolve(library));
const wsPath = fromClient.resolve('ws/package.json');
assert.ok(wsPath.startsWith(path.resolve('node_modules') + path.sep));
assert.ok(local.resolve(library).startsWith(path.resolve('node_modules') + path.sep));
const wsVersion = JSON.parse(fs.readFileSync(wsPath, 'utf8')).version;
assert.equal(wsVersion, '8.23.1');
const { WebSocketServer } = fromClient('ws');
let clientInfo = path.dirname(local.resolve(library));
while (!fs.existsSync(path.join(clientInfo, 'package.json')) ||
       JSON.parse(fs.readFileSync(path.join(clientInfo, 'package.json'), 'utf8')).name !== library) {
  const parent = path.dirname(clientInfo);
  assert.notEqual(parent, clientInfo);
  clientInfo = parent;
}
const version = JSON.parse(fs.readFileSync(path.join(clientInfo, 'package.json'), 'utf8')).version;
const observed = [];
const contractAddress = '0x0000000000000000000000000000000000000001';
const words = '0x' + '2a'.padStart(64, '0');
const server = new WebSocketServer({ host: '127.0.0.1', port: 0 });
const expectedSelector = '0x3fa4f245';
const receipts = [];
server.on('connection', (socket, request) => {
  receipts.push(request.socket.remoteAddress);
  socket.on('message', (bytes) => {
    const input = JSON.parse(bytes);
    function reply(message) {
      const { id, method, params } = message;
      observed.push(method);
      const bundle = { jsonrpc: '2.0', id };
      if (method === 'eth_chainId') return { ...bundle, result: '0x7a69' };
      if (method === 'eth_blockNumber') return { ...bundle, result: '0x2a' };
      if (method === 'eth_call' && params[0].data === expectedSelector &&
          params[0].to.toLowerCase() === contractAddress) return { ...bundle, result: words };
      return { ...bundle, error: { code: -32601, message: 'Method or call mismatch' } };
    }
    socket.send(JSON.stringify(Array.isArray(input) ? input.map(reply) : reply(input)));
  });
});

async function check() {
  await once(server, 'listening');
  const url = 'ws://127.0.0.1:' + server.address().port;
  let chainId, height, value;
  if (library === 'ethers') {
    const rpc = new loaded.WebSocketProvider(url);
    try {
      chainId = Number((await rpc.getNetwork()).chainId);
      height = await rpc.getBlockNumber();
      const contract = new loaded.Contract(contractAddress, ['function value() view returns (uint256)'], rpc);
      value = await contract.value();
    } finally {
      await rpc.destroy();
    }
  } else {
    const rpc = loaded.createPublicClient({ transport: loaded.webSocket(url, { retryCount: 0 }) });
    try {
      chainId = await rpc.getChainId();
      height = Number(await rpc.getBlockNumber());
      value = await rpc.readContract({
        address: contractAddress,
        abi: loaded.parseAbi(['function value() view returns (uint256)']),
        functionName: 'value'
      });
    } finally {
      const rpcClient = await rpc.transport.getRpcClient();
      rpcClient.close();
    }
  }
  assert.equal(chainId, 31337);
  assert.equal(height, 42);
  assert.equal(value, 42n);
  assert.deepEqual(new Set(observed), new Set(['eth_chainId', 'eth_blockNumber', 'eth_call']));
  assert.ok(receipts.length && receipts.every(address => address === '127.0.0.1'));
  console.log(JSON.stringify({
    nodeVersion: process.version, library, libraryVersion: version, resolvedWebSocketVersion: wsVersion,
    connection: '127.0.0.1', rpcMethods: observed, chainId, blockNumber: height,
    validatedEthCallSelector: expectedSelector, decodedContractReturn: value.toString(),
    transactionCount: 0
  }));
}

const deadline = setTimeout(() => { console.error('Timed out checking local RPC'); process.exit(1); }, 30000);
check().then(() => { clearTimeout(deadline); server.close(() => process.exit(0)); }).catch(error => {
  console.error(error.stack);
  for (const client of server.clients) client.terminate();
  server.close(() => process.exit(1));
});
