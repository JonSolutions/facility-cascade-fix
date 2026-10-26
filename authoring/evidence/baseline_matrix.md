# Ablation / baseline matrix

This task ships a single planted defect in the starter engine (batched
round-based eviction/placement instead of the specified strict
one-client-at-a-time cascade), so the ablation table is simpler than a
multi-defect repair task's: buggy-broadly-fails vs. reference-passes-
everything, rather than per-defect isolation.

## Revision note

An earlier draft of the hand-crafted cases (`h3_two_source_collision`,
`h4_exhausted_preferences`, `h5_weighted_capacity`) had a real construction
bug: they started with a facility already over its stated capacity before
any client had moved (e.g. two clients both homed at a capacity-1 facility
at baseline). SPEC.md's rule only ever resolves an overload that a specific
placement just caused -- it has no defined behavior for a facility that
starts over capacity -- so those three cases were degenerate: nothing ever
became unassigned, nothing ever moved, and all three were byte-identical to
the trivial "copy `home_facility` unless interdicted, else null" non-answer.
The random generator (`gen_cases.gen_random_scenario`) also had a related
gap: `interdict_frac=0.0` was a legal choice, so roughly a third of the
seeded random suite had no interdiction at all and was equally solvable by
that same trivial non-answer. All three hand-crafted cases were rebuilt
from scratch to force genuine eviction while keeping the baseline feasible,
and the generator now always interdicts at least one facility. See
`tests/gen_cases.py` for the corrected versions.

## Measured, via `tests/gen_cases.py` + `tests/ground_truth.py` run directly
## (not through the sealed test.sh harness -- see validation_status.md for
## that separate run)

| Implementation | Random suite (300 seeded trials, n in [2,50], m in [2,~25], interdiction always >=1 facility) | Hand-crafted (5 scenarios, all baseline-feasible) |
|---|---|---|
| Buggy starter (`environment/app/reassign/engine.py`) | mismatches vs. ground truth on a large fraction of trials (see `validate.py` output in session history) | fails `h3_two_source_collision` (1/5); passes the other 4 |
| Reference fix (`solution/engine_fixed.py`) | 0/300 mismatch | 0/5 mismatch |
| Trivial "copy home_facility unless interdicted" non-answer | matches ground truth on 0/60 of the shipped hidden random suite (after the interdict_frac>=1 fix) | matches ground truth on 0/5 (after the rebuild) |

Performance (reference fix only, single run): n=20,000 clients, m=2,000
facilities, pref_len_max=20, interdict_frac=0.2 -> 0.17s wall clock,
37,242 total eviction events.

## Why the hand-crafted cases are kept despite the random suite already discriminating well

`h1`-`h5` are kept for the same reason as before this revision: each is a
small, 100%-deterministic, hand-traceable witness that fails on every
single run rather than probabilistically, useful for a reviewer or a
future author debugging this bundle. The revision above doesn't change
that rationale, only fixes the actual scenarios so they're genuine
witnesses instead of accidentally-inert ones.

## Real, harness-level ablation (nop vs. oracle) is in `validation_status.md`

This file only records the direct-Python cross-check used while designing
and repairing the mechanic and its hidden cases. The actual nop/oracle/
cheat numbers through the sealed unprivileged-subprocess `test.sh`
entrypoint are in `validation_status.md`.
