import base64
import hashlib
import io
import json
import os
import re
import runpy
import sys
import zipfile
from pathlib import Path, PurePosixPath

PINS = [
    ("8f20f3622f909754c117db35a077d4fbe9c3efd5", "workorders-javascript", 47760320911, 146433051211, 16034392685, "8d3785d9b35ed6c22fa30949a8af05b91a0828c531b346722fd565cdb20849ad", 139747, "success"),
    ("8f20f3622f909754c117db35a077d4fbe9c3efd5", "workorders-python", 47760320911, 146433051703, 16033409723, "35b0acece6e68b3d8cfa73e28be72cb3170b7dbe8423bd2cfffc95cbbce734cd", 111904, "success"),
    ("8f20f3622f909754c117db35a077d4fbe9c3efd5", "installed-python", 47760320877, 146433051621, 16033789867, "23a5f80058301e2be12e02158d1da35b213ddd08ac63f594efefb67d9727e5ce", 112045, "success"),
    ("8f20f3622f909754c117db35a077d4fbe9c3efd5", "production-audit", 47760320779, 146433051099, 16034307242, "d6a9d5601ca7fba32d7b0af11b5486439f94566e128dbd201662351c68e62c7f", 34529, "success"),
    ("8f20f3622f909754c117db35a077d4fbe9c3efd5", "full-audit", 47760320779, 146433051188, 16034172259, "7346fc5bf67ce1d747f2c426186b2c60439c64797862855cf2903c23829c62c6", 12235, "success"),
    ("6de2271080ae79d14971fc0a23c2c3552d7b952b", "full-audit", 47755808851, 146418779873, 16031977879, "db51cb4c890bd2bf67b37fc0682f312632f02d94867cbaac9c1f27ddecc8d7d5", 12238, "success"),
    ("6de2271080ae79d14971fc0a23c2c3552d7b952b", "production-audit", 47755808851, 146418779568, 16031284624, "006c99b9d9e335c74c5183c763d62fa3f36a01f262ef79aa0274d0162a91937b", 47682, "failure"),
    ("0cbcdf68a1cefc1826c271bc1e9c6b1f50f1b2e2", "full-audit", 47757946766, 146425527697, 16034305141, "e6e80eeafea60f9c05279a4befab972bda97ba6c737b2bad5f35afe267a0c8c6", 12231, "success"),
    ("0cbcdf68a1cefc1826c271bc1e9c6b1f50f1b2e2", "production-audit", 47757946766, 146425527555, 16032888302, "1e1a40d59587bdc22e4ce53e8c99dbb8e2b433dc00502179fd9962af74ec0d50", 39907, "failure"),
]
original = Path(__file__).with_name("capture_public_codeql.py")
if hashlib.sha256(original.read_bytes()).hexdigest() != "acc7fd97779f9fe57f25fabf2ef51eef2e13a3b5f24a16acb36f7ac916a9a245":
    raise ValueError("Original acquisition program differs")
scan = runpy.run_path(str(original))
require, fetch, sha, git = (scan[k] for k in ("require", "fetch", "sha", "git"))
REPO = "MontrealAI/AGIJobsv0"

def audit(row):
    source,route,run,job,ident,digest,size,outcome = row
    meta=json.loads(fetch(f"/actions/artifacts/{ident}",65536))
    observed=json.loads(fetch(f"/actions/jobs/{job}",262144))
    require(meta["id"] == ident and meta["digest"] == "sha256:" + digest and meta["size_in_bytes"] == size and
            meta["workflow_run"]["id"] == run and meta["workflow_run"]["head_sha"] == source and
            meta["workflow_run"]["repository_id"] == 1031364470 and meta["workflow_run"]["head_repository_id"] == 1031364470 and
            meta["name"] == f"dependency-{route}-{source}", "Incorrect published original")
    require(observed["id"] == job and observed["run_id"] == run and observed["status"] == "completed" and
            observed["name"] == f"compatibility ({route})" and observed["conclusion"] == outcome, "Incorrect audit job")
    data=fetch(f"/actions/artifacts/{ident}/zip",size)
    require(len(data)==size and sha(data)==digest,"Audit bytes differ")
    tree=git("rev-parse",source+"^{tree}").decode().strip()
    prefix=f"reports/dependency-repair-{route}/"
    fields={"source-preservation.log","braces-provenance.log","exits.txt","candidate.txt","node-version.txt","npm-version.txt"}
    production=route=="production-audit"
    fields.update(("all-locks.log","audit-production.json") if production else ("audit-full.json",))
    allowed={prefix+f for f in fields}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and len(names)<=100 and sum(i.file_size for i in z.infolist()) <= 32*1024*1024 and z.testzip() is None,"Invalid original audit record set")
        require(z.read(prefix+"candidate.txt").decode().strip()==source,"Wrong original audit target")
        exits={}
        for word in z.read(prefix+"exits.txt").decode().splitlines():
            name, code=word.split()
            require(name not in exits and code.isdecimal(),"Invalid audit exit statuses")
            exits[name]=int(code)
        require((outcome=="success")==all(code==0 for code in exits.values()),"Hosted conclusion differs from recorded checks")
        require(set(exits)==({"source-preservation","braces-provenance","all-locks","production-audit"} if production else
                            {"source-preservation","braces-provenance","full-audit"}), "Incomplete or substituted audit controls")
        root_report=json.loads(z.read(prefix+("audit-production.json" if production else "audit-full.json")))
        require(root_report["auditReportVersion"]==2 and not root_report.get("error"),"Incomplete root npm audit")
        vulns=root_report["metadata"]["vulnerabilities"]
        require(all(isinstance(vulns.get(k),int) and vulns[k]>=0 for k in ("low","moderate","high","critical","total")),"Invalid aggregate audit counts")
        graph=[]
        if production:
            rawdir="reports/release/dependency-audit/"
            summary=json.loads(z.read(rawdir+"summary.json"))
            allowed.add(rawdir+"summary.json")
            require(summary["source"]["commit"]==source and summary["source"]["tree"]==tree and
                    summary["status"]==("passed" if exits["all-locks"]==0 else "failed"),"Incorrect all-lock audit source or result")
            tracked=set(git("ls-tree","-r","--name-only","-z",source).decode().split("\0"))
            locks={x for x in tracked if PurePosixPath(x).name in {"package-lock.json","pnpm-lock.yaml"}}
            require(len(locks)==len(summary["audits"]) and locks=={a["lockfile"] for a in summary["audits"]},"Incomplete tracked lockfile inventory")
            for i,a in enumerate(summary["audits"],1):
                lock=a["lockfile"]
                manifest=(PurePosixPath(lock).parent/"package.json").as_posix()
                require(a["lockfileSha256"]==sha(git("show",source+":"+lock)) and
                        a["manifestSha256"]==sha(git("show",source+":"+manifest)), "Audited graph differs from immutable Git bytes")
                require(a["stdout"]==f"{i:02d}.json" and a["stderr"]==f"{i:02d}.stderr.txt","Changed nested report path")
                allowed.update((rawdir+a["stdout"],rawdir+a["stderr"]))
                graph.append({k:a[k] for k in ("lockfile","lockfileSha256","manifestSha256","status","exitCode","error","vulnerabilities") if k in a})
            require((summary["status"]=="passed")==all(a["status"]=="passed" for a in graph),"Incomplete graph exit evidence")
        require(set(names)==allowed,"Unexpected content in original audit ZIP")
        for name in names:
            text=z.read(name).decode("utf-8")
            require(re.search(r"-----BEGIN [^\n]*PRIVATE KEY-----|\b(?:github_pat_|gh[pousr]_)[A-Za-z0-9_]{24,}|\bBearer\s+[A-Za-z0-9._-]{20,}",text) is None,
                    "Unexpected credential-shaped bytes in public audit")
        members={name:sha(z.read(name)) for name in sorted(names)}
    blob=scan["canonical_blob"](data)
    receipt={"schema":"agijobsv0/evidence/public-dependency-audit-acquisition/1","source":source,"tree":tree,
             "route":route,"runId":run,"jobId":job,"artifactId":ident,"jobConclusion":outcome,
             "artifactUrl":f"https://github.com/{REPO}/actions/runs/{run}/artifacts/{ident}",
             "jobUrl":f"https://github.com/{REPO}/actions/runs/{run}/job/{job}",
             "originalArchiveBytes":size,"originalArchiveSha256":digest,"gitBlob":blob,"exits":exits,
             "rootVulnerabilities":vulns,"lockfileAudits":graph,"memberSha256":members}
    encoded=base64.b64encode(data).decode("ascii")
    blocks=[encoded[i:i+4096] for i in range(0,len(encoded),4096)]
    require(base64.b64decode("".join(blocks),validate=True)==data,"Transport mismatch")
    # Fragment the receipt as well, since an all-locks summary can exceed one log line.
    content=base64.b64encode(scan["dump"](receipt)).decode("ascii")
    pieces=[content[i:i+4096] for i in range(0,len(content),4096)]
    for i,piece in enumerate(pieces):
        print(f"SOVEREIGN-AUDIT-RECEIPT-V1 {ident} {i+1}/{len(pieces)} {piece}")
    for i,part in enumerate(blocks):
        print(f"SOVEREIGN-AUDIT-BLOB-V1 {ident} {i+1}/{len(blocks)} {part}")
    print(f"SOVEREIGN-AUDIT-END-V1 {ident} {blob} {digest} {size} {len(blocks)}")

if __name__ == "__main__":
    if len(sys.argv)!=3 or sys.argv[1] not in ("source","capture"):
        raise ValueError("Expected source|capture and pinned artifact ID")
    candidates=[row for row in PINS if row[4]==int(sys.argv[2])]
    require(len(candidates)==1,"Unlisted original")
    row=candidates[0]
    if sys.argv[1]=="source":
        print(row[0])
    else:
        try:
            if row[1] in ("production-audit","full-audit"):
                audit(row)
            else:
                scan["capture"](row)
        except Exception as error:
            print("Pinned evidence readback failed: "+type(error).__name__+
                  (": "+str(error) if type(error) is ValueError else ""),file=sys.stderr)
            sys.exit(1)
