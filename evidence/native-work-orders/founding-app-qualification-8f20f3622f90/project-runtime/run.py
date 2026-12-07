"""Replay the ten Ethereum dependency-graph tests from the pinned Jobs checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

SOURCE = '8f20f3622f909754c117db35a077d4fbe9c3efd5'
ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--repo', required=True, type=Path)
parser.add_argument('--node', required=True, type=Path)
parser.add_argument('--npm-cli', required=True, type=Path)
parser.add_argument('--cache', required=True, type=Path)
parser.add_argument('--results', type=Path, default=ROOT / 'replay-results')
parser.add_argument('--only', action='append')
args = parser.parse_args()
args.results.mkdir(parents=True, exist_ok=True)
assert subprocess.check_output(['git', '-C', args.repo, 'rev-parse', 'HEAD'], text=True).strip() == SOURCE
assert subprocess.check_output([args.node, '--version'], text=True).strip() == 'v22.23.3'
assert subprocess.check_output([args.node, args.npm_cli, '--version'], text=True).strip() == '10.8.2'
index = json.loads((ROOT / 'graphs.json').read_text())
env = dict(os.environ, npm_config_cache=str(args.cache), npm_config_fetch_retries='2', npm_config_fetch_timeout='60000', npm_config_loglevel='warn')
env.pop('NODE_PATH', None)  # Resolve only the graph under test, including lifecycle hooks.
def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()
def run(command, cwd, log):
    with log.open('w') as handle:
        subprocess.run(command, cwd=cwd, env=env, stdout=handle, stderr=subprocess.STDOUT, check=True, timeout=480)
def copy_source(repo, output, subtree):
    # Copy the committed files, including all project tests and postinstall hooks.
    names = subprocess.check_output(['git', '-C', repo, 'ls-tree', '-r', '--name-only', SOURCE, '--', subtree], text=True).splitlines()
    assert names
    for name in names:
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        data = subprocess.check_output(['git', '-C', repo, 'show', SOURCE + ':' + name])
        target.write_bytes(data)
        if os.access(repo / name, os.X_OK):
            target.chmod(0o755)

for item in index:
    sub = Path(item['lockfile']).parent
    if sub == Path('apps/onebox') or (args.only and str(sub) not in args.only):
        continue
    name = '-'.join(sub.parts)
    result = args.results / name
    result.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='jobs-app-runtime-') as work:
        work = Path(work)
        bins = work / 'tools-bin'
        bins.mkdir()
        (bins / 'node').symlink_to(args.node.resolve())
        (bins / 'npm').symlink_to(args.npm_cli.resolve())
        env['PATH'] = str(bins) + os.pathsep + os.environ.get('PATH', '')
        if sub in (Path('demo/Economic-Power-v0'), Path('demo/Validator-Constellation-v0/v2')):
            # The demos need the repository-level deployment registry and TypeScript config.
            with subprocess.Popen(['git', '-C', args.repo, 'archive', '--format=tar', SOURCE], stdout=subprocess.PIPE) as git:
                subprocess.run(['tar', '-x', '-C', work], stdin=git.stdout, check=True)
                assert git.wait() == 0
        else:
            copy_source(args.repo, work, str(sub))
        if sub == Path('packages/orchestrator'):
            copy_source(args.repo, work, 'attestation/eas')
        d = work / sub
        assert sha(d / 'package.json') == item['manifestSha256']
        assert sha(d / 'package-lock.json') == item['lockfileSha256']
        extra = sub in (Path('demo/Economic-Power-v0'), Path('demo/Validator-Constellation-v0/v2'))
        cmd = ['ci', '--no-audit', '--no-fund', '--prefer-offline']
        if not extra:
            cmd.append('--omit=dev')
        print('Installing', sub, flush=True)
        run([args.node, args.npm_cli, *cmd], d, result / 'npm-ci.log')
        with (result / 'loopback.json').open('w') as out, (result / 'loopback.stderr').open('w') as err:
            subprocess.run([args.node, ROOT / 'runtime.cjs'], cwd=d, env=env, stdout=out, stderr=err, check=True, timeout=60)
        runtime = json.loads((result / 'loopback.json').read_text())
        tests = None
        if extra:
            # The Validator's ordinary npm test pretest repeats npm ci. Run the same
            # real test runner directly after the already verified npm ci.
            if sub == Path('demo/Economic-Power-v0'):
                test = [args.node, args.npm_cli, 'test']
                expect = '# pass 7'
            else:
                test = [args.node, 'scripts/run-tests.js', '--runInBand']
                expect = '17 passed'
            run(test, d, result / 'original-tests.log')
            import re
            plain = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', (result / 'original-tests.log').read_text())
            assert expect in plain, plain[-1000:]
            tests = {'command': ['node', *test[1:]] if sub != Path('demo/Economic-Power-v0') else ['npm','test'], 'expectedPassLine': expect, 'exitCode': 0}
        assert sha(d / 'package-lock.json') == item['lockfileSha256']
        output = {'sourceCommit': SOURCE, 'project': str(sub), 'npmVersion': '10.8.2', 'manifestSha256': item['manifestSha256'],
                  'lockSha256': item['lockfileSha256'], 'install': {'command':['npm', *cmd], 'exitCode':0},
                  'runtime':runtime, 'originalProjectTests':tests}
        (result / 'receipt.json').write_text(json.dumps(output, indent=2) + '\n')
        print('Passed', sub, flush=True)
