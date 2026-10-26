# Design-gate self-check (§6 originality gate)

## 1. Closest textbook/named problem families, and why the required output isn't "apply the technique"

**Gale-Shapley deferred acceptance / stable matching.** Superficially close
because clients have ranked preferences and get bumped from a match. But
deferred acceptance requires facilities to *rank* clients and clients to
*propose* to their next choice only after being rejected by their current
one, with the classic guarantee coming from that bilateral ranking
structure. Here facilities have no ranking over clients at all -- eviction
is decided purely by a single scalar priority attribute, is triggered by
capacity overflow rather than a facility "rejecting" a proposal, and only
one client is ever in motion in the entire system at a time rather than
every unmatched agent proposing in parallel each round. `instruction.md`
and `SPEC.md` never mention proposals, rankings, or stability, and grading
never checks anything resembling a stability certificate -- only the exact
final assignment, unserved set, and eviction count from the process as
literally specified.

**House allocation with existing tenants / Top Trading Cycles
(Abdulkadiroğlu-Sönmez 1999).** Also close on the surface -- clients have an
existing "tenancy" (home facility) and get reassigned when that breaks.
TTC's mechanism is fundamentally about detecting cycles of mutually
beneficial swaps among agents with existing endowments and executing them
simultaneously. Nothing here involves cycle detection, trading, or
simultaneous execution -- the rule is a strictly sequential, single-agent-
at-a-time bumping process with no notion of a client "trading" its spot for
another's. An agent who tries to apply TTC machinery to this scenario would
produce a different (generally incorrect) final assignment, because there
is no trading step in the specified rule at all.

**Preemptive priority scheduling (OS/real-time-systems analogy).** The
closest *informal* analogy -- higher priority preempts lower priority --
but the standard scheduling literature deals with a single resource (or a
small fixed number of identical servers) and jobs with runtimes/deadlines.
Here there are many differently-capacitated multi-slot resources, no
notion of job duration, and a client's "job" is really a static ranked list
of acceptable resources it will accept in order. There's no citable
scheduling algorithm (EDF, RMS, MLFQ, etc.) whose direct application solves
this; the closest match is only the general preemption *idea*, not a
specific technique with a name, a proof, or a known implementation
strategy an agent could transplant wholesale.

**Bin packing / knapsack.** Ruled out quickly -- there is no optimization
objective here at all (nothing is being maximized or minimized), and the
task grades one specific deterministic trace, not any packing that
satisfies capacity constraints.

## 2. Swap test against the back-catalogue

Compared against the two prior submissions in this line of work
(`periodic-supermesh-remap` and its withdrawn predecessor
`chromatic-phase-bridge`, both built around a continuous, differentiable
mesh/remap adjoint-and-HVP pipeline): the state here is discrete (facility
occupancy, tried-sets, a priority queue), the failure mode is combinatorial
order-dependence rather than an omitted derivative term, and grading is
exact-match replay plus independent structural invariants rather than
numerical-tolerance comparison against a complex-step ground truth. No
single solution or verifier shape could serve both -- there is no renaming
of nouns or swap of a cost function that turns one into the other. This is
a structurally distinct reasoning crux (discrete cascading state versus
continuous sensitivity propagation) and a structurally distinct
verification strategy.

## 3. Is there a citable literature name for the exact fix needed here?

No. The fix is "notice that resolving contested facilities in batched
sweeps produces a different final state than resolving one client at a
time with immediate on-the-spot eviction, and implement the latter, using
per-facility priority structures instead of full rescans so it stays
efficient at scale." That is a behavioral/bookkeeping distinction, not a
named algorithm, a named linearization, or a named matching mechanism --
there is nothing here an agent's training data would let it recall a
citation for and apply mechanically.
