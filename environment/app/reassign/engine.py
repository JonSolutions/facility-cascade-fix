"""Facility reassignment engine -- starter implementation.

This module resolves a facility-reassignment scenario: some facilities have
been taken offline (interdicted), the clients who were assigned to them need
new homes, and placing them can overload other facilities, which in turn
bumps existing occupants, and so on. See /app/SPEC.md for the full contract.

This starter version passes the small examples in tests/smoke fine, but it
has a real bug in how it orders the cascade -- see SPEC.md for what the
grader actually expects.
"""
from __future__ import annotations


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

    def load(f):
        return sum(clients[cid]["weight"] for cid in client_ids if assignment[cid] == f)

    facility_ids_sorted = sorted(facilities.keys())
    rounds = 0
    max_rounds = 20 * (len(client_ids) + len(facility_ids_sorted)) + 200
    while True:
        rounds += 1
        if rounds > max_rounds:
            raise RuntimeError("cascade did not settle -- check for a cyclic scenario")
        changed = False

        for f in facility_ids_sorted:
            if f in interdicted:
                continue
            while load(f) > facilities[f]:
                residents = [cid for cid in client_ids if assignment[cid] == f]
                worst = min(residents, key=lambda cid: clients[cid]["priority"])
                assignment[worst] = None
                tried[worst].add(f)
                eviction_count += 1
                changed = True

        pool = [cid for cid in client_ids if assignment[cid] is None and not dropped[cid]]
        pool.sort(key=lambda cid: -clients[cid]["priority"])
        for cid in pool:
            prefs = clients[cid]["preference_list"]
            placed = False
            for f in prefs:
                if f in interdicted or f in tried[cid]:
                    continue
                assignment[cid] = f
                placed = True
                changed = True
                break
            if not placed:
                remaining = [f for f in prefs if f not in interdicted and f not in tried[cid]]
                if not remaining:
                    dropped[cid] = True
                    changed = True

        if not changed:
            break

    return {
        "assignments": [{"client_id": cid, "facility_id": assignment[cid]} for cid in client_ids],
        "unserved_client_ids": [cid for cid in client_ids if assignment[cid] is None],
        "eviction_count": eviction_count,
    }
