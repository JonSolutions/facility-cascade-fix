"""Reference implementation of the SPEC.md rule: one client in motion at a
time, strictly by priority, immediate on-the-spot eviction resolution.

Efficient by construction: a global max-heap of pending (unassigned,
not-dropped) clients drives the outer loop, and each facility keeps its own
min-heap of residents for O(log n) "evict the lowest priority resident"
lookups, with lazy invalidation of stale heap entries (a client's old
per-facility heap entry is simply ignored once it is no longer actually
resident there). Every client is placed at most len(preference_list) times
before it is dropped, so total heap operations are O(sum(len(preference_list)))
* O(log n), comfortably inside the stated performance budget.
"""
from __future__ import annotations

import heapq


def resolve(scenario: dict) -> dict:
    facilities = {f["facility_id"]: f["capacity"] for f in scenario["facilities"]}
    clients = {c["client_id"]: c for c in scenario["clients"]}
    interdicted = set(scenario.get("interdicted_facilities", []))
    client_ids = sorted(clients.keys())

    current_facility = {cid: None for cid in client_ids}
    dropped = {cid: False for cid in client_ids}
    tried = {cid: set() for cid in client_ids}
    load = {f: 0 for f in facilities}
    resident_heap = {f: [] for f in facilities}  # (priority, client_id)
    pending = []  # (-priority, client_id)
    eviction_count = 0

    def enter(cid, f):
        current_facility[cid] = f
        load[f] += clients[cid]["weight"]
        heapq.heappush(resident_heap[f], (clients[cid]["priority"], cid))

    for cid in client_ids:
        home = clients[cid]["home_facility"]
        if home in interdicted:
            tried[cid].add(home)
            heapq.heappush(pending, (-clients[cid]["priority"], cid))
        else:
            enter(cid, home)

    def resolve_overload(f):
        nonlocal eviction_count
        while load[f] > facilities[f]:
            while True:
                pr, j = heapq.heappop(resident_heap[f])
                if current_facility[j] == f and clients[j]["priority"] == pr:
                    break
            current_facility[j] = None
            load[f] -= clients[j]["weight"]
            tried[j].add(f)
            eviction_count += 1
            heapq.heappush(pending, (-clients[j]["priority"], j))

    while pending:
        negpr, cid = heapq.heappop(pending)
        # each client is pushed at most once per its own unassigned spell,
        # and only reaches pending while genuinely unassigned, so no
        # staleness check is needed here (unlike the per-facility heaps).
        target = None
        for f in clients[cid]["preference_list"]:
            if f in interdicted or f in tried[cid]:
                continue
            target = f
            break
        if target is None:
            dropped[cid] = True
            continue
        enter(cid, target)
        resolve_overload(target)

    assignments = [{"client_id": cid, "facility_id": current_facility[cid]} for cid in client_ids]
    unserved = [cid for cid in client_ids if current_facility[cid] is None]
    return {
        "assignments": assignments,
        "unserved_client_ids": unserved,
        "eviction_count": eviction_count,
    }
