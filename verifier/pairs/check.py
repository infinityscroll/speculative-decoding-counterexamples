"""Exhaust all branches of the rational algorithm and independently solve every cut."""
import json
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import combinations, permutations, product
from pathlib import Path
from random import Random
from pair import Plan


class Split(Exception):
    pass


def distribution(plan, history=(), mass=F(1)):
    h = iter(history)
    def choose(p):
        out = next(h, None)
        if out is None:
            raise Split(p)
        return out
    try:
        result = plan.blocks(choose)
    except Split as exc:
        p, = exc.args
        assert isinstance(p, F) and 0 <= p <= 1
        if p:
            yield from distribution(plan, history+(True,), mass*p)
        if p < 1:
            yield from distribution(plan, history+(False,), mass*(1-p))
        return
    yield mass, result


def verify(q, c):
    n = len(q)
    plan = Plan(q, c)
    pairs = defaultdict(F)
    for i,j in permutations(range(n),2):
        if q[i] and q[j]:
            pairs[min(i,j), max(i,j)] += F(q[i]*q[j],sum(q)*(sum(q)-q[i]))
    assert sum(pairs.values()) == 1
    optimum = min(sum(c[i] for i in range(n) if m >> i & 1)
                  + sum(w for (i,j),w in pairs.items() if not ((m>>i & 1) and (m>>j & 1)))
                  for m in range(1<<n))
    assert plan.value == optimum, (q,c,plan.value,optimum)
    assert sum(plan.b) == 1
    assert all(0 <= x <= y for x, y in zip(plan.t, plan.t[1:]))
    assert min(plan.slack) == 0
    observed = [F(0)]*n
    branches = count = 0
    for weight,blocks in distribution(plan):
        branches += 1
        expected = [F(0)]*n
        for B in blocks:
            assert B.mass*B.value == plan.F[B.hi]-plan.F[B.lo], (q,c,B)
            for i in range(B.lo,B.hi):
                expected[plan.order[i]] = B.value*plan.d[i]
        current = [F(0)]*n
        for (i,j),w in pairs.items():
            p = plan.probability(i,j,blocks)
            assert 0 <= p <= 1 and p+plan.probability(j,i,blocks)==1
            current[i] += p*w
            current[j] += (1-p)*w
            count += 1
        assert current == expected, (current,expected)
        observed = [x + weight*y for x,y in zip(observed,current)]
    assert observed == plan.b
    # No unused pair can touch an unsatisfied capacity on either endpoint.
    for (i,j),w in pairs.items():
        if plan.b[i] > c[i] and plan.b[j] < c[j]:
            assert all(plan.probability(i,j,B)==0 for _,B in distribution(plan))
        if plan.b[j] > c[j] and plan.b[i] < c[i]:
            assert all(plan.probability(j,i,B)==0 for _,B in distribution(plan))
    fast = Plan(q,c,exact=False)
    assert abs(fast.value - float(optimum)) < 1e-10
    return branches,count


def main():
    tests = []
    for qi in product((1,2,4), repeat=3):
        for caps in product((0,1,2), repeat=3):
            tests.append((list(qi),[F(i,3) for i in caps]))
    tests.extend([
        ([2,0,3,0,1], [F(1,5)]*5),
        ([1,0,1], [0,F(3,2),0]),
        ([10**12,11,11,4,3,2,1], [F(1,7)]*7),
        ([1,1,1,1,1], [0,0,0,0,0]),
        ([9,3,2,5,5,4], [F(1,400000)]*6),
        ([4,3,2,1],[F(1,4)]*4),
    ])
    rng = Random(37)
    for n in range(2,8):
        for r in range(30):
            q = [rng.randrange(1,19) for i in range(n)]
            c = [rng.randrange(1,16) for i in range(n)]
            t = [F(1),F(3,7),F(6,5),F(4),F(1)][r%5]
            tests.append((q,[t*i/sum(c) for i in c]))
    stats = Counter()
    for q,c in tests:
        leaves,pairs = verify(q,c)
        stats["maximum_branches"]=max(leaves,stats["maximum_branches"])
        stats["branches"]+=leaves
        stats["endpoint_probabilities"]+=pairs
        stats["total_cap_" + ("below" if sum(c)<1 else "above" if sum(c)>1 else "equal")] += 1
    stats["cases"]=len(tests)
    print(stats)
    Path('checks.json').write_text(json.dumps(stats,indent=2)+'\n')


if __name__=='__main__':
    main()
