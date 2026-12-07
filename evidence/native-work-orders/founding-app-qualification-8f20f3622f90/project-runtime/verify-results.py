"""Validate the retained project receipts against the independently verified lock inventory."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
results = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'results'
source = '8f20f3622f909754c117db35a077d4fbe9c3efd5'
graphs = json.loads((ROOT / 'graphs.json').read_text())
assert len(graphs) == 10
found = Counter()
summary = []
for graph in graphs:
    project = Path(graph['lockfile']).parent
    directory = results / '-'.join(project.parts)
    receipt = json.loads((directory / 'receipt.json').read_text())
    runtime = json.loads((directory / 'loopback.json').read_text())
    assert receipt['runtime'] == runtime
    assert receipt['project'] == str(project) and receipt['sourceCommit'] == source
    assert receipt['manifestSha256'] == graph['manifestSha256']
    assert receipt['lockSha256'] == graph['lockfileSha256']
    assert receipt['install']['exitCode'] == 0 and receipt['install']['command'][:2] == ['npm', 'ci']
    assert '--ignore-scripts' not in receipt['install']['command']
    assert 'added ' in (directory / 'npm-ci.log').read_text()
    assert runtime['nodeVersion'] == 'v22.23.3' and receipt['npmVersion'] == '10.8.2'
    assert runtime['resolvedWebSocketVersion'] == '8.23.1'
    assert runtime['connection'] == '127.0.0.1' and runtime['transactionCount'] == 0
    assert (runtime['chainId'], runtime['blockNumber'], runtime['decodedContractReturn']) == (31337, 42, '42')
    assert runtime['validatedEthCallSelector'] == '0x3fa4f245'
    assert set(runtime['rpcMethods']) == {'eth_chainId', 'eth_blockNumber', 'eth_call'}
    found[runtime['library']] += 1
    test = receipt['originalProjectTests']
    if test is not None:
        assert test['exitCode'] == 0
        plain = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', (directory / 'original-tests.log').read_text())
        assert test['expectedPassLine'] in plain
    summary.append({
        'project': str(project),
        'client': runtime['library'],
        'version': runtime['libraryVersion'],
        'originalTests': test['expectedPassLine'] if test else None,
        'receiptSha256': hashlib.sha256((directory / 'receipt.json').read_bytes()).hexdigest(),
    })
assert found == Counter({'ethers': 9, 'viem': 1})
assert {entry['originalTests'] for entry in summary if entry['originalTests']} == {'# pass 7', '17 passed'}
print(json.dumps({'sourceCommit': source, 'installations': len(summary), 'clients': dict(found), 'projects': summary}, indent=2))
