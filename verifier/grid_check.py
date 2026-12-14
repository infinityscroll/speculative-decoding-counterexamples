"""Independent exact checks of grid.lower on finite integer weights, using the standard library."""
from collections import defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction as F
from itertools import permutations
from pathlib import Path
import hashlib
import json
from random import Random
from grid import lower, _clock, _step, _schedule

ROOT=Path(__file__).resolve().parent

def all_exact(q):
    # Forward probabilities on unordered sets of already observed labels.
    # The index of their largest element is the increment under test.
    n=len(q)
    states={0:F(1)}
    exact={}
    for k in range(1,n+1):
        after=defaultdict(F)
        for mask,w in states.items():
            choices=[j for j in range(n) if not (mask>>j)&1]
            remaining=sum(q[j] for j in choices)
            for j in choices:
                after[mask|(1<<j)]+=w*F(q[j],remaining)
        inc=[F(0)]*n
        for mask,w in after.items():inc[mask.bit_length()-1]+=w
        assert sum(inc)==1
        exact[k]=inc
        states=after
    return exact

def ordered(q,k):
    p=[F(0)]*len(q)
    for ids in permutations(range(len(q)),k):
        remaining=sum(q); w=F(1)
        for i in ids:
            w*=F(q[i],remaining);remaining-=q[i]
        p[max(ids)]+=w
    return p

def cases():
    rng=Random(809821)
    for n in range(1,11):
        yield 'equal',[1]*n,(0,15)
        yield 'positive',[rng.randint(1,97) for _ in range(n)],(5,21)
    for q in ([10**250,1,2,1,3,4,10,7,3,5],
              [1,10**140,2,10**120,3,10**90,4],
              [10**150,10**150+1,10**150-1,1,2,3],
              [1,1,1,1,1,10**600],
              [2**250,2**49,2**90,1,12,13,14,2**16]):
        yield 'skew',q,(9,28)
    yield 'precision',[3,1,5,4,1],(48,83)

def clocks():
    # Independent endpoint spot checks. The integer certificate itself never calls Decimal.
    rng=Random(39465);n=0
    with localcontext() as ctx:
        ctx.prec=250
        for w in (8,12,24,56,82,117,151):
            D=1<<w
            tests=[0,1,2,D-1,D,D+1,w*D-1,w*D,w*D+1,2*w*D]+[rng.randrange(w*D) for _ in range(60)]
            for z in tests:
                a,v,c=_clock(z,w)
                assert min(a,v,c)>=0
                for u in (z,z+1):
                    x=Decimal(u)/D
                    e=(-x).exp()
                    assert Decimal(a)/D<=e and Decimal(v)/D<=1-e and Decimal(c)/D<=x*e,(w,z,u,a,v,c)
                    n+=1
        for d in (1,2,3,5,7,13,109):
            for b in (0,1,11,36,80):
                w=b+40
                assert Decimal(_step(d,b,w))/(1<<w)<=(1+Decimal(1)/d).ln()*(1-Decimal(1)/(1<<(b+5)))
    return n

def main():
    endpoint_count=clocks()
    records=[];checked_ordered=0
    for name,q,bits in cases():
        truth=all_exact(q)
        for k,masses in truth.items():
            if len(q)<=6:
                assert masses==ordered(q,k)
                checked_ordered+=1
            for b in bits:
                inc,D=lower(q,k,b)
                assert D>0 and D&(D-1)==0 and all(type(a)==int for a in inc)
                assert len(inc)==len(q) and inc[:k-1]==[0]*(k-1)
                errors=[t-F(x,D) for t,x in zip(masses,inc)]
                assert min(inc)>=0 and min(errors)>=0,(q,k,b,min(errors))
                missing=D-sum(inc)
                assert sum(errors)==F(missing,D)<=F(1,1<<b)
                if name=='precision' or (name=='skew' and k==2):
                    assert lower([u*10001 for u in q],k,b)==(inc,D)
                nodes=0
                if k not in (1,len(q)):
                    _,lo,hi=_schedule(k,b)
                    nodes=hi-lo+1
                records.append(dict(case=name,n=len(q),k=k,bits=b,denominator_bits=D.bit_length()-1,
                                    nodes=nodes,unclaimed=str(F(missing,D)),fraction_of_budget=float(F(missing<<b,D))))
    invalid=0
    for args in [([],1,1),([1,0,2],2,1),([-1,2],1,0),([1,2],3,0),([1,2],0,3),([1,2],1,-1),([1,.5],1,2),([1,2],True,4)]:
        try:lower(*args)
        except (ValueError,TypeError):invalid+=1
    assert invalid==8
    summary=dict(cases=len(records),increment_comparisons=sum(r['n'] for r in records),
                 secondary_ordered_checks=checked_ordered,exponential_endpoint_checks=endpoint_count,
                 invalid_rejected=invalid,largest_grid=max(r['nodes'] for r in records),
                 max_fraction_of_budget=max(r['fraction_of_budget'] for r in records),
                 grid_sha256=hashlib.sha256((ROOT/'grid.py').read_bytes()).hexdigest())
    print(summary)
    (ROOT/'grid.json').write_text(json.dumps(dict(summary=summary,records=records),indent=2)+'\n')
if __name__=='__main__':main()
