# facility-cascade-fix

Repair task: a facility-reassignment engine (`/app/reassign`) needs to
correctly and efficiently replay a strict, one-client-at-a-time priority
cascade after a set of facilities is taken offline. Full contract in
`environment/SPEC.md`.

## Difficulty

The scenario data is entirely synthetic -- a seeded Python generator built
for this task, no real facility/client dataset behind it. What makes this
hard isn't any single formula; the specified rule (always process the
single highest-priority unassigned client next, place it into its next
untried preference with no capacity check, then resolve whatever overload
that one placement causes before moving on) has no name in the combinatorics
or operations-research literature to pattern-match against. It has to be
implemented from the behavioral description, and getting it right requires
actually noticing that a superficially equivalent design -- resolve every
over-capacity facility, then place every currently-unassigned client in one
pass, repeat -- is not the same rule. The two agree on any scenario with a
single contested facility or non-overlapping preferences, which is exactly
what the two small examples shipped with the starter code look like, and
diverge only once several clients are competing for the same facility at
once. Finding that gap takes constructing adversarial scenarios and
comparing against the spec, not reading the starter's source more closely.

On top of the correctness question, the fix has to scale: graded scenarios
run up to 20,000 clients and 2,000 facilities, which rules out any
implementation that recomputes facility occupancy from scratch on every one
of the (potentially tens of thousands of) placement and eviction events.
This is the same pair of problems a systems engineer building a real
failover or capacity-rebalancing service would face together -- get the
semantics right under contention, and make it fast enough to run online.

## Reference solution

The reference implementation drives everything off two heaps: one global
max-priority heap of clients that are currently unassigned and not yet
permanently dropped, and one min-priority heap per facility of its current
residents. The outer loop always pops the globally highest-priority pending
client, tries its next untried non-interdicted preference, and if that
placement overloads the target facility, pops that facility's own
lowest-priority resident (skipping any heap entries that have gone stale
because that client has since moved elsewhere) and repeats until the
facility is back under capacity, re-queuing whoever got bumped. Because a
given client can be placed into each facility in its preference list at
most once before running out of options, the total number of placement and
eviction events across a whole scenario is bounded by the sum of
preference-list lengths, which is what keeps every graded scenario well
inside the time budget.

## Verification

The verifier runs in a separate, fully offline container and never imports
or executes the repaired package directly in its own process. Everything
touching `/app/reassign` goes through one small runner module invoked as an
unprivileged system user, with dropped capabilities and CPU/memory/file
descriptor/process limits (shared across a whole batch of scenarios, plus a
per-scenario wall-clock ceiling for the largest ones), after the mounted
artifact has been made read-only. Correctness is graded against a second,
structurally unrelated ground-truth implementation -- a deliberately naive
simulator that recomputes every facility's residents and load from scratch
on every single step, with no priority queues or incremental state of any
kind -- across five hand-crafted scenarios built to expose the
batched-vs-strict-cascade divergence (each starting from a capacity-feasible
baseline, since the rule has no defined behavior for a facility that's
already over capacity before anyone moves), 60 seeded random scenarios up
to 300 clients, and two further random scenarios at 1,000 and 2,000 clients
to make sure a scale-dependent shortcut has nowhere to hide. Every one of
those scenarios was confirmed to actually force at least one eviction --
none of them are solvable by simply copying `home_facility` forward. A
separate set of larger scenarios (5,000 / 12,000 / 20,000 clients) is graded
on wall-clock time and on structural invariants recomputed independently
from the raw output -- every client accounted for exactly once, no facility
left over capacity, no client left on an interdicted facility -- rather than
by full replay against the naive checker, since that checker isn't fast
enough to serve as ground truth at that scale; correctness there rests on
the exact-match proof already established up to 2,000 clients plus the
algorithm being size-invariant, not on independent verification at 20,000.
