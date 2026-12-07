import concurrent.futures, hashlib, io, json, tarfile, urllib.request, urllib.parse, zipfile
from pathlib import Path
base = Path(__file__).resolve().parent
rawbase = base / 'hosted'
audits = base / 'npm-audits'
audits.mkdir(exist_ok=True)
source = '8f20f3622f909754c117db35a077d4fbe9c3efd5'
tree = '9d5b3863c8ff2e52aa891b1ed1b2471473650c75'
pin = '7f5c43b1aec6b23d8f23d52fed4e6b5a69c8131fb8f2b1884bc50beba1693ea7'
alpha = '031bdb5d055c8bad896daa076baea2b5e17b242c'
H = lambda b: hashlib.sha256(b).hexdigest()
gith = lambda b: hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\x00' + b).hexdigest()
md = lambda p: json.loads(p.read_bytes())
if not __debug__:
    raise SystemExit('Run Python without optimization so that evidence assertions are enabled.')
artifact_index = {item['id']: item for item in md(base / 'hosted-artifacts.json')}
localPins = md(base / 'verified-input-blobs.json')
inputs = {}

def get(repo, sha, n):
    url = 'https://raw.githubusercontent.com/MontrealAI/' + repo + '/' + sha + '/' + urllib.parse.quote(n, safe='/')
    req = urllib.request.Request(url, headers={'User-Agent': 'AGIJobsv0-production-qualification'})
    for i in range(3):
        try:
            return urllib.request.urlopen(req, timeout=35).read()
        except OSError:
            if i == 2:
                raise

def verified(id):
    m = md(rawbase / f'{id}.json')
    record = artifact_index[id]
    archive = rawbase / f'{id}.zip'
    if archive.is_file():
        raw = archive.read_bytes()
    else:
        url = record['existingEvidenceUrl']
        expected_prefix = 'https://raw.githubusercontent.com/MontrealAI/AGIJobsv0/d7f9d6d2a0c7289f826c6c322c057bd852f1807c/evidence/native-work-orders/'
        assert url.startswith(expected_prefix)
        with urllib.request.urlopen(url, timeout=35) as response:
            raw = response.read()
    assert gith(raw) == record['gitBlob'] and record['id'] == m['id'] and record['digest'] == m['digest']
    assert m['sha'] == source and m['size'] == len(raw) and (m['digest'] == 'sha256:' + H(raw))
    z = zipfile.ZipFile(io.BytesIO(raw))
    assert not z.testzip() and len(z.namelist()) == len(set(z.namelist()))
    return z
z = verified(16034570358)
data = z.read('jobs-discovery-installed.tar.gz')
cust = json.loads(z.read('jobs-discovery-installed.tar.gz.custody.json'))
assert cust['jobsCommit'] == source and cust['jobsTree'] == tree and (cust['alphaCommit'] == alpha) and (cust['authority'] == 'none') and (cust['archiveBytes'] == 522906) and (H(data) == cust['archiveSha256'] == 'f08153488f1cf93dcc586ea5827717e1e67fe57ef33d6b0b01727fed8ddd7918')
tar = tarfile.open(fileobj=io.BytesIO(data), mode='r:gz')
mb = tar.extractfile('INSTALLED_SOURCE.json').read()
assert H(mb) == cust['installedManifestSha256'] == '61a971cec15275918f01ab0c6a7c299cf942883c1ae3bddd486567c719aadf43'
m = json.loads(mb)
sp = json.load(tar.extractfile('PRODUCER_SOURCE_PROOF.json'))
s = sp['source']
assert (s['sourceCommit'], s['sourceTree'], s['manifestSha256'], s['inputCount'], s['sourceBytes']) == (source, tree, pin, 5294, 212533059) and s['gitAndIndexVerified'] and (len(s['holds']) == 6)
assert not any((s[k] for k in ['releaseQualified', 'publicationApproved', 'executionApproved', 'settlementApproved']))
bmap = {}
for name, info in m['files'].items():
    b = tar.extractfile(name).read()
    assert H(b) == info['sha256'] and len(b) == info['bytes']
    if name not in ('PRODUCER_SOURCE_PROOF.json', 'README.txt'):
        bmap[name] = b
assert len(bmap) == 79
work = [('AGI-Alpha-Agent-v0', alpha, n.removeprefix('alpha/'), 'archive', n) if n.startswith('alpha/') else ('AGIJobsv0', source, n, 'archive', n) for n in bmap]
work += [('AGIJobsv0', source, n, 'input', n) for n in localPins]
work += [('AGIJobsv0', source, 'apps/onebox/package.json', 'input', 'apps/onebox/package.json')]

def check(t):
    repo, sha, name, kind, key = t
    raw = get(repo, sha, name)
    if kind == 'archive':
        assert raw == bmap[key], key
    else:
        if key in localPins:
            assert gith(raw) == localPins[key], key
        inputs[key] = H(raw)
    return key
with concurrent.futures.ThreadPoolExecutor(5) as pool:
    list(pool.map(check, work))
print('Independent public bytes matched for all 79 embedded package sources and 22 project inputs.', flush=True)
natives = []
for art, node, reportsha in [(16034051690, 'v22.23.3', '3f0dd82679e25063d6b09f18c707cc8d82866aafd00242fff615bd694bfba0f5'), (16034521360, 'v24.21.0', 'f2af0002a5f963345bc3611c5f719376530c455640f330e5d9333fc5f5db64b2')]:
    nz = verified(art)
    rd = nz.read('native-evidence.json')
    d = json.loads(rd)
    assert H(rd) == reportsha
    assert d['jobs'] == {'commit': source, 'tree': tree} and d['alpha']['commit'] == alpha and (d['node'] == node) and (d['capsule'] == {'sha256': H(data), 'manifestSha256': H(mb), 'bytes': len(data)})
    assert d['route'] == 'AGIALPHA' and d['authority'] == 'none' and (d['currencyCapBaseUnits'] == '0') and (len(d['files']) == 40) and (d['missionSeparation'] == {'distinctMissionIds': True, 'receiptCountsCombined': False, 'costLedgersCombined': False, 'primaryConstructionEventsAdded': 0, 'primaryReceiptEventsAdded': 1})
    for name, obj in d['files'].items():
        b = nz.read(name)
        assert len(b) == obj['bytes'] and H(b) == obj['sha256']
    natives.append({'node': node, 'artifactId': art, 'reportSha256': H(rd), 'sidecarsVerified': 40, 'originalMissionReceiptCount': 1, 'scope': d['scope']})
rz = verified(16034886161)
rc = json.loads(rz.read('native-evidence.json'))
assert rc['alphaCommit'] == '0385df4c9728db19c396e039cd04678eebfddb9e' and rc['route'] == 'AGIALPHA' and (rc['currencyCapBaseUnits'] == '0') and (rc['authority'] == 'none')
assert b'# pass 115' in rz.read('policy.tap') and b'Ran 29 tests' in rz.read('source-profile-tests.txt') and (json.loads(rz.read('current-source-profile.json'))['sourceCommit'] == source)
cz = verified(16033703130)
assert json.loads(cz.read('source.json'))['sourceCommit'] == source and b'# pass 162' in cz.read('runtime.tap') and (b'Ran 8 tests' in cz.read('archive.log')) and (b'Ran 3 tests' in cz.read('producer-tests.log'))
az = verified(16034307242)
sump = 'reports/release/dependency-audit/'
a = json.loads(az.read(sump + 'summary.json'))
assert a['status'] == 'passed' and a['source'] == {'commit': source, 'tree': tree, 'dirty': False} and (len(a['audits']) == 22)
projects = []
for q in a['audits']:
    assert q['status'] == 'passed' and q['exitCode'] == 0 and (q['vulnerabilities']['high'] == 0) and (q['vulnerabilities']['critical'] == 0)
    name = q['lockfile']
    if name not in localPins:
        continue
    manifest = name.rsplit('/', 1)[0] + '/package.json'
    assert q['lockfileSha256'] == inputs[name] and q['manifestSha256'] == inputs[manifest]
    b = az.read(sump + q['stdout'])
    counts = json.loads(b)['metadata']['vulnerabilities']
    assert counts == q['vulnerabilities']
    (audits / q['stdout']).write_bytes(b)
    (audits / q['stderr']).write_bytes(az.read(sump + q['stderr']))
    projects.append(q)
assert len(projects) == 11
(audits / 'index.json').write_text(json.dumps(projects, indent=2) + '\n')
result = {'sourceCommit': source, 'sourceTree': tree, 'sourceManifestSha256': pin, 'originalPublicCapsuleArtifactId': 16034570358, 'archiveBytes': len(data), 'archiveSha256': H(data), 'installedManifestSha256': H(mb), 'trackedFiles': s['inputCount'], 'trackedSourceBytes': s['sourceBytes'], 'embeddedSourceFilesVerifiedIndependently': len(bmap), 'nativeReceipts': natives, 'sourceRuntimeCases': 162, 'receiverPolicyCases': 115, 'historicalInventoryCases': 29, 'allProductionLocksPassed': 22, 'individuallyMatchedNonCultureAudits': 11, 'retainedPublicationHolds': s['holds'], 'authority': {'execution': False, 'publication': False, 'settlement': False}}
(base / 'independent-verification.json').write_text(json.dumps(result, indent=2) + '\n')
print('Verified all original hosted hashes, 80 native evidence files, 22 lockfile outcomes, eleven raw non-CULTURE reports and independent input Git bytes.', flush=True)
