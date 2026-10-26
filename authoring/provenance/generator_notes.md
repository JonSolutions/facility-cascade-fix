# Data provenance

All scenario data (facilities, clients, weights, priorities, preference
lists, interdiction sets) is synthetic, produced by the seeded Python
generator in `tests/gen_cases.py` (`gen_random_scenario`). There is no real
facility-network or client dataset behind any of it. The generator seeds a
`random.Random(seed)` per scenario and builds a feasible baseline
assignment greedily before sampling weights, priorities, and preference
lists, so every generated scenario is exactly reproducible from its integer
seed.

The mechanic itself (strict single-client priority cascade with immediate
eviction resolution) was worked out and hand-verified before any test
infrastructure was written, using disposable scratch scripts (not shipped
in this bundle): a round-based prototype, a heap-based event-driven
prototype, and a deliberately naive full-rescan prototype, cross-checked
against each other over hundreds of randomized trials. That process is what
surfaced the batching-vs-strict-cascade distinction that became the
starter's planted defect -- see `authoring/evidence/baseline_matrix.md` and
`authoring/evidence/design_gate.md`. The shipped `tests/ground_truth.py` is
a cleaned-up version of the naive full-rescan prototype, independent of
`solution/engine_fixed.py`'s heap-based approach in both structure and
implementation.
