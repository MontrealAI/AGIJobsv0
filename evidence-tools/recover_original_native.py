import io
import json
import os
import runpy
import sys
import tempfile
import zipfile
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def trusted(name, digest):
    path = ROOT / name
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Evidence program digest differs")
    return runpy.run_path(str(path))

acquire = trusted("capture_public_codeql.py", "acc7fd97779f9fe57f25fabf2ef51eef2e13a3b5f24a16acb36f7ac916a9a245")
native = trusted("native_work_orders_evidence.py", "ada0334ee1a1a2aed37975c5cc32d49915b22cb477da16fbb32ff1bf49db218d")
require, digest, fetch = (acquire[k] for k in ("require","sha","fetch"))
RECEIPT = {
  "archiveBytes": 8055291,
  "archiveGitBlob": "dd1e71b16a75e20bb8f2c5be843ace8690a26259",
  "archiveSha256": "d9f58d8ddf9fe8ea1da119cb1be402c1908f2700d940c9a7bf50fcf1bcc6142e",
  "certificates": 34,
  "fileCount": 60,
  "flywheelReceiptSha256": "b060bc8695d69c2e38ec628699937f723889274331e3bb256fc84eb93e26954a",
  "histories": 4,
  "managerReceiptSha256": "204c4db3e4c4158a31915966d02e97fd161de5a420dda426b9ef17f5c077a5a9",
  "outcomesSha256": "a324481440beb6707d869db2a00282252c409652502a7739dcc8bf2dcb263fbc",
  "productSha256": "9173b3e4f68d4dfaee77ed3db55e463325def257669345ccc6fbfcf2cc953d36",
  "publicManifestSha256": "7e61806f6c61f08bc80a9c5efcb6ca1768cb7b8a50aa99a1c9e7e965c1a08ceb",
  "source": "8f20f3622f909754c117db35a077d4fbe9c3efd5"
}
ORIGINAL = 16034732452
ORIGINAL_BYTES = 8055605
ORIGINAL_SHA = "00b3a86add53dca8f979434aa31be560e3aecfff9385e1b54599a22716fbbf63"
ACQUISITION_SOURCE = "daaff935d8142785bae2db67a0e070a45356875f"
REPLAY_RUN = 47761784978
REPLAY_JOB = 146437689929

def extract_and_transport(original, part):
    require(0 <= part < native["TRANSFER_PARTS"], "Invalid transfer section")
    require(len(original) == ORIGINAL_BYTES and digest(original) == ORIGINAL_SHA, "Original outer ZIP differs")
    name = native["FRESH"]
    with zipfile.ZipFile(io.BytesIO(original)) as z:
        member = "__w/_temp/native-secondary/" + name
        require(z.namelist() == [member] and z.testzip() is None, "Original hosted layout differs")
        package = z.read(member)
    require(len(package) == RECEIPT["archiveBytes"] and digest(package) == RECEIPT["archiveSha256"] and
            native["canonical_blob"](package) == RECEIPT["archiveGitBlob"], "Native original differs")
    with zipfile.ZipFile(io.BytesIO(package)) as z:
        require(set(z.namelist()) == native["public_paths"]() | {"SHA256SUMS"} and
                len(z.namelist()) == RECEIPT["fileCount"] and z.testzip() is None, "Unexpected native contents")
        for path, field in (("SHA256SUMS","publicManifestSha256"),("verified-outcomes.json","outcomesSha256"),
                            ("manager/replay-report.json","managerReceiptSha256"),("flywheel/certified/replay-report.json","flywheelReceiptSha256"),
                            ("work-orders/"+native["PACKAGE"],"productSha256")):
            require(digest(z.read(path)) == RECEIPT[field], "Original public evidence differs")
    receipt = native["dump"](RECEIPT)
    require(digest(receipt) == "80a8b773fe9d4dd319bfcddf9abee38635b2fa4a0839636107533effb6291a87" and
            native["canonical_blob"](receipt) == "22aea6b79672ee0fbb38c7d303afcdbdb0d8d1da", "Producer's public receipt differs")
    with tempfile.TemporaryDirectory(prefix="public-native-transport-") as temp:
        target = Path(temp)
        (target/name).write_bytes(package)
        (target/"receipt.json").write_bytes(receipt)
        native["transfer"](target, part, RECEIPT["archiveSha256"])

def run(part):
    meta = json.loads(fetch(f"/actions/artifacts/{ORIGINAL}",65536))
    job = json.loads(fetch(f"/actions/jobs/{REPLAY_JOB}",262144))
    require(meta["id"] == ORIGINAL and meta["workflow_run"]["id"] == REPLAY_RUN and
            meta["workflow_run"]["head_sha"] == ACQUISITION_SOURCE and meta["workflow_run"]["repository_id"] == 1031364470 and
            meta["size_in_bytes"] == ORIGINAL_BYTES and meta["digest"] == "sha256:" + ORIGINAL_SHA and
            meta["name"] == "five-application-native-public-evidence-8f20f3622f90", "Unrecognized original")
    require(job["id"] == REPLAY_JOB and job["run_id"] == REPLAY_RUN and job["conclusion"] == "success" and
            job["name"] == "Fresh independently observed Manager and Flywheel TEST histories", "Original native job differs")
    extract_and_transport(fetch(f"/actions/artifacts/{ORIGINAL}/zip",ORIGINAL_BYTES), part)

if __name__ == "__main__":
    try:
        os.umask(0o077)
        if len(sys.argv) != 2:
            raise ValueError("Expected one public section")
        run(int(sys.argv[1]))
    except Exception as error:
        print("Public transfer failed: " + type(error).__name__ +
              (": " + str(error) if type(error) is ValueError else ""), file=sys.stderr)
        sys.exit(1)
