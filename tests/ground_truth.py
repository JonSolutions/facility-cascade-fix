"""Independent ground truth: a deliberately dumb, no-incremental-bookkeeping
restatement of the SPEC.md rule. Recomputes residents and loads from scratch
by full rescan on every single step. Structurally unrelated to the heap-based
reference solution (no priority queues, no lazy invalidation, no per-facility
running totals) -- this exists so a bug shared between the reference
implementation and the checker can't hide. Never import solution code here.

Not performant (O(n) work per step) -- deliberately so; it is only ever run
on the small-to-moderate hidden cases, never on the large performance-stress
scenarios, which are timed against the agent's own output instead (see
test_hidden.py).
"""


def resolve(scenario: dict) -> dict:
    facilities = {f["facility_id"]: f["capacity"] for f in scenario["facilities"]}
    clients = {c["client_id"]: c for c in scenario["clients"]}
    interdicted = set(scenario.get("interdicted_facilities", []))
    client_ids = sorted(clients.keys())

    assignment = {cid: None for cid in client_ids}
    tried = {cid: set() for cid in client_ids}
    dropped = {cid: False for cid in client_ids}
    eviction_count = 0

    for cid in client_ids:
        home = clients[cid]["home_facility"]
        if home in interdicted:
            tried[cid].add(home)
        else:
            assignment[cid] = home

    def residents(f):
        return [cid for cid in client_ids if assignment[cid] == f]

    def load(f):
        return sum(clients[cid]["weight"] for cid in residents(f))

    steps = 0
    max_steps = 50 * sum(len(clients[cid]["preference_list"]) for cid in client_ids) + 1000
    while True:
        candidates = [cid for cid in client_ids if assignment[cid] is None and not dropped[cid]]
        if not candidates:
            break
        candidates.sort(key=lambda cid: (-clients[cid]["priority"], cid))
        cid = candidates[0]
        target = None
        for f in clients[cid]["preference_list"]:
            if f in interdicted or f in tried[cid]:
                continue
            target = f
            break
        if target is None:
            dropped[cid] = True
            steps += 1
            continue
        assignment[cid] = target
        while load(target) > facilities[target]:
            res = residents(target)
            worst = min(res, key=lambda j: (clients[j]["priority"], -j))
            assignment[worst] = None
            tried[worst].add(target)
            eviction_count += 1
        steps += 1
        if steps > max_steps:
            raise RuntimeError("ground truth did not settle -- generator produced a bad scenario")

    return {
        "assignments": [{"client_id": cid, "facility_id": assignment[cid]} for cid in client_ids],
        "unserved_client_ids": [cid for cid in client_ids if assignment[cid] is None],
        "eviction_count": eviction_count,
    }
