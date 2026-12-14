"""Exhaust all partition branches and true thinning masses, including deliberately coarse approximations."""
from collections import defaultdict
from itertools import product,permutations
from fractions import Fraction as F
from pathlib import Path
from random import Random
import json
from certified import Plan,propto,small
from exact import one,zero,cdf,flat,norm
from verify_exact import flow
from rounding import round_blocks

class Split(Exception):pass
def partitions(z,S):
    n=len(z.q)
    ratios=[F(z.b[t],z.q[i]) for i,t in enumerate(z.ids)]
    def recurse(prefix,mass):
        it=iter(prefix)
        def choose(p):
            assert isinstance(p,F) and 0<=p<=1
            try:return next(it)
            except StopIteration:raise Split(p)
        try:
            ans=round_blocks([F(v) for v in z.q],ratios,[F(s) for s in z.slack],choose)
            assert all(t.value*t.mass==(z.G[t.hi]-z.G[t.lo])*S for t in ans)
            yield mass,ans
        except Split as e:
            p=e.args[0]
            if p:yield from recurse(prefix+[True],mass*p)
            if p<1:yield from recurse(prefix+[False],mass*(1-p))
    return list(recurse([],one))
def check(p0,q0,k,bits,rng):
    z=Plan(p0,q0,k,bits)
    d=norm(z.q);p=norm(p0);n=len(d)
    # True increments from independent subset recursion.
    C=cdf(d,k)
    assert all(z.G[i+1]-z.G[i]<=z.den*(C[i+1]-C[i]) for i in range(n))
    assert z.missing<=F(1,1<<bits)
    parts=partitions(z,sum(p0))
    assert sum(u for u,_ in parts)==1
    blocks=defaultdict(F)
    for u,seq in parts:
        for a in seq:blocks[a.lo,a.hi]+=u
    probabilities=defaultdict(F)
    output=[zero]*len(p)
    selector=[zero]*len(p)
    count=0
    hits=zero
    for ids in permutations(range(n),k):
        count+=1
        actual=[z.ids[j] for j in ids]
        m=one;left=one
        for v in ids:m*=d[v]/left;left-=d[v]
        probabilities[frozenset(actual)]+=m
        unused=m
        for (l,r),wt in blocks.items():
            if not l<=max(ids)<r:continue
            prob=F(z.G[r]-z.G[l],z.den)/(C[r]-C[l])
            assert 0<=prob<=one
            for v,x in flat(d,ids,l,r).items():
                j=z.ids[v]
                amount=m*wt*prob*x
                if not amount:continue
                selector[j]+=amount
                accepted=amount*min(one,F(z.c[j],z.b[j]))
                unused-=accepted;output[j]+=accepted;hits+=accepted
        assert unused>=0
        if unused:
            for i in range(len(p)):
                add=unused*F(max(0,z.c[i]-z.b[i]),z.fallback[-1])
                output[i]+=add
                if i in actual:hits+=add
    assert selector==[F(b,z.total) for b in z.b]
    assert list(p)==output
    opt=flow(p,probabilities)
    assert opt-z.missing<=z.guarantee<=hits<=opt
    # Stress the actual refinement loop with loose precision.
    for j in range(28):
        dr=z.draw(rng)
        assert len(set(dr))==k and min(q0[a] for a in dr)>0
        assert 0<=z.verify(dr,rng)<len(p0)
    return dict(k=k,n=len(d),bits=bits,p=p0,q=q0,orders=count,partitions=len(parts),optimal=str(opt),hit=str(hits),
                bound=str(z.guarantee),missing=str(z.missing),refinements=z.refinements)

def main():
    rng=Random(513)
    rows=[]
    for n in range(2,7):
        for k in range(1,n+1):
            for rep in range(6):
                p=[rng.randint(1,40) for _ in range(n)]
                q=[rng.randint(1,40) for _ in range(n)]
                if rep==0:p=q=[1]*n
                if rep==1:q=[7**i for i in range(n)]
                if rep==2:p[0]=0
                if rep==3:p.append(11);q.append(0)
                if rep==4:q[0]=10**35
                rows.append(check(p,q,k,[3,4,16,6,2,24][rep],rng))
        print(n,len(rows),flush=True)
    summary=dict(cases=len(rows),orders=sum(r['orders'] for r in rows),partitions=sum(r['partitions'] for r in rows),
                 refinements=sum(r['refinements'] for r in rows),runtime_draws=len(rows)*28)
    assert summary['refinements']>0
    print(summary)
    Path('certified-results.json').write_text(json.dumps(dict(summary=summary,rows=rows),indent=2)+'\n')
if __name__=='__main__':main()
