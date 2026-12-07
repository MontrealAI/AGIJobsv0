"""Check the retained npm installations, loopback receipts and browser evidence."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = '8f20f3622f909754c117db35a077d4fbe9c3efd5'
if not __debug__:
    raise SystemExit('Run Python without optimization so that evidence assertions are enabled.')


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_blob(path):
    data = path.read_bytes()
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


audits = {item['lockfile']: item for item in read(ROOT / 'npm-audits/index.json')}
assert len(audits) == 11
runtime = ROOT / 'project-runtime'
graphs = read(runtime / 'graphs.json')
assert len(graphs) == 10
assert {g['lockfile'] for g in graphs} | {'apps/onebox/package-lock.json'} == set(audits)
clients = []
for graph in graphs:
    audit = audits[graph['lockfile']]
    project = Path(graph['lockfile']).parent
    files = runtime / 'results' / '-'.join(project.parts)
    receipt = read(files / 'receipt.json')
    assert receipt['sourceCommit'] == SOURCE and receipt['project'] == str(project)
    assert receipt['manifestSha256'] == graph['manifestSha256'] == audit['manifestSha256']
    assert receipt['lockSha256'] == graph['lockfileSha256'] == audit['lockfileSha256']
    assert audit['exitCode'] == receipt['install']['exitCode'] == 0
    assert receipt['install']['command'][:2] == ['npm', 'ci']
    assert (files / 'npm-ci.log').stat().st_size and receipt['npmVersion'] == '10.8.2'
    result = read(files / 'loopback.json')
    assert result == receipt['runtime']
    assert result['nodeVersion'] == 'v22.23.3' and result['resolvedWebSocketVersion'] == '8.23.1'
    assert result['connection'] == '127.0.0.1' and result['transactionCount'] == 0
    assert set(result['rpcMethods']) == {'eth_chainId', 'eth_blockNumber', 'eth_call'}
    assert (result['chainId'], result['blockNumber'], result['decodedContractReturn']) == (31337, 42, '42')
    clients.append(result['library'])
    if receipt['originalProjectTests']:
        assert receipt['originalProjectTests']['exitCode'] == 0
        assert (files / 'original-tests.log').stat().st_size
assert sorted(clients) == ['ethers'] * 9 + ['viem']

onebox = ROOT / 'onesmoke'
receipt = read(onebox / 'browser-receipt.json')
manifest = onebox / 'replay/package.json'
lock = onebox / 'replay/package-lock.json'
component = onebox / 'replay/src/components/MermaidDiagram.tsx'
assert receipt['sourceCommit'] == SOURCE
assert git_blob(manifest) == 'd49899c805df888d405e3c308fab17be5336d765'
assert git_blob(lock) == receipt['lockGitBlob'] == '2a558272ccbe563465f4674190cb76876e50fecd'
assert git_blob(component) == receipt['componentGitBlob'] == 'd8b5c321b5a5d36f9f2218a3a487557d09921a2c'
assert digest(component) == receipt['componentSha256']
assert digest(lock) == receipt['lockSha256'] == audits['apps/onebox/package-lock.json']['lockfileSha256']
assert digest(manifest) == audits['apps/onebox/package-lock.json']['manifestSha256']
assert digest(onebox / 'rendered-component.png') == receipt['screenshotSha256']
assert receipt['browser'] == '151.0.7922.34' and receipt['svgVisible']
assert not receipt['pageErrors'] and not receipt['publicRequests']
assert receipt['firstRenderedLabels'] == ['Commission', 'Validate']
assert receipt['secondRenderedLabels'] == ['Validate', 'Settle']
assert receipt['sanitizedElementsAfterUpdate'] > receipt['sanitizedElementsAfterMount'] > 0
mermaid = read(onebox / 'npm-ls.json')['dependencies']['mermaid']
assert mermaid['version'] == receipt['mermaid'] == '10.9.8'
assert mermaid['dependencies']['dompurify']['version'] == receipt['dompurify'] == '3.5.0'
assert 'src/components/MermaidDiagram.tsx' in read(onebox / 'bundle-metafile.json')['inputs']
print('Verified ten separate Ethereum-client loopback receipts and the Onebox browser receipt across all eleven audited projects.')
