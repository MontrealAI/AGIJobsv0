#!/usr/bin/env python3
"""Run the two published RC.12 TEST programs and retain only their public evidence."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory

MANAGER = "bd57283213a352bcdd0108356afbb3752d2e78a5"
FLYWHEEL = "48fe892346f933b6c86695ac05f2d694c92fa09d"
ALPHA = "1e1119a5d5ebfe31dda76c70d5d3310e8d6800dc"
FLEET = "ba4a94d40caa2fc0b498097fe7f0fe5ffbeb674b"
MANAGER_PROGRAM = "46f2e43fe6ef6dc92e50c85a4e7f761992cb17f1a72b4916a1477529dadacb10"
FLYWHEEL_PROGRAM = "e92b5d487a2b9a90cabb7db85adddc2e4b3acff9ffcf18a4cafeeedf79c50c4a"
ROUTES = {"legacy": ("native-jobs-v1", "settled", 5),
          "bound": ("native-jobs-sponsor-bound-v1", "settled", 5),
          "cancellation": ("native-jobs-sponsor-bound-v1", "refunded", 2)}
BUYERS = {"sponsor-2", "sponsor-3"}


def require(test, message):
    if not test:
        raise ValueError(message)


def ordinary_json(path):
    require(path.resolve(strict=True) == path and stat.S_ISREG(path.lstat().st_mode)
            and path.stat().st_size <= 16_000_000, "Unexpected public JSON source: " + str(path))
    data = path.read_bytes()
    require(isinstance(json.loads(data), dict), "Expected a public JSON object")
    return data


def store(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as out:
        out.write(data)


def authenticate(root, expected):
    observed = subprocess.check_output(["git", "-c", "safe.directory=" + str(root), "-C", str(root),
                                        "rev-parse", "HEAD"], text=True).strip()
    require(observed == expected, "Application commit differs: " + str(root))


def execute(script, digest, cwd, argv, target, observer):
    require(script.resolve(strict=True) == script and sha256(script.read_bytes()).hexdigest() == digest,
            "Unexpected qualification program")
    previous_dir, previous_argv, previous_path = Path.cwd(), sys.argv, list(sys.path)
    require(sys.getprofile() is None and sys.flags.optimize == 0, "Expected unoptimized, unprofiled Python")
    program = str(script)
    stdout = StringIO()

    def observe(frame, event, result):
        # Read only these two named public-boundary returns from the exact selected source file.
        if (event == "return" and frame.f_code.co_name == target and frame.f_code.co_filename == program
                and isinstance(result, dict)):
            observer(frame.f_locals, result)

    try:
        os.chdir(cwd)
        sys.argv = [program, *map(str, argv)]
        sys.path.insert(0, str(script.parent))
        with redirect_stdout(stdout):
            sys.setprofile(observe)
            runpy.run_path(program, run_name="__main__")
    finally:
        sys.setprofile(None)
        os.chdir(previous_dir)
        sys.argv, sys.path[:] = previous_argv, previous_path
    raw = stdout.getvalue().encode("utf-8")
    return raw, json.loads(raw)


def capture(public, paths):
    for key, expected in (("alpha", ALPHA), ("fleet", FLEET), ("manager", MANAGER), ("flywheel", FLYWHEEL)):
        authenticate(paths[key], expected)
    common = ["--alpha", paths["alpha"], "--jobs", paths["jobs"], "--fleet", paths["fleet"]]
    manager = public / "manager"
    manager_results = {}

    def collect_manager(locals_, result):
        folder = locals_["folder"]
        route = folder.name
        require(route in ROUTES and route not in manager_results, "Unexpected or repeated Manager scenario")
        require((result["route"], result["result"], result["blocks"]) == ROUTES[route],
                "Manager scenario disagrees with its certified public result")
        work_order = ordinary_json(locals_["work_order"])
        selected = manager / "orders/work-order.json"
        if selected.exists():
            require(selected.read_bytes() == work_order, "Manager scenarios consumed different work orders")
        else:
            store(selected, work_order)
        at = manager / route
        for name in ("job.json", "references.json", "proof.json", "history/genesis.json"):
            store(at / name, ordinary_json(folder / name))
        seals = {f"{i:08d}.json" for i in range(1, result["blocks"] + 1)}
        require({p.name for p in (folder / "history/seals").iterdir()} == seals, "Unexpected Manager seal set")
        for name in sorted(seals):
            store(at / "history/seals" / name, ordinary_json(folder / "history/seals" / name))
        manager_results[route] = result

    script = paths["manager"] / "scripts/integrations/qualify_sovereign_work.py"
    raw, record = execute(script, MANAGER_PROGRAM, paths["manager"], common, "scenario", collect_manager)
    require(set(manager_results) == set(ROUTES) and record["results"] == [manager_results[k] for k in ROUTES],
            "The Manager report differs from the three observed returns")
    store(manager / "replay-report.json", raw)

    flywheel = public / "flywheel"
    used_orders = {}

    def collect_order(locals_, result):
        who = locals_["buyer"]
        folder = locals_["folder"]
        require(who in BUYERS and who not in used_orders and result["buyer"] == who and folder.name == who,
                "Unexpected or repeated Flywheel successor")
        raw_order = ordinary_json(folder / "order.json")
        observed = sha256(raw_order).hexdigest()
        require(observed == result["order_sha256"], "Observed order differs from the consumed Flywheel order")
        store(flywheel / "orders" / (who + ".json"), raw_order)
        used_orders[who] = observed

    harness = paths["flywheel"] / "products/alpha-genesis-harness"
    certified = flywheel / "certified"
    _, record = execute(harness / "scripts/qualify_sovereign_ecosystem.py", FLYWHEEL_PROGRAM, harness,
                        [*common, "--manager", paths["manager"], "--output", certified], "successor", collect_order)
    require(record == json.loads(ordinary_json(certified / "replay-report.json")) and record["head"]["height"] == 22,
            "Flywheel report and certified history disagree")
    require(set(used_orders) == BUYERS and {x["buyer"]: x["order_sha256"] for x in record["successors"]} == used_orders,
            "Flywheel reports different public orders")
    allowed = {"replay-report.json", "history/genesis.json", *(f"history/seals/{i:08d}.json" for i in range(1, 23))}
    entries = list(certified.rglob("*"))
    require(all(not p.is_symlink() and (p.is_dir() or p.is_file()) for p in entries)
            and {p.relative_to(certified).as_posix() for p in entries if p.is_file()} == allowed,
            "Unexpected files in Flywheel public output")
    for name in allowed:
        ordinary_json(certified / name)
    require(len([p for p in public.rglob("*") if p.is_file()]) == 52,
            "Expected exactly the 52 product-generated public files")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    names = ("alpha", "fleet", "flywheel", "jobs", "manager")
    for name in names:
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--output", type=Path, required=True, help="new directory for the public manager/ and flywheel/ trees")
    args = p.parse_args()
    paths = {k: getattr(args, k).resolve(strict=True) for k in names}
    dest = args.output.absolute()
    require(dest.parent.resolve(strict=True) == dest.parent and not dest.exists() and not dest.is_symlink(),
            "Select a fresh public output directory")
    old = os.umask(0o077)
    try:
        with TemporaryDirectory(prefix="public-native-capture-", dir=dest.parent) as temp:
            stage = Path(temp) / "public"
            stage.mkdir()
            capture(stage, paths)
            stage.rename(dest)
    finally:
        os.umask(old)


if __name__ == "__main__":
    main()
