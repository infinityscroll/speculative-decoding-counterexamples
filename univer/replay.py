"""Offline, exact one-step and full-depth analysis of the 31 frozen parent laws."""

import json
from fractions import Fraction as F
from itertools import combinations, permutations
from math import lcm

from fetch import BASE
from load_pinned import verifier

ref = verifier()


def rr(p, q):
    """Integrate the RRSw branch over both proposals, both coins and any residual."""
    slots = [F(0), F(0)]
    emitted = [F(0)] * len(p)
    if p == q:
        return (F(1), F(0))
    residual = ref.norm([max(F(0), x - y) for x, y in zip(p, q, strict=True)])
    for i, j in permutations(range(len(p)), 2):
        q2 = q[j] / (1 - q[i])
        mass = q[i] * q2
        a = min(F(1), p[i] / q[i])
        b = min(F(1), residual[j] / q2)
        first = mass * a
        second = mass * (1 - a) * b
        slots[0] += first
        slots[1] += second
        emitted[i] += first
        emitted[j] += second
        miss = mass - first - second
        if miss:
            after = ref.norm(
                [
                    max(F(0), x - (q[k] / (1 - q[i]) if k != i else 0))
                    for k, x in enumerate(residual)
                ]
            )
            assert after[i] == after[j] == 0
            for k, x in enumerate(after):
                emitted[k] += miss * x
    assert tuple(emitted) == p
    return tuple(slots)


def ss_slots(plan):
    """Compute which ordered proposal is hit by the exact verifier."""
    slots = [F(0), F(0)]
    blocks = plan.block_probabilities()
    for ids in permutations(range(plan.n), 2):
        i, j = ids
        w = plan.q[i] * plan.q[j] / (1 - plan.q[i])
        for (h, t), prob in blocks.items():
            if h <= max(ids) < t:
                for k, chance in ref.flat(plan.q, ids, h, t).items():
                    slots[ids.index(k)] += (
                        w * prob * chance * min(F(1), plan.p[k] / plan.b[k])
                    )
    assert sum(slots) == 1 - plan.loss
    return tuple(slots)


def cuts(p, q, ss):
    """Independent enumeration of 1,024 cuts via unordered pairs and a subset sum transform."""
    n = len(q)
    pairs = {}
    z = 1 - sum(w * w for w in q)
    for i, j in combinations(range(n), 2):
        mass = q[i] * q[j] * ((1 / (1 - q[i]) + 1 / (1 - q[j])) if ss else 2 / z)
        pairs[frozenset([i, j])] = mass
    assert sum(pairs.values()) == 1
    unit = lcm(*(x.denominator for x in [*p, *pairs.values()]))
    values = [0] * (1 << n)
    for i, x in enumerate(p):
        values[1 << i] = -int(x * unit)
    for (i, j), v in pairs.items():
        values[(1 << i) | (1 << j)] = int(v * unit)
    for i in range(n):
        for mask in range(1 << n):
            if mask & (1 << i):
                values[mask] += values[mask ^ (1 << i)]
    bound = 1 - F(max(values), unit)
    assert bound == ref.flow(p, pairs)
    return bound


def depth(slot_probs):
    """Distribution of accepted edges, recomputing proposals independently at each node."""
    dist = {i: [F(1)] for i in range(31, 63)}
    means = {i: F(0) for i in range(31, 63)}
    for i in range(30, -1, -1):
        a, b = slot_probs[i]
        left, right = 2 * i + 1, 2 * i + 2
        dist[i] = [1 - a - b] + [
            a * x + b * y for x, y in zip(dist[left], dist[right], strict=True)
        ]
        means[i] = a * (1 + means[left]) + b * (1 + means[right])
        assert sum(dist[i]) == 1 and min(dist[i]) >= 0
        assert means[i] == sum(k * v for k, v in enumerate(dist[i]))
    return {"mean": float(means[0]), "depth_probabilities": [float(x) for x in dist[0]]}


def analyze():
    inputs = json.loads((BASE / "fixture.json").read_text())
    assert len(inputs["p"]) == len(inputs["q"]) == 31
    rows = []
    rrw = []
    opt = []
    for node, (P, Q) in enumerate(zip(inputs["p"], inputs["q"], strict=True)):
        assert len(P) == len(Q) == 10
        p, q = ref.norm(P), ref.norm(Q)
        rrw.append(rr(p, q))
        opt.append(ss_slots(ref.Plan(P, Q, 2)))
        check = ref.test(P, Q, 2)
        ss = cuts(p, q, True)
        cps = cuts(p, q, False)
        assert F(check["alpha"]) == sum(opt[-1]) == ss >= sum(rrw[-1])
        rows.append(
            {
                "node": node,
                "rrsw": sum(rrw[-1]),
                "ss": ss,
                "cps": cps,
                "rrsw_first": rrw[-1][0],
                "ss_first": opt[-1][0],
            }
        )
    averages = {
        key: float(sum(x[key] for x in rows) / len(rows))
        for key in ["rrsw", "ss", "cps"]
    }
    return {
        "equal_parent_mean": averages,
        "strict_gain": sum(x["ss"] > x["rrsw"] for x in rows),
        "law_mismatch": sum(x["ss"] != x["cps"] for x in rows),
        "tree": {"rrsw": depth(rrw), "ss": depth(opt)},
        "nodes": [
            {k: float(v) if isinstance(v, F) else v for k, v in x.items()} for x in rows
        ],
    }


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2))
