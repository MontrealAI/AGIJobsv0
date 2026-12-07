import base64
import hashlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import sysconfig
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

REPO = "MontrealAI/AGIJobsv0"
SOURCE = "8f20f3622f909754c117db35a077d4fbe9c3efd5"
TREE = "9d5b3863c8ff2e52aa891b1ed1b2471473650c75"
MANIFEST = "7f5c43b1aec6b23d8f23d52fed4e6b5a69c8131fb8f2b1884bc50beba1693ea7"
PACKAGE = "AGIJobs-SOVEREIGN-Work-Orders-1.2.0.zip"
PRODUCT = "9173b3e4f68d4dfaee77ed3db55e463325def257669345ccc6fbfcf2cc953d36"
ARTIFACT = 16033474280
PRODUCER_RUN = 47760320345
ARTIFACT_SHA = "ada89cdae90eff00860123b5cac1caa37c30f434e78f9872e06661ed731b2512"
REFERENCE_COMMIT = "7017dc02799f5d551c73ef6cf279f26da2b68e23"
REFERENCE_PATH = "evidence/native-work-orders/f860b81e1fb7/AGIJobs-SOVEREIGN-Work-Orders-1.2.0-native-TEST-evidence-f860b81e1fb7.zip"
REFERENCE_SHA = "10092110c35307f3bc29b1a71befb420dce5c94df788e53dbbe7e25b45c28810"
WHEEL = "42e11f9d8785177619185d01a7aae1ece285920780accd10e08af76060533e39"
FRESH = "AGIJobs-SOVEREIGN-Work-Orders-1.2.0-native-TEST-evidence-8f20f3622f90.zip"
TRANSFER_PARTS = 12

def check(test, detail):
    if not test:
        raise ValueError(detail)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()

def dump(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()

def now():
    return datetime.now(timezone.utc).isoformat()

class CheckedRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = super().redirect_request(req, fp, code, msg, headers, newurl)
        check(target is not None and urlsplit(newurl).scheme == "https", "HTTPS transport required")
        if urlsplit(req.full_url).netloc != urlsplit(newurl).netloc:
            target.remove_header("Authorization")
        return target

def download(url, cap, authenticated=False):
    headers = {"User-Agent":"SovereignJobsNativeEvidence", "Accept":"application/vnd.github+json"}
    if authenticated:
        check(url.startswith("https://api.github.com/repos/" + REPO + "/actions/"), "Untrusted API")
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
        headers["X-GitHub-Api-Version"] = "2022-11-28"
    with build_opener(CheckedRedirect()).open(Request(url, headers=headers), timeout=75) as stream:
        data = stream.read(cap + 1)
    check(len(data) <= cap, "Unexpected resource size")
    return data

def prepare(base):
    check(not base.exists(), "Select a fresh campaign workspace")
    base.mkdir(mode=0o700)
    (base / "started").write_text(now())
    products, installed = base / "work-orders", base / "jobs"
    products.mkdir(); installed.mkdir()
    api = f"https://api.github.com/repos/{REPO}/actions/artifacts/{ARTIFACT}"
    meta = json.loads(download(api, 65536, True))
    check(meta["id"] == ARTIFACT and meta["digest"] == "sha256:" + ARTIFACT_SHA and
          meta["name"] == "sovereign-integration-work-orders-1.2.0" and
          meta["workflow_run"]["id"] == PRODUCER_RUN and meta["workflow_run"]["head_sha"] == SOURCE and
          meta["workflow_run"]["repository_id"] == 1031364470 and meta["size_in_bytes"] == 98188,
          "Production package evidence differs")
    original = download(api + "/zip", 98188, True)
    check(sha(original) == ARTIFACT_SHA and len(original) == 98188, "Unexpected hosted original")
    with zipfile.ZipFile(io.BytesIO(original)) as z:
        for name in (PACKAGE, "receipt.json", "source.json"):
            (products / name).write_bytes(z.read(name))
    package = (products / PACKAGE).read_bytes()
    check(len(package) == 119074 and sha(package) == PRODUCT, "Unexpected Work Orders 1.2.0")
    receipt = json.loads((products / "receipt.json").read_bytes())
    source = json.loads((products / "source.json").read_bytes())
    with zipfile.ZipFile(io.BytesIO(package)) as z:
        checked = json.loads(z.read("SOURCE.json"))
        matches = {k:v for k,v in receipt.items() if k not in ("archive_bytes","archive_sha256")}
        check(checked == matches and checked["version"] == "1.2.0" and checked["authority"] == "none" and
              receipt["archive_sha256"] == PRODUCT and receipt["archive_bytes"] == len(package) and
              checked["source"] == SOURCE == source["sourceCommit"] and checked["tree"] == TREE == source["sourceTree"] and
              checked["manifest_sha256"] == MANIFEST == source["manifestSha256"] and source["gitAndIndexVerified"] is True,
              "Source, manifest or product receipt mismatch")
        for info in z.infolist():
            member = PurePosixPath(info.filename)
            check(not member.is_absolute() and member.parts and ".." not in member.parts and
                  not stat.S_ISLNK(info.external_attr >> 16), "Unexpected archive path")
        z.extractall(installed)
    previous = download(f"https://raw.githubusercontent.com/{REPO}/{REFERENCE_COMMIT}/{REFERENCE_PATH}", 8052500)
    check(len(previous) == 8052500 and sha(previous) == REFERENCE_SHA, "Invalid original verifier package")
    with zipfile.ZipFile(io.BytesIO(previous)) as z:
        verifier = z.read("verify_public.py")
        prior = json.loads(z.read("provenance.json"))
        check((sha(verifier)+"  verify_public.py").encode() in z.read("SHA256SUMS").splitlines(),
              "Original public verifier digest mismatch")
    (base / "verifier.py").write_bytes(verifier)
    (base / "prior.json").write_bytes(dump(prior))

def public_paths():
    paths={"README.md","verify_public.py","provenance.json","verified-outcomes.json",
           "work-orders/receipt.json","work-orders/source.json","work-orders/"+PACKAGE,
           "flywheel/certified/replay-report.json","flywheel/certified/history/genesis.json",
           "flywheel/orders/sponsor-2.json","flywheel/orders/sponsor-3.json",
           "manager/replay-report.json","manager/orders/work-order.json"}
    paths.update(f"flywheel/certified/history/seals/{n:08}.json" for n in range(1,23))
    for name,height in (("legacy",5),("bound",5),("cancellation",2)):
        paths.update("manager/"+name+"/"+p for p in ("history/genesis.json","job.json","references.json","proof.json"))
        paths.update(f"manager/{name}/history/seals/{n:08}.json" for n in range(1,height+1))
    return paths

def scan_public(value):
    if isinstance(value, list):
        for item in value:
            scan_public(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            normalized = "".join(c.lower() for c in key if c.isalnum())
            check(normalized not in {"privatekey","secretkey","mnemonic","seedphrase","privatekeys","secretkeys",
                                     "mnemonicphrase","signingseed","seedbytes"}, "Private field in public receipt")
            scan_public(item)

def packaged_wallet(base):
    wallet = Path(os.environ["RUNNER_TEMP"])/"cryptogenesis_omega-0.1.0-py3-none-any.whl"
    check(sha(wallet.read_bytes()) == WHEEL, "Wallet is not the released RC.12 artifact")
    installed = Path(sysconfig.get_path("purelib"))
    with zipfile.ZipFile(wallet) as z:
        members = [i for i in z.infolist() if not i.is_dir() and
                   i.filename.startswith(("cryptogenesis/","qualification/","sovereign_compute/"))]
        check(len(members) == 709, "Wallet member set changed")
        for member in members:
            check((installed/member.filename).read_bytes() == z.read(member), "Installed wallet program differs")
    return len(members)

def finalize(base, workspace):
    out = base / "public"
    check(out.is_dir() and not out.is_symlink(), "Expected fresh public observations")
    shallow = json.loads((base/"prior.json").read_bytes())
    fields = ("pins","git_trees","producer_tools","rc12","wheel_compute_extra","scope")
    proof = {k:shallow[k] for k in fields}
    for key, source in proof["pins"].items():
        checkout = workspace/key
        git = ["git","-c","safe.directory="+str(checkout),"-C",str(checkout),"rev-parse"]
        check(subprocess.check_output([*git,"HEAD"],text=True).strip() == source and
              subprocess.check_output([*git,"HEAD^{tree}"],text=True).strip() == proof["git_trees"][key], "Application source/tree changed")
    ethers = json.loads((workspace/"fleet/fleet/node_modules/ethers/package.json").read_bytes())["version"]
    lock_hash = sha((workspace/"fleet/fleet/package-lock.json").read_bytes())
    check(ethers == "6.17.0" and lock_hash == shallow["fleet_lock_sha256"], "Unexpected Fleet dependency")
    proof.update({"subject":SOURCE,"jobs_sha256":PRODUCT,"jobs_compiler_sha256":sha((base/"jobs/integrations/alpha-agent/sovereign-work-order.mjs").read_bytes()),
                  "rc12_wheel_sha256":WHEEL,"verified_wheel_members":packaged_wallet(base),"python":subprocess.check_output([sys.executable,"--version"],text=True).strip(),
                  "node":subprocess.check_output(["node","--version"],text=True).strip(),"ethers_version":ethers,"fleet_lock_sha256":lock_hash,
                  "start":(base/"started").read_text(),"finish":now(),"source_tree":TREE,"source_manifest_sha256":MANIFEST,
                  "source_archive_artifact":ARTIFACT,"source_archive_artifact_sha256":ARTIFACT_SHA,"independent_public_verifier_sha256":sha((base/"verifier.py").read_bytes()),
                  "observer_sha256":os.environ["OBSERVER_SHA256"],"qualification_workflow_head":os.environ["GITHUB_SHA"],
                  "qualification_run":int(os.environ["GITHUB_RUN_ID"]),"qualification_attempt":int(os.environ["GITHUB_RUN_ATTEMPT"])})
    shutil.copytree(base/"work-orders",out/"work-orders")
    shutil.copyfile(base/"verifier.py",out/"verify_public.py")
    (out/"provenance.json").write_bytes(dump(proof))
    manager = workspace/"manager/scripts/integrations/sovereign_work.py"
    subprocess.run([sys.executable,"-B",str(out/"verify_public.py"),str(out),"--manager",str(manager),
                    "--output",str(out/"verified-outcomes.json")],check=True)
    results = json.loads((out/"verified-outcomes.json").read_bytes())
    check(results["subject"] == SOURCE and results["jobs_zip_sha256"] == PRODUCT and
          results["total_certificates"] == 34 and results["independent_test_histories"] == 4, "Incorrect native result")
    (out/"README.md").write_text(
        "# SOVEREIGN native Work Orders evidence\n\n"
        f"Jobs source {SOURCE} produced the installed Work Orders 1.2.0 ZIP with SHA-256 {PRODUCT}. "
        "This separate run commissioned, licensed and settled native jobs on four fresh, locally administered RC.12 TEST histories. "
        "The public outcome report records the origin job and both successor purchases, the two ordinary settlements and the refund. "
        "The test showed no advantage over direct normalization. All compensation and receipts concern valueless TEST units.\n\n"
        "Use sha256sum --check SHA256SUMS in the unpacked directory. With the released RC.12 Python wallet and Wasmtime 51.0.0, "
        "run python -B verify_public.py . to reconstruct the verified outcomes. Add --manager /absolute/path/to/AGIJobManager/scripts/integrations/sovereign_work.py "
        "to independently reproduce the refund proof with the recorded Manager source. Source, tree, wheel and receiver digests are in provenance.json.\n")
    allowed = public_paths()
    listed = list(out.rglob("*"))
    check(all(not p.is_symlink() and (p.is_dir() or p.is_file()) for p in listed), "Irregular public entry")
    paths = {p.relative_to(out).as_posix() for p in listed if p.is_file()}
    check(paths == allowed and len(paths) == 59, "Unexpected output set for native evidence")
    members = {}
    for name in sorted(allowed):
        data = (out/name).read_bytes()
        if name.endswith(".json"): scan_public(json.loads(data))
        check(b"-----BEGIN PRIVATE KEY-----" not in data and b"-----BEGIN OPENSSH PRIVATE KEY-----" not in data,
              "Unexpected private key in public evidence")
        members[name] = data
    members["SHA256SUMS"] = "".join(sha(raw)+"  "+name+"\n" for name,raw in members.items()).encode()
    archive = base / FRESH
    with zipfile.ZipFile(archive,"w") as z:
        for name, data in sorted(members.items()):
            entry=zipfile.ZipInfo(name,(1980,1,1,0,0,0)); entry.create_system=3
            entry.external_attr=0o100644 << 16; entry.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(entry,data)
    with tempfile.TemporaryDirectory(prefix="clean-public-native-") as fresh:
        clean = Path(fresh)
        with zipfile.ZipFile(archive) as z:
            check(z.testzip() is None and set(z.namelist()) == set(members), "Invalid portable archive")
            for name,data in members.items():
                check(z.read(name) == data, "Archive member differs")
            z.extractall(clean)
        reread = base/"independent-readback.json"
        subprocess.run([sys.executable,"-B",str(clean/"verify_public.py"),str(clean),"--manager",str(manager),"--output",str(reread)],check=True)
        check(reread.read_bytes() == members["verified-outcomes.json"], "Fresh public archive replay differs")
    raw = archive.read_bytes()
    summary={"source":SOURCE,"productSha256":PRODUCT,"publicManifestSha256":sha(members["SHA256SUMS"]),
             "outcomesSha256":sha(members["verified-outcomes.json"]),"flywheelReceiptSha256":sha(members["flywheel/certified/replay-report.json"]),
             "managerReceiptSha256":sha(members["manager/replay-report.json"]),"archiveSha256":sha(raw),"archiveGitBlob":canonical_blob(raw),
             "archiveBytes":len(raw),"fileCount":len(members),"certificates":34,"histories":4}
    (base/"receipt.json").write_bytes(dump(summary))
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:
        f.write("archive_sha256="+summary["archiveSha256"]+"\n")
    print(dump(summary).decode())

def transfer(folder, part, digest):
    info=json.loads((folder/"receipt.json").read_bytes())
    raw=(folder/FRESH).read_bytes()
    check(info["source"] == SOURCE and info["productSha256"] == PRODUCT and
          info["archiveSha256"] == digest == sha(raw) and info["archiveGitBlob"] == canonical_blob(raw) and
          len(raw) == info["archiveBytes"] and info["fileCount"] == 60 and info["certificates"] == 34,
          "Received native evidence differs")
    check(0 <= part < TRANSFER_PARTS and len(raw) < 9*1024*1024, "Unexpected native public transfer")
    # A multiple of three allows independently collecting contiguous base64 sections.
    width = ((len(raw) + TRANSFER_PARTS*3 - 1) // (TRANSFER_PARTS*3)) * 3
    lo,hi=part*width,min((part+1)*width,len(raw))
    check(lo < hi, "Empty native transfer section")
    piece = raw[lo:hi]
    print(f"SOVEREIGN-NATIVE-SECTION-V1 {part} {lo} {hi} {sha(piece)} {digest} {canonical_blob(raw)}")
    encoded=base64.b64encode(piece).decode("ascii")
    for i in range(0,len(encoded),4096):
        print(f"SOVEREIGN-NATIVE-DATA-V1 {part} {i//4096} {encoded[i:i+4096]}")
    print(f"SOVEREIGN-NATIVE-TRANSFER-END-V1 {part} {len(piece)} {sha(piece)}")

if __name__ == "__main__":
    os.umask(0o077)
    op = sys.argv[1]
    try:
        if op == "prepare":
            prepare(Path(sys.argv[2]))
        elif op == "finalize":
            finalize(Path(sys.argv[2]),Path(sys.argv[3]))
        elif op == "transfer":
            transfer(Path(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
        else:
            raise ValueError("Unknown native evidence operation")
    except Exception as error:
        print("Native evidence operation failed: " + type(error).__name__ +
              (": "+str(error) if type(error) is ValueError else ""),file=sys.stderr)
        sys.exit(1)
