"""Independent enumeration of mixed, SS and projected paths with exact max flow."""
from collections import defaultdict, deque, Counter
from fractions import Fraction as F
from itertools import permutations, product
from pathlib import Path
from random import Random
import json

from mixed import Plan, flat, cubic_changes, polynomial_changes


def flow(p,law):
    src, sink = -1, -2
    cap = defaultdict(F)
    neighbors = defaultdict(set)
    def edge(a,b,c):
        cap[a,b] += c
        neighbors[a].add(b)
        neighbors[b].add(a)
    for i,w in enumerate(p):
        edge(i,sink,w)
    for path,w in law.items():
        S = frozenset(path)
        edge(src,S,w)
        for j in S:
            edge(S,j,w)
    ans = F(0)
    while True:
        seen = {src:None}
        queue = deque([src])
        while queue and sink not in seen:
            a = queue.popleft()
            for b in neighbors[a]:
                if b not in seen and cap[a,b]:
                    seen[b] = a
                    queue.append(b)
        if sink not in seen:
            return ans
        amount = F(1)
        b = sink
        while b!=src:
            a = seen[b]
            amount = min(amount,cap[a,b])
            b = a
        ans += amount
        b = sink
        while b!=src:
            a = seen[b]
            cap[a,b] -= amount
            cap[b,a] += amount
            b = a


def race_law(q,k,heavy):
    paths = {():F(1)}
    for _ in range(k):
        new = {}
        for s,v in paths.items():
            eligible = [i for i in range(len(q)) if i not in heavy or i not in s]
            total = sum(q[i] for i in eligible)
            for i in eligible:
                new[s+(i,)] = v*q[i]/total
        paths = new
    assert sum(paths.values())==1
    return paths


def projection(q,k,heavy,ss):
    projected = defaultdict(F)
    def visit(s,path,mass):
        if len(s)==k:
            projected[s] += mass
            return
        used = set(s)
        options = {i:q[i] for i in used if i not in heavy}
        options[path[len(used)]] = sum(w for i,w in enumerate(q) if i not in used)
        for i,w in options.items():
            visit(s+(i,),path,mass*w/sum(options.values()))
    for path,m in ss.items():
        visit((),path,m)
    return projected


class Split(Exception):
    pass


def partitions(plan):
    def visit(bits,weight):
        ix = iter(bits)
        def choose(p):
            val = next(ix,None)
            if val is None:
                raise Split(p)
            return val
        try:
            blocks = plan.blocks(choose)
        except Split as ex:
            p, = ex.args
            if p:
                yield from visit(bits+(True,),weight*p)
            if p<1:
                yield from visit(bits+(False,),weight*(1-p))
            return
        yield blocks,weight
    yield from visit((),F(1))


def check(plan,stats):
    q, k, H = plan.q, plan.k, plan.heavy
    if k==3:
        assert cubic_changes(q,H)==polynomial_changes(q,H,k)
    support = set(range(len(q)))
    ss = race_law(q,k,support)
    mixed = race_law(q,k,H)
    assert mixed==projection(q,k,H,ss)
    assert flow(plan.p,mixed)==plan.value
    ss_value = flow(plan.p,ss)
    assert plan.value<=ss_value<=plan.upper
    stats["cases"] += 1
    stats["pure_ss_cases"] += H==support
    stats["pure_iid_cases"] += not H
    stats["strict_mixed_cases"] += bool(H) and H!=support
    stats["matched_ss_optimum"] += plan.value==ss_value
    d = F(0)
    common = False
    for j,g in enumerate(plan.G):
        if j:
            d+=plan.p[j-1]
        if g-d==1-plan.value and (k==1 or j==len(q) or set(range(j))<=H):
            common = True
    assert common==(ss_value==plan.value)
    stats["by_certificate"] += plan.value==plan.upper
    stats["mixed_ordered_paths"] += len(mixed)
    stats["ss_ordered_paths"] += len(ss)
    slopes = []
    for i in range(1,len(q)+1):
        true = sum(m for s,m in ss.items() if max(s)<i)
        mix = sum(m for s,m in mixed.items() if max(s)<i)
        assert plan.lower[i]<=true<=mix==plan.G[i]
        slopes.append((mix-plan.G[i-1])/q[i-1])
    assert slopes==sorted(slopes)

    output = [F(0)]*len(plan.target)
    hits = F(0)
    for blocks,w in partitions(plan):
        stats['partitions'] += 1
        issued = [F(0)]*len(q)
        for path,v in mixed.items():
            B=next(B for B in blocks if B.lo<=max(path)<B.hi)
            dist = flat(q,H,path,B.lo,B.hi)
            assert set(dist)<=set(path)
            for i,z in dist.items():
                if not z:
                    continue
                issued[i] += v*z
                kept = min(F(1), plan.p[i]/plan.b[i])
                mass = w*v*z
                output[plan.ids[i]] += mass*kept
                hits += mass*kept
                if kept<1:
                    for j,c in enumerate(plan.residual):
                        if c:
                            val = mass*(1-kept)*c/sum(plan.residual)
                            output[j] += val
                            if j in plan.rank and plan.rank[j] in path:
                                hits += val
        for B in blocks:
            block_total = plan.G[B.hi]-plan.G[B.lo]
            for i in range(B.lo,B.hi):
                assert issued[i]==block_total*q[i]/B.mass
    assert tuple(output)==plan.target and hits==plan.value
    return ss_value


def main():
    stats = Counter()
    rng = Random(319)
    for n in range(2,6):
        q = [rng.randint(1,10) for _ in range(n)]
        p = [rng.randint(0,10) for _ in range(n)]
        for k in range(1,min(4,n)+1):
            for mask in range(1<<n):
                H = [i for i in range(n) if mask>>i & 1]
                check(Plan(p,q,k,H),stats)
    for _ in range(32):
        n = rng.randint(3,6)
        k = rng.randint(1,min(n,5))
        p = [rng.randint(0,13) for _ in range(n)] + [rng.randint(0,13)]
        q = [rng.choice([1,3,5,10**9]) for _ in range(n)] + [0]
        H = [i for i in range(n) if rng.randrange(2)]
        check(Plan(p,q,k,H),stats)
    plan = Plan([1,5,2,4],[4,7,1,2],3,[1])
    ss = race_law(plan.q,3,set(range(4)))
    choices = list(ss)
    counts = [0]*4
    for s in rng.choices(choices,weights=list(map(float,ss.values())),k=5000):
        counts[plan.verify([plan.ids[i] for i in s],rng)] += 1
    stats['max_smoke_error'] = float(max(abs(F(v,5000)-p) for v,p in zip(counts,plan.target)))
    assert stats['max_smoke_error']<.04
    print(stats)
    Path('checks.json').write_text(json.dumps(stats,indent=2)+'\n')


if __name__=="__main__":
    main()
