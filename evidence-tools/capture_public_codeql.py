import base64
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import zipfile
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

REPO = "MontrealAI/AGIJobsv0"
PINS = [
    ("436d0f2406808597ef93e711681e7547bd650e10", "workorders-javascript", 47753609432, 146411867235, 16032390017, "1718c5d646e41f4bf8f58249494ab916b881435b20b4caef2fb5b01062d88dc3", 140410, "success"),
    ("436d0f2406808597ef93e711681e7547bd650e10", "workorders-python", 47753609432, 146411866890, 16031462905, "e839d392843e322b30c262f5335fe500f9cbb0f5da1601636ef8af38947fb6da", 113480, "success"),
    ("436d0f2406808597ef93e711681e7547bd650e10", "installed-python", 47753608937, 146411865369, 16031498233, "e54961802ee648f57d5f35f5c3ef74c2c781e7d88e2d5db294adb6c3cd12c7b0", 113605, "success"),
    ("f860b81e1fb74fc9f1c474edd6399190e2078e32", "workorders-python", 47754398184, 146414346299, 16032632039, "4488105ea1fb4c75fd9fa91ff531e67456dbfadafa057165b4e46f086de5df66", 112168, "success"),
    ("f860b81e1fb74fc9f1c474edd6399190e2078e32", "workorders-javascript", 47754398184, 146414346012, 16032333362, "b3537c530bd2eaf139e9c767928a4b505a8a8a7275d9e035b8913ffefb01ef03", 139751, "success"),
    ("f860b81e1fb74fc9f1c474edd6399190e2078e32", "installed-python", 47754399711, 146414350789, 16031808776, "1d8fdbed94aaa4edfb983b657888cc2d9900bd8ade85925f2c1879dbaa3e5def", 113598, "success"),
    ("6de2271080ae79d14971fc0a23c2c3552d7b952b", "workorders-python", 47755808797, 146418774529, 16032846621, "a29d9925416481d752fa1b8fe511d631a4df3db10d5a5e7034ed63aad7a96769", 113193, "success"),
    ("6de2271080ae79d14971fc0a23c2c3552d7b952b", "workorders-javascript", 47755808797, 146418774830, 16031979345, "82858e9ef12623482aa602f60767d6a722cb7a3a23ac398e3c5bb4e33af563ac", 139743, "success"),
    ("6de2271080ae79d14971fc0a23c2c3552d7b952b", "installed-python", 47755808547, 146418773763, 16033415507, "07995f976f997aeb2a6ebdb5b31f8d16d2ef1a570887cd1af4bf0477d71c85bc", 113358, "success"),
    ("0cbcdf68a1cefc1826c271bc1e9c6b1f50f1b2e2", "workorders-javascript", 47757946607, 146425491719, 16032934954, "8d7d738b952a5c9121a8af7082f1e24eaac2e2c1c736b1bc72500d6696a5f76d", 140401, "success"),
    ("0cbcdf68a1cefc1826c271bc1e9c6b1f50f1b2e2", "workorders-python", 47757946607, 146425491356, 16032649349, "f2f6f9a0eb00e673195911634206c401d0e7e6917005f8afda1d8787d22c453b", 111892, "success"),
    ("0cbcdf68a1cefc1826c271bc1e9c6b1f50f1b2e2", "installed-python", 47757946900, 146425492272, 16033256956, "da9439e5ca392d8b240927a8f5716cd74d9efbb7ddbbd178627c9750ff196394", 112029, "success"),
]

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def dump(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = super().redirect_request(req, fp, code, msg, headers, newurl)
        require(target is not None and urlsplit(newurl).scheme == "https", "Expected HTTPS")
        if urlsplit(newurl).netloc != urlsplit(req.full_url).netloc:
            target.remove_header("Authorization")
        return target

http = build_opener(SafeRedirect())
api = "https://api.github.com/repos/" + REPO

def fetch(relative, cap):
    req = Request(api + relative, headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "SovereignJobsEvidenceReadback"})
    with http.open(req, timeout=60) as response:
        data = response.read(cap + 1)
    require(len(data) <= cap, "Response exceeds published size")
    return data

def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args])

def inspect(source, route, run, data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        require(len(z.infolist()) <= 12 and sum(i.file_size for i in z.infolist()) <= 32 * 1024 * 1024, "Oversized scan")
        require(all(not n.startswith("/") and ".." not in n.split("/") and n.endswith((".json", ".sarif")) for n in z.namelist()), "Original archive member is not a scan record")
        require(z.testzip() is None, "Invalid archive member")
        def one(suffix):
            matches = [name for name in z.namelist() if name.endswith(suffix)]
            require(len(matches) == 1, "Ambiguous or missing member " + suffix)
            return z.read(matches[0])
        installed = route == "installed-python"
        before = one("source-scope-before.json" if installed else "scope-before.json")
        after = one("source-scope-after.json" if installed else "scope-after.json")
        require(before == after, "Source changed during scan")
        scope = json.loads(before)
        extraction = json.loads(one("source-extraction.json" if installed else "extraction.json"))
        require(scope["source"] == source == extraction["source"] and int(scope["run"]) == run, "Wrong source or event")
        tree = git("rev-parse", source+"^{tree}").decode().strip()
        require(tree == scope["tree"] == extraction["tree"], "Wrong tree")
        if installed:
            proof = scope["edition"]["sourceProof"]
            require(proof["sourceCommit"] == source and proof["sourceTree"] == tree and proof["gitAndIndexVerified"] is True, "Missing tracked source evidence")
            required = set(scope["requiredExtractedFiles"])
            require(set(scope["requiredSentinelFiles"]) <= required, "Incomplete source")
        else:
            required = set(scope["files"])
            require(set(scope["required"]) <= required, "Incomplete source")
            for path, digest in scope["files"].items():
                require(sha(git("show", source+":"+path)) == digest, "Wrong Git bytes " + path)
        sarif = one(".sarif")
        require(sha(sarif) == extraction["sarifSha256"], "Wrong raw SARIF")
        records = json.loads(sarif)["runs"]
        require(len(records) == 1, "Unexpected SARIF record count")
        record = records[0]
        tool = record["tool"]
        require(tool["driver"]["name"] == "CodeQL", "Wrong SARIF driver")
        rules = {x["id"] for c in [tool["driver"], *tool.get("extensions", [])] for x in c.get("rules", [])}
        require(rules and rules == set(extraction["ruleIds"]), "Mismatched rule inventory")
        extracted = set()
        diagnostic = ("js" if route.endswith("javascript") else "py") + "/diagnostics/successfully-extracted-files"
        disabled = False
        for call in record["invocations"]:
            require(call.get("executionSuccessful") is True, "Failed extraction")
            for notification in call.get("toolExecutionNotifications", []):
                require(notification.get("level") != "error", "SARIF invocation error")
                tag = notification.get("descriptor", {}).get("id")
                disabled |= (tag == "codeql-action/overlay-disabled")
                if tag != diagnostic:
                    continue
                for location in notification.get("locations", []):
                    member = location.get("physicalLocation", {}).get("artifactLocation", {})
                    parsed = urlsplit(member.get("uri", ""))
                    if member.get("uriBaseId") in (None, "%SRCROOT%") and not (parsed.scheme or parsed.netloc or parsed.query or parsed.fragment):
                        resolved = unquote(parsed.path)
                        if resolved and not resolved.startswith("/"):
                            extracted.add(resolved)
        require(disabled and required and required <= extracted, "Incomplete non-overlay extraction")
        require(len(record["results"]) == extraction["rawResultCount"], "Finding count differs")
        findings = []
        for res in record["results"]:
            loc = res["locations"][0]["physicalLocation"]
            findings.append({"id":res["ruleId"],"path":loc["artifactLocation"]["uri"],"line":loc.get("region",{}).get("startLine"),"message":res["message"]["text"]})
        summary = {"tree":tree,"requiredFiles":len(required),"extractedFiles":len(extracted),"ruleCount":len(rules),"sarifSha256":sha(sarif),"rawFindings":findings}
        if installed:
            summary.update({"sourceProof":proof,"historicalSource":scope["edition"]["historicalSource"]})
        return summary


def canonical_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()

def capture(row):
    source, route, run_id, job_id, artifact_id, digest, size, outcome = row
    require(outcome == "success", "Unexpected pinned job conclusion")
    require(re.fullmatch("[0-9a-f]{40}", source) and re.fullmatch("[0-9a-f]{64}", digest),
            "Invalid acquisition pin")
    meta = json.loads(fetch(f"/actions/artifacts/{artifact_id}", 65536))
    require(meta["id"] == artifact_id and meta["digest"] == "sha256:" + digest and
            meta["size_in_bytes"] == size, "Published artifact metadata differs")
    run_info = meta["workflow_run"]
    require(run_info["id"] == run_id and run_info["head_sha"] == source and
            run_info["repository_id"] == 1031364470 and run_info["head_repository_id"] == 1031364470,
            "Artifact belongs to a different repository, revision or run")
    job = json.loads(fetch(f"/actions/jobs/{job_id}", 262144))
    expected_job = {"installed-python":"Installed Python CodeQL analysis",
                    "workorders-python":"Work-order successor CodeQL (python)",
                    "workorders-javascript":"Work-order successor CodeQL (javascript)"}[route]
    require(job["id"] == job_id and job["run_id"] == run_id and job["name"] == expected_job and
            job["conclusion"] == outcome and job["status"] == "completed", "Incorrect completed job")
    required_name = (f"sovereign-integration-installed-python-codeql-v1-{source}-{run_id}-1"
                     if route == "installed-python" else
                     f"agijobs-work-order-successor-codeql-{route.split('-')[-1]}-{run_id}-1")
    require(meta["name"] == required_name, "Incorrect producer artifact")
    data = fetch(f"/actions/artifacts/{artifact_id}/zip", size)
    require(len(data) == size and sha(data) == digest, "Original public ZIP differs")
    checked = inspect(source, route, run_id, data)
    blob = canonical_blob(data)
    receipt = {"schema":"agijobsv0/evidence/public-codeql-acquisition/1","source":source,
               "route":route,"runId":run_id,"jobId":job_id,"artifactId":artifact_id,
               "artifactUrl":f"https://github.com/{REPO}/actions/runs/{run_id}/artifacts/{artifact_id}",
               "jobUrl":f"https://github.com/{REPO}/actions/runs/{run_id}/job/{job_id}",
               "originalArchiveBytes":size,"originalArchiveSha256":digest,"gitBlob":blob, **checked}
    encoded = base64.b64encode(data).decode("ascii")
    width = 4096
    chunks = [encoded[start:start+width] for start in range(0,len(encoded),width)]
    require(base64.b64decode("".join(chunks), validate=True) == data, "Transport encoding differs")
    print(f"SOVEREIGN-CODEQL-RECEIPT-V1 {artifact_id} " + base64.b64encode(dump(receipt)).decode("ascii"))
    for i, chunk in enumerate(chunks):
        print(f"SOVEREIGN-CODEQL-BLOB-V1 {artifact_id} {i+1}/{len(chunks)} {chunk}")
    print(f"SOVEREIGN-CODEQL-END-V1 {artifact_id} {blob} {digest} {size} {len(chunks)}")

if __name__ == "__main__":
    require(len(sys.argv) == 3 and sys.argv[1] in ("source", "capture"), "Expected source|capture and pinned artifact ID")
    artifact = int(sys.argv[2])
    matches = [row for row in PINS if row[4] == artifact]
    require(len(matches) == 1, "Unlisted original")
    if sys.argv[1] == "source":
        print(matches[0][0])
    else:
        try:
            capture(matches[0])
        except Exception as error:
            # Requests can be redirected to signed storage. Do not print an exception URL.
            print("Public acquisition failed: " + type(error).__name__ +
                  (": " + str(error) if type(error) is ValueError else ""), file=sys.stderr)
            sys.exit(1)
