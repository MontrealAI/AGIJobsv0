"""Verify public TEST Manager qualification receipts independently, without signing keys."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from cryptogenesis import ledger, sdk
from cryptogenesis.submission import transaction_id
from qualification.checkpoint_sync import state_head
from qualification.frontier_capture_campaign import campaign_history
from sovereign_compute import frontier_capture as capture, native_sdk

SOURCES = {"rc12": "86b5dbd2a4f0d455a1c33411423fd4a91e31b2aa", "rc13": "8aa36391db8cadd0fc80e74527261f6de66e31f9"}


def must(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def replay(archive, release):
    source = SOURCES[release]
    other = SOURCES["rc12" if release == "rc13" else "rc13"]
    public = {"work-order.json", "replay-report.json", "cancellation/refund-certificate.json"}
    runs = (("legacy", 5), ("bound", 5), ("cancellation", 2))
    for name, height in runs:
        public.update(f"{name}/{path}" for path in ("job.json", "references.json", "proof.json", "history/genesis.json"))
        public.update(f"{name}/history/seals/{i:08}.json" for i in range(1, height + 1))
    with TemporaryDirectory() as tmp, ZipFile(archive) as z:
        root = Path(tmp)
        must(len(z.infolist()) == len(public) and set(z.namelist()) == public and z.testzip() is None, "public inventory")
        for name in sorted(public):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(z.read(name))
        report = read(root / "replay-report.json")
        must(report["foundation"]["source"] == source and report["foundation"]["release"] == release, "selected profile")
        order = (root / "work-order.json").read_bytes()
        results = []
        for (name, height), result in zip(runs, report["results"], strict=True):
            folder = root / name
            job = read(folder / "job.json")
            agreement = job["agreement"]
            proof = read(folder / "proof.json")
            references = read(folder / "references.json")
            must("financial_authority" not in read(folder / "history/genesis.json"), "valueless history required")
            must(source == agreement["source"] == result["agreementSource"], "signed agreement source")
            must(sha256(order).hexdigest() == job["workOrderSha256"], "work order changed")
            must(capture.agreement_id(agreement) == proof["agreement"] and result["oppositeProfileRefused"] is True, "agreement ID")
            actions = ("commission", "submit", "review", "accept", "settle") if height == 5 else ("commission", "resolution")
            bodies = [read(folder / f"history/seals/{i:08}.json")["native_block"]["body"] for i in range(1, height + 1)]
            actual = {action: {"height": i, "transaction": transaction_id(body["transactions"][0])}
                      for i, (action, body) in enumerate(zip(actions, bodies, strict=True), 1)}
            must(references == actual and all(len(b["transactions"]) == 1 for b in bodies), "commission/resolution references")
            body = bodies[-1]
            head = {"height": height, "chain_id": body["chain_id"], "state_root": body["state_root"], "block_id": ledger.block_id(body)}
            history = campaign_history(folder / "history", head)
            try:
                must(state_head(history.ledger) == head, "full certified checkpoint replay")
                key = capture.job_id(agreement)
                record = native_sdk.verify_record_proof(native_sdk.record_proof(history.ledger, "jobs", key), head["state_root"], "jobs", key)
                must(key == proof["job"] and record["spec"] == proof["agreement"], "same committed on-chain job")
                accounting = proof["accounting"]
                must(record["escrow"] == 0 and sdk.native_supply(history.ledger)["job_escrow"] == "0", "unreleased escrow")
                must(accounting["paid" if height == 5 else "refunded"] == 11, "native payment/refund")
                if height == 2:
                    certificate = read(folder / "refund-certificate.json")
                    verified = capture.verify(history, head, source, certificate, policy=job["policy"], rights=job["rights"])
                    must(verified == proof, "fresh receipt readback")
                    try:
                        capture.verify(history, head, other, certificate, policy=job["policy"], rights=job["rights"])
                    except ledger.LedgerError as error:
                        must("certificate differs from the independently selected chain or source" in str(error), "opposite source refusal")
                    else:
                        raise ValueError("wrong independent source verified")
            finally:
                history.close()
            results.append({"name": name, "finalHead": head, "agreementId": proof["agreement"], "jobId": key,
                            "status": proof["status"], "accounting": accounting, "source": source})
        must(len({row["finalHead"]["chain_id"] for row in results}) == 3, "distinct test chains")
        return {"release": release, "source": source, "archiveSha256": sha256(archive.read_bytes()).hexdigest(),
                "publicMembers": len(public), "certifiedBlocks": sum(n for _, n in runs), "results": results,
                "scope": "one-administrator valueless TEST; settlement disclosures intentionally private; full public refund replay"}


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--release", choices=tuple(SOURCES), required=True)
    args=p.parse_args()
    print(json.dumps(replay(args.archive, args.release), sort_keys=True, indent=2))
