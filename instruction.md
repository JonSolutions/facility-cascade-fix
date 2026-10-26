Fixing a bug in a facility reallocation engine. There's already a small package pip-installed (editable) at /app/reassign — edits take effect right away, no reinstall needed.

The setup: a bunch of facilities, each with a capacity, serving a population of clients. Some facilities have gone permanently offline — this codebase calls that "interdicted" — and everyone who lived there needs a new spot. Moving someone into a facility can push it over capacity, and when that happens the lowest-priority person there gets bumped and needs a new spot too. That can chain for a while before it settles.

The full contract — how a client picks a new facility, exactly when and who gets bumped, the input/output JSON shapes, the performance requirement — is written out in /app/SPEC.md. Read it closely. A few details in there (when capacity actually gets checked relative to placement, how ties break, what "permanently dropped" means) are easy to misread, and every one of them affects grading.

The existing code isn't obviously wrong. Run it on the two examples in /app/smoke_examples/ and the output looks reasonable. It only breaks once there's real contention — more than one facility filling up around the same time, clients bumped from different places landing on the same target. The fastest way to find where it diverges is to write a few scenarios like that yourself and check them by hand against SPEC.md, or with something slow and dead simple you trust — not by trying to spot the bug from reading the source.

Once you know where it disagrees with the spec, fix reassign.engine (and the CLI wrapper too, if it makes the same assumption). Don't stop at small hand-built cases — grading goes up to tens of thousands of clients, and an implementation that recomputes a facility's occupancy from scratch on every placement or eviction won't finish in time. You need real bookkeeping, not a literal transcription of the rule.

One thing worth flagging up front: checking a facility's remaining capacity before placing someone is not part of the rule. Placement never looks at capacity — only the moment right after does. Beyond that, how you structure the fix is your call; SPEC.md defines what has to be true of the output, not how to get there.

Network access is available if you want it, but grading happens separately, offline, with nothing but the standard library installed — so reassign.engine itself needs to be stdlib-only (heapq is more than enough here). Use the network for research, not for a dependency you're planning to import later.

You have 10800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
