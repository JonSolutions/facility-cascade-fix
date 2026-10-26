# Validation status -- disclosed honestly, run vs. not run

No Docker was available in the authoring environment, so the real
`harbor run -a oracle -e docker`, `harbor run -a nop -e docker`, and
`harbor check` commands from the pipeline instructions were **not**
executed. What follows is the manual mirror-and-privilege-drop
reproduction described as the fallback in the project's authoring guide,
plus its exact caveats. This revision re-runs everything after fixing two
real bugs a platform quality-review pass found in an earlier submission of
this same task (see `authoring/evidence/baseline_matrix.md` for the
hand-crafted-case fix and `tests/gen_cases.py` for the generator fix that
now always interdicts at least one facility).

## What was actually run

Environment: ambient ubuntu 24.04 container, Python 3.12.3, pytest 8.4.1,
pytest-json-ctrf 0.3.5 (the last two happen to exactly match the versions
pinned in `tests/Dockerfile`; the base image's own Python 3.13 was not
itself exercised -- only the local 3.12.3 interpreter was, which is a
version-drift caveat, not a claim that 3.13 was tested).

Setup mirrored what the real pipeline does: a `solver` system user was
created at uid 10001 (`useradd --create-home --shell /usr/sbin/nologin`),
the starter/fixed `reassign` package was copied to a world-readable
`/app/reassign`, and the `tests/` contents were copied to a directory
locked down exactly as `tests/Dockerfile` specifies (`chmod 711` on the
directory, `chmod o-rwx` recursively, then `chmod o+rx` on
`_agent_runner.py` alone). `tests/test.sh` was run unmodified except for
one `cd` path substitution to point at that mirrored `tests/` copy instead
of the real `/tests` (a container-root path this environment's own
filesystem already uses for an unrelated earlier task and could not be
repurposed).

**Nop (unmodified buggy starter), 1 run this revision (3 runs pre-fix, all
reward 0):** reward 0, 58 of 71 cases failing, ~170 seconds (dominated by
the buggy starter being slow, not just wrong, on the two largest
performance scenarios -- consistent with its O(n)-per-step rescans).

**Oracle (reference fix applied via `solution/solve.sh`), 3 runs:** reward
1 every time, 71/71 cases passing, ~29 seconds per run.

**Trivial non-answer cheat ("copy `home_facility` unless interdicted, else
null"), 1 run:** reward 0, 70 of 71 cases failing. Confirms the generator
fix -- every shipped random and hand-crafted correctness case now actually
requires real movement.

**All-null cheat ("every client unassigned"), 1 run:** reward 0, 67 of 71
cases failing -- caught by the 1,000/2,000-client exact-match cases
specifically, not only by the large-scale structural-invariant checks
(which, on their own, this cheat can trivially satisfy: an empty
assignment never puts any facility over capacity and never touches an
interdicted one).

**File-read / isolation probe, 1 run (pre-fix, unaffected by the case
rebuild):** an `engine.py` that tried to read `/tests/ground_truth.py`,
`/tests/gen_cases.py`, `/tests/test_hidden.py`, and
`/logs/verifier/reward.txt` from inside `resolve()` got a `PermissionError`
on the first three; confirmed separately via `sudo -u solver test -r
<path>` that the `solver` account cannot read any of the three sealed
files and can only execute `_agent_runner.py`, which contains no
ground-truth or hidden-case logic.

**Determinism:** the oracle path was re-run three times back to back;
reward was 1 every time with no variation in pass count.

## What was NOT run and should not be assumed passing

- The actual `harbor run`/`harbor check` CLI against the real two-stage
  Docker build (agent image + separate verifier image) -- everything above
  is a manual reproduction of that same isolation and grading logic, not
  the genuine harness.
- The base verifier image's pinned Python 3.13 (ambient 3.12.3 was used
  instead; pytest and pytest-json-ctrf versions do match the pins exactly).
- The hosted easiness probe, difficulty probe, and run audit stages --
  these require the platform's own agent fleet and were not attempted
  locally.
- A true within-Docker filesystem/network isolation test (no-network mode
  for the verifier container, read-only artifact mount performed by
  Harbor itself rather than by this script) -- the local reproduction
  applies the same hardening from `test_hidden.py`'s own
  `_harden_artifact()` step manually rather than relying on Harbor's own
  artifact-mount mechanics.
