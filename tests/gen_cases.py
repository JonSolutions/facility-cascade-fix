"""Deterministic scenario generation for the hidden test suite: a seeded
random generator for broad coverage, plus a handful of hand-crafted
scenarios engineered to isolate the specific batching bug the starter
engine has (see authoring/evidence/baseline_matrix.md for proof these are
actually needed -- the random suite alone does not reliably trip it)."""
import random


def gen_random_scenario(seed, n, m, pref_len_max=None, weight_max=4, interdict_frac=0.3):
    rng = random.Random(seed)
    pref_len_max = pref_len_max or min(m, 12)
    capacities = {f: rng.randint(3, 9) for f in range(m)}
    loads = {f: 0 for f in range(m)}
    clients = []
    priorities = list(range(1, n + 1))
    rng.shuffle(priorities)
    for i in range(n):
        w = rng.randint(1, weight_max)
        order = list(range(m))
        rng.shuffle(order)
        home = None
        for f in order:
            if loads[f] + w <= capacities[f]:
                home = f
                break
        if home is None:
            f = order[0]
            capacities[f] += w
            home = f
        loads[home] += w
        k = rng.randint(1, pref_len_max)
        prefs = rng.sample(range(m), k)
        clients.append(dict(client_id=i, weight=w, priority=priorities[i],
                             home_facility=home, preference_list=prefs))
    # every graded scenario must force genuine contention -- a scenario with
    # no interdiction at all is trivially solved by "assignment = home", which
    # makes it useless for discriminating a correct implementation from one
    # that does nothing, so at least one facility always goes offline.
    ninterdict = max(1, min(m - 1, int(m * interdict_frac)))
    interdicted = rng.sample(range(m), ninterdict)
    return {
        "facilities": [{"facility_id": f, "capacity": capacities[f]} for f in range(m)],
        "clients": clients,
        "interdicted_facilities": interdicted,
    }


def _scn(facilities, clients, interdicted):
    return {
        "facilities": [{"facility_id": f, "capacity": c} for f, c in facilities.items()],
        "clients": clients,
        "interdicted_facilities": interdicted,
    }


def handcrafted_scenarios():
    cases = {}

    # H1: the exact multi-hop bump chain worked out by hand in authoring notes.
    cases["h1_three_hop_chain"] = _scn(
        {0: 1, 1: 1, 2: 1},
        [
            dict(client_id=0, weight=1, priority=10, home_facility=0, preference_list=[1, 2]),
            dict(client_id=1, weight=1, priority=5, home_facility=1, preference_list=[2, 0]),
            dict(client_id=2, weight=1, priority=1, home_facility=2, preference_list=[0, 1]),
        ],
        [0],
    )

    # H2: three clients converge on one facility from the same unassigned pool --
    # a batched implementation piles all three in before any eviction, a strict
    # one-at-a-time implementation never lets more than one extra body build up.
    cases["h2_shared_target"] = _scn(
        {0: 1, 1: 5},
        [
            dict(client_id=0, weight=1, priority=30, home_facility=1, preference_list=[0]),
            dict(client_id=1, weight=1, priority=20, home_facility=1, preference_list=[0]),
            dict(client_id=2, weight=1, priority=10, home_facility=1, preference_list=[0]),
        ],
        [1],
    )

    # H3: two clients bumped out of the same interdicted facility land on two
    # different facilities and immediately overload both of those; the two
    # evictees that produces then both head for a shared third facility.
    # Every non-interdicted client's baseline home is within capacity on its
    # own (0 is interdicted, so it contributes nothing to anyone's baseline
    # load) -- this is deliberately different from an earlier draft of this
    # case that started two facilities already over capacity before any
    # client ever moved, which the spec has no rule for resolving at all.
    cases["h3_two_source_collision"] = _scn(
        {0: 1, 1: 1, 2: 1, 3: 5},
        [
            dict(client_id=0, weight=1, priority=90, home_facility=0, preference_list=[1, 2]),
            dict(client_id=1, weight=1, priority=70, home_facility=0, preference_list=[2, 1]),
            dict(client_id=2, weight=1, priority=50, home_facility=1, preference_list=[3]),
            dict(client_id=3, weight=1, priority=10, home_facility=2, preference_list=[3]),
        ],
        [0],
    )

    # H4: a client gets bumped once and then finds its own (single-entry)
    # preference list already exhausted, so it is permanently dropped rather
    # than trying anywhere else. Facility 1 alone holds client 1 at capacity
    # at baseline, so nothing starts over capacity.
    cases["h4_exhausted_preferences"] = _scn(
        {0: 1, 1: 1},
        [
            dict(client_id=0, weight=1, priority=100, home_facility=0, preference_list=[1]),
            dict(client_id=1, weight=1, priority=1, home_facility=1, preference_list=[1]),
        ],
        [0],
    )

    # H5: heavier-weight clients so capacity is crossed by weight sum, not
    # headcount -- facility 1 alone holds client 1 (weight 2) at baseline,
    # comfortably within capacity 3, and only goes over once client 0 (also
    # weight 2) is bumped in on top of it.
    cases["h5_weighted_capacity"] = _scn(
        {0: 1, 1: 3},
        [
            dict(client_id=0, weight=2, priority=50, home_facility=0, preference_list=[1]),
            dict(client_id=1, weight=2, priority=10, home_facility=1, preference_list=[1]),
        ],
        [0],
    )

    return cases
