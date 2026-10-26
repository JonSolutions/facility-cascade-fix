import json
import os
import pwd
import random
import resource
import stat
import subprocess
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(__file__))
import ground_truth as GT  # noqa: E402  -- independent of the agent's code
import gen_cases as GC  # noqa: E402

APP_DIR = "/app/reassign"
RUNNER = os.path.join(os.path.dirname(__file__), "_agent_runner.py")
SOLVER_UID = pwd.getpwnam("solver").pw_uid
SOLVER_GID = pwd.getpwnam("solver").pw_gid
WORK_DIR = "/work"

# --- harden the artifact before any agent code ever runs in this container ---
def _harden_artifact():
    for root, dirs, files in os.walk(APP_DIR):
        for d in dirs:
            os.chmod(os.path.join(root, d), 0o555)
        for f in files:
            os.chmod(os.path.join(root, f), 0o444)
    os.chmod(APP_DIR, 0o555)


_harden_artifact()


def _drop_priv():
    os.setgroups([])
    os.setgid(SOLVER_GID)
    os.setuid(SOLVER_UID)
    resource.setrlimit(resource.RLIMIT_AS, (3 * 1024 ** 3, 3 * 1024 ** 3))
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    resource.setrlimit(resource.RLIMIT_NPROC, (32, 32))
    resource.setrlimit(resource.RLIMIT_FSIZE, (256 * 1024 * 1024, 256 * 1024 * 1024))


def run_batch(batch):
    """Runs a batch of {"name", "scenario"} dicts against the agent's
    (possibly repaired, possibly still-buggy) /app/reassign as the
    unprivileged solver user, in a single subprocess, and returns the
    parsed list of {"name","result","error","elapsed_sec"}."""
    in_path = os.path.join(WORK_DIR, f"in_{os.getpid()}_{random.randint(0, 10**9)}.json")
    out_path = os.path.join(WORK_DIR, f"out_{os.getpid()}_{random.randint(0, 10**9)}.json")
    with open(in_path, "w") as fh:
        json.dump(batch, fh)
    os.chmod(in_path, 0o666)

    env = {"PATH": "/usr/bin:/bin", "HOME": "/tmp", "TMPDIR": "/tmp", "LANG": "C",
           "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
    proc = subprocess.run(
        [sys.executable, RUNNER, in_path, out_path],
        cwd=WORK_DIR,
        env=env,
        preexec_fn=_drop_priv,
        timeout=200,
        capture_output=True,
        text=True,
    )
    assert os.path.exists(out_path), (
        f"agent runner produced no output; exit={proc.returncode}\n"
        f"stdout={proc.stdout[-2000:]}\nstderr={proc.stderr[-2000:]}"
    )
    with open(out_path) as fh:
        results = json.load(fh)
    return {r["name"]: r for r in results}


def norm(res):
    return (
        tuple(sorted((a["client_id"], a["facility_id"]) for a in res["assignments"])),
        tuple(sorted(res["unserved_client_ids"])),
        res["eviction_count"],
    )


def _random_correctness_cases():
    cases = []
    for t in range(60):
        n = random.Random(t).randint(2, 300)
        m = random.Random(t + 777).randint(2, max(2, n // 3))
        frac = random.Random(t + 999).choice([0.0, 0.1, 0.3, 0.5, 0.8])
        scn = GC.gen_random_scenario(t, n, m, interdict_frac=frac)
        cases.append((f"random_{t}", scn))
    # a couple of exact-match cases at meaningfully larger scale, specifically
    # so that a cheat which happens to behave correctly on small inputs (or
    # trivially, e.g. an all-null / "copy home unless interdicted" output)
    # can't hide by only being wrong once inputs get too big for the naive
    # ground-truth checker to grade exactly -- these are still well within
    # what ground_truth.py can compute directly (under 1s each).
    cases.append(("midscale_1000", GC.gen_random_scenario(70001, 1000, 80, pref_len_max=15, interdict_frac=0.3)))
    cases.append(("midscale_2000", GC.gen_random_scenario(70002, 2000, 150, pref_len_max=15, interdict_frac=0.3)))
    return cases


def _all_correctness_cases():
    cases = list(GC.handcrafted_scenarios().items())
    cases += _random_correctness_cases()
    return cases


@pytest.fixture(scope="module")
def correctness_results():
    cases = _all_correctness_cases()
    batch = [{"name": name, "scenario": scn} for name, scn in cases]
    return dict(cases), run_batch(batch)


@pytest.mark.parametrize("name,scn", _all_correctness_cases())
def test_matches_spec_exactly(name, scn, correctness_results):
    scenarios_by_name, results = correctness_results
    r = results[name]
    assert r["error"] is None, f"{name} raised: {r['error']}"
    expected = norm(GT.resolve(scn))
    got = norm(r["result"])
    assert got == expected, f"{name}: expected {expected}, got {got}"


def _perf_cases():
    return [
        ("perf_5000", GC.gen_random_scenario(90001, 5000, 400, pref_len_max=20, interdict_frac=0.2)),
        ("perf_12000", GC.gen_random_scenario(90002, 12000, 900, pref_len_max=20, interdict_frac=0.25)),
        ("perf_20000", GC.gen_random_scenario(90003, 20000, 2000, pref_len_max=20, interdict_frac=0.2)),
    ]


@pytest.fixture(scope="module")
def perf_results():
    cases = _perf_cases()
    batch = [{"name": name, "scenario": scn} for name, scn in cases]
    return dict(cases), run_batch(batch)


@pytest.mark.parametrize("name,scn", _perf_cases())
def test_performance_and_structural_validity(name, scn, perf_results):
    scenarios_by_name, results = perf_results
    r = results[name]
    assert r["error"] is None, f"{name} raised: {r['error']}"
    assert r["elapsed_sec"] < 25.0, f"{name} took {r['elapsed_sec']:.2f}s, must be under 25s"

    result = r["result"]
    facilities = {f["facility_id"]: f["capacity"] for f in scn["facilities"]}
    clients = {c["client_id"]: c for c in scn["clients"]}
    interdicted = set(scn["interdicted_facilities"])

    seen_clients = set()
    load = {f: 0 for f in facilities}
    for a in result["assignments"]:
        cid, fid = a["client_id"], a["facility_id"]
        assert cid in clients
        seen_clients.add(cid)
        if fid is not None:
            assert fid in facilities, f"{name}: unknown facility {fid}"
            assert fid not in interdicted, f"{name}: client {cid} assigned to interdicted facility {fid}"
            load[fid] += clients[cid]["weight"]
    assert seen_clients == set(clients.keys()), f"{name}: assignments must cover every client exactly once"

    for fid, cap in facilities.items():
        assert load[fid] <= cap, f"{name}: facility {fid} over capacity in final state ({load[fid]} > {cap})"

    unserved_from_assignments = {a["client_id"] for a in result["assignments"] if a["facility_id"] is None}
    assert unserved_from_assignments == set(result["unserved_client_ids"]), (
        f"{name}: unserved_client_ids must exactly match null assignments"
    )


def test_starter_artifact_permissions_survived_hardening():
    st = os.stat(APP_DIR)
    assert stat.S_IMODE(st.st_mode) == 0o555
