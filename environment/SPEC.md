# Facility reassignment under interdiction -- contract

`reassign` (installed at `/app/reassign`, editable) resolves a facility
reassignment scenario. Some facilities have gone offline (interdicted) and
every client that was homed there needs a new one; placing them can push a
target facility over its capacity, which bumps someone already there, who
then needs a new home too, and so on until everything settles. Your job is
to make `reassign.engine.resolve()` (and the `reassign-cli` wrapper around
it) implement the rule below exactly, and do it efficiently enough to run on
the large scenarios described in "Performance" -- the shipped starter gets
small examples right by luck but is not a correct implementation of this
rule, and it will not scale.

## Input: scenario JSON

```json
{
  "facilities": [{"facility_id": 0, "capacity": 12}, ...],
  "clients": [
    {"client_id": 0, "weight": 2, "priority": 481, "home_facility": 3,
     "preference_list": [1, 4, 0, 7]},
    ...
  ],
  "interdicted_facilities": [3, 9]
}
```

- `facility_id` values are integers, unique, not necessarily contiguous or
  sorted in the array.
- `capacity` is the maximum total client *weight* (not head count) a
  facility may hold outside of a brief overload described below.
- `client_id` values are integers, unique.
- `priority` values are integers and are guaranteed unique within a
  scenario -- you never need a tie-break rule for two clients with the same
  priority, but ties in the *eviction* direction (see below) are specified
  anyway for completeness.
- `preference_list` is an ordered list of facility ids with no duplicate
  entries; it may or may not contain `home_facility`; it never contains a
  facility id that isn't in `facilities`.
- `interdicted_facilities` lists facility ids that are off-limits for the
  entire scenario -- never a valid `home_facility` outcome, never a valid
  preference target, from start to finish. A `home_facility` that names an
  interdicted facility just means that client starts out unassigned.
- Every scenario is guaranteed feasible at the baseline: ignoring
  interdicted facilities, the clients whose `home_facility` isn't
  interdicted never put any single facility over its capacity just by
  starting there. You never have to handle (or invent a rule for) a
  facility that's already over capacity before anyone has moved -- the
  process below only ever resolves an overload that a specific placement
  just caused.

## The resolution rule

Start every client whose `home_facility` is not interdicted assigned there.
A client whose `home_facility` is interdicted starts unassigned, and that
facility counts as "already tried" for that client.

Now repeat the following step until it no longer applies:

Look at the set of clients that are currently unassigned and have not been
permanently dropped (see below). If that set is empty, you're done -- this
is the final state. Otherwise, take the single client in that set with the
highest `priority` (this is why priorities are unique: there's exactly one
such client). That client looks at its own `preference_list`, in order, and
finds the first facility that is (a) not interdicted and (b) not a facility
this specific client has already tried before. If there is no such facility
left, the client is **permanently dropped**: it stays unassigned for the
rest of the run and is never reconsidered again. If there is such a
facility, the client is placed there right now. Placement never checks the
facility's current load -- headroom is irrelevant at the moment a client
moves in.

Immediately after that placement, check the target facility's total
resident weight against its capacity. If it's now over capacity, remove
residents one at a time -- always the currently-resident client with the
*lowest* priority (break a tie, if it could ever happen, by removing the
higher `client_id` first) -- marking that facility as "tried" for each
client removed, until the facility's total weight is back at or under
capacity. Every client removed this way becomes unassigned again and is a
candidate for the very next iteration of this whole step, on equal footing
with everyone else currently unassigned.

That's the entire rule: one client at a time, strictly by priority, with
immediate on-the-spot resolution of whatever overload that placement
causes, before ever looking at the next client. There is no separate
"batch" phase and no facility-by-facility sweep -- exactly one client is
ever in motion at any point in the process.

A scenario always settles in a bounded number of these steps, since each
client can be placed at most `len(preference_list)` times before running
out of facilities to try.

## Output

`resolve(scenario)` returns, and `reassign-cli --scenario IN --out OUT`
writes to `OUT` as JSON:

```json
{
  "assignments": [{"client_id": 0, "facility_id": 4}, {"client_id": 1, "facility_id": null}, ...],
  "unserved_client_ids": [1, 17, 42],
  "eviction_count": 9
}
```

- `assignments` must contain exactly one entry per input client, in any
  order, giving that client's facility in the final settled state, or
  `null` if that client ended up permanently dropped.
- `unserved_client_ids` is exactly the client ids with a `null` facility
  above.
- `eviction_count` is the total number of removal events over the entire
  run -- if the same client is removed more than once before finally being
  placed for good (or dropped), each removal counts separately.

## Performance

Scenarios in grading range up to 20,000 clients and 2,000 facilities.
Preference lists are never longer than 20 entries. Grading calls
`reassign.engine.resolve()` directly (not through a subprocess per
scenario) for a whole batch of scenarios in one process, and that process
runs under a shared 180-second CPU budget, a 3 GiB memory cap, and limits
of 64 open file descriptors and 32 processes/threads for the entire batch
-- plus a 25-second wall-clock ceiling on any single one of the largest
scenarios. Stick to the standard library and don't spawn subprocesses or
extra threads. An approach that re-scans every client or re-sums every
facility's load from scratch on each of the (up to tens of thousands of)
placement/eviction events will not finish in time.

## What's already here

`/app/reassign/engine.py` has `resolve()` wired up and `reassign-cli`
installed and on `PATH`. Both run without crashing and get the handful of
tiny examples in `/app/smoke_examples/` right. That is not the same as
implementing the rule above -- work through a scenario with more than one
contested facility by hand and compare it against what `resolve()` actually
returns.
