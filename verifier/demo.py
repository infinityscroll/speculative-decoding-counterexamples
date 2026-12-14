"""Two exact four-token examples. No floating point, model, or solver dependency."""
from fractions import Fraction as F
from itertools import permutations
from verify_exact import test
from exact import norm, Plan


def rejection_hit(p, q, k):
    """Enumerate recursive rejection sampling for comparison, including residual hits."""
    p, q = norm(p), norm(q)
    total = F(0)
    for order in permutations(range(len(p)), k):
        target, draft = p, q
        mass = alive = F(1)
        for x in order:
            mass *= draft[x]
            if alive:
                alive *= 1 - min(1, target[x] / draft[x])
                if alive:
                    target = norm([max(0, a - b) for a, b in zip(target, draft)])
            draft = norm([v if i != x else 0 for i, v in enumerate(draft)])
        total += mass * ((1 - alive) + alive * sum(target[i] for i in order))
    return total


for p, q, k, expected in [
    ([57, 1, 1, 1], [3, 1, 1, 1], 3, F(1)),
    ([1, 1, 1, 1], [1, 2, 3, 4], 2, F(827, 840)),
]:
    row = test(p, q, k)  # full marginal and independently solved max flow
    hit = 1 - Plan(p, q, k).loss
    baseline = rejection_hit(p, q, k)
    assert F(row['alpha']) == hit == expected
    assert baseline <= hit
    if k == 3:
        assert baseline == F(191, 200)
    else:
        assert F(row['swap']) > 0
    print(f"{k} drafts, {row['orders']} orders. RRS {baseline}, verifier {hit}, max flow {expected}.")
