"""Authenticate the selected wheel, native history, origin, licences and two successors."""
import argparse
import hashlib
import importlib
from importlib import metadata
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile

if not sys.dont_write_bytecode or sys._xoptions.get('pycache_prefix') != os.devnull:
    raise SystemExit('Use Python -I -B -X pycache_prefix=/dev/null for this release readback.')

BASE = Path(__file__).resolve().parent
PROFILES = {
    'rc12': ('86b5dbd2a4f0d455a1c33411423fd4a91e31b2aa', '42e11f9d8785177619185d01a7aae1ece285920780accd10e08af76060533e39'),
    'rc13': ('8aa36391db8cadd0fc80e74527261f6de66e31f9', '546d503338fc85fbc708fac860fb5c3200ec84e320d9cd40a20f8e56439eb5de'),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def wallet_bytes(wheel, expected):
    require(digest(wheel.read_bytes()) == expected, 'Unexpected release wheel')
    distribution = metadata.distribution('cryptogenesis-omega')
    site = Path(distribution.locate_file('')).resolve(strict=True)
    packages = ('cryptogenesis', 'qualification', 'sovereign_compute')
    with zipfile.ZipFile(wheel) as bundle:
        expected_members = {name for name in bundle.namelist() if name.split('/', 1)[0] in packages and not name.endswith('/')}
        installed = {path.relative_to(site).as_posix() for package in packages for path in (site / package).rglob('*')
                     if path.is_file() and '__pycache__' not in path.relative_to(site).parts}
        require(expected_members == installed, 'Installed files differ from the wheel inventory')
        for name in expected_members:
            path = site / name
            require(not path.is_symlink() and path.read_bytes() == bundle.read(name), f'Installed wheel mismatch at {name}')
    for package in packages:
        require(list(importlib.import_module(package).__path__) == [str(site / package)], 'Wrong imported wallet package')
    return len(expected_members)


def unpack(archive, destination, entry):
    require(archive.stat().st_size == entry['archiveBytes'] and digest(archive.read_bytes()) == entry['archiveSha256'],
            'Archive differs from the independently selected evidence index')
    expected = set(entry['members'])
    with zipfile.ZipFile(archive) as bundle:
        require(len(bundle.infolist()) == len(expected) and set(bundle.namelist()) == expected, 'Unexpected archive members')
        for name in sorted(expected):
            path = Path(name)
            require(not path.is_absolute() and '..' not in path.parts, 'Unexpected path in stored evidence')
            raw = bundle.read(name)
            require(digest(raw) == entry['members'][name], f'Archive member differs at {name}')
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)


def verify(root, entry, profile, source, wallet_count):
    from cryptogenesis import sdk, wallet
    from qualification.frontier_capture_campaign import campaign_history
    from sovereign_compute import frontier_capture, native_jobs, native_sdk, omega_assets, omega_capital

    report = wallet.read_json(root / 'certified/replay-report.json')
    head = entry['head']
    require(report == wallet.read_json(root / 'producer-stdout.json') and report['head'] == head
            and wallet.read_json(root / 'retained-head.json') == head and head['height'] == 22, 'Report or head mismatch')
    certificate = wallet.read_json(root / 'witness/origin-certificate.json')
    if profile == 'rc13':
        require(report['foundation'] == {'release': 'rc13', 'source':source, 'installedWalletMembers':wallet_count,
                                       'wheelSha256':PROFILES[profile][1]}, 'Wrong RC.13 wallet declaration')
        stored = root / 'certified/harness-certificate.json'
        require(digest(stored.read_bytes()) == report['harness_certificate_sha256']
                and certificate == wallet.read_json(stored), 'Portable origin certificate differs from the native return')
    else:
        require(report['rc12_source'] == source and 'foundation' not in report and 'RC.12' in report['scope'],
                'Historical receipt format or identity differs')
    history = campaign_history(root / 'certified/history', head)
    try:
        parent = frontier_capture.verify(history, head, source, certificate)
        other = PROFILES['rc12' if profile == 'rc13' else 'rc13'][0]
        try:
            frontier_capture.verify(history, head, other, certificate)
        except ValueError as e:
            require('independently selected chain or source' in str(e), 'Unexpected opposite-source error')
        else:
            raise ValueError('Opposite source validated the origin certificate')
        require(parent['job'] == report['harness_job'] and parent['accounting']['paid'] == report['harness_paid_test_units'] == 11,
                'Wrong origin settlement')
        chain = history.ledger
        asset = wallet.read_json(root / 'witness/asset-description.json')
        asset_proof = omega_assets.prove(chain, 1, asset)
        pins = {'chain_id':head['chain_id'], 'height':head['height'], 'tip':head['block_id'], 'root':head['state_root']}
        owner = chain.state['accounts']['worker-0']['compute_id']
        require([r['buyer'] for r in report['successors']] == ['sponsor-2','sponsor-3'], 'Wrong cohort')
        seen = set()
        for idx, outcome in enumerate(report['successors'], 1):
            packet = wallet.read_json(root / f'witness/job-{idx}.json')
            order = (root / f'witness/order-{idx}.json').read_bytes()
            agreement = packet['agreement']
            require(packet['workOrderSha256'] == digest(order) == outcome['order_sha256'], 'Wrong work order')
            require(agreement['source'] == source and agreement['chain_id'] == head['chain_id']
                    and frontier_capture.policy_id(packet['policy']) == agreement['policy']
                    and frontier_capture.rights_id(packet['rights']) == agreement['rights'], 'Wrong agreement authority')
            if profile == 'rc13':
                require(agreement == outcome['agreement'], 'Source receipt differs from observed agreement')
            licensing = omega_assets.verify(asset_proof, genesis=chain.genesis, pins=pins,
                                          principal=chain.state['accounts'][outcome['buyer']]['compute_id'])
            require(licensing['owner_id'] == owner and licensing['qualification'] == 'exact-settled-job'
                    and licensing['principal']['can_operate'] and licensing['principal']['operation_sequence'] == 1,
                    'Ownership or operating rights differ from signed settlement')
            tx = outcome['purchase']['transaction']
            seen.add(tx)
            allocation = omega_capital.inspect(chain, tx)
            require(allocation['status'] == 'settled' and allocation['basis']['buyer'] == outcome['buyer']
                    and allocation['job'] == outcome['job'] and int(allocation['gross_units']) == outcome['sale_test_units'] == 12_000,
                    'Licence proceeds or reinvestment differ from signed outcome')
            proof = native_sdk.record_proof(chain,'jobs',outcome['job'])
            job = native_sdk.verify_record_proof(proof,head['state_root'],'jobs',outcome['job'])
            require(job['status'] == 'settled' and job['spec'] == outcome['spec'] == frontier_capture.agreement_id(agreement)
                    and job['evidence'] == outcome['opening'] and job['escrow'] == outcome['escrow_test_units'] == 0
                    and native_jobs.payable(job) == outcome['paid_test_units'] == 3200,
                    'Native Job or source-qualified settlement differs')
            require(frontier_capture.agreement_id({**agreement,'source':other}) != job['spec'], 'Opposite source matched a successor')
        supply = sdk.native_supply(chain)
        require(len(seen) == 2 and supply == report['native_supply'] and supply['job_escrow'] == '0', 'Wrong residual custody')
        return {'profile':profile, 'source':source, 'wheelSha256':PROFILES[profile][1], 'verifiedWalletMembers':wallet_count,
                'archiveSha256':entry['archiveSha256'], 'certifiedBlocks':head['height'], 'head':head,
                'originJob':parent['job'],'originPaidTestUnits':11,'licences':2,'licencePriceTestUnits':12000,
                'successorJobs':2,'eachSuccessorPaidTestUnits':3200,'oppositeSourceRejected':True,
                'totalTestUnits':supply['total'],'jobEscrowTestUnits':'0','externalValidation':False}
    finally:
        history.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', required=True, choices=tuple(PROFILES))
    parser.add_argument('--wheel', required=True, type=Path)
    args=parser.parse_args()
    index=json.loads((BASE/'index.json').read_text())
    entry=index['localRuns'][args.profile]
    source,expected=PROFILES[args.profile]
    require(entry['source'] == source, 'Wrong indexed release source')
    count=wallet_bytes(args.wheel,expected)
    with TemporaryDirectory(prefix='flywheel-foundation-readback-') as directory:
        root=Path(directory)
        unpack(BASE/f'{args.profile}.zip',root,entry)
        print(json.dumps(verify(root,entry,args.profile,source,count),indent=2,sort_keys=True))


if __name__=='__main__':
    main()
