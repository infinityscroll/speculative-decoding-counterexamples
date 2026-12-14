"""Compare rational bounds to exact flow. Exhaust all random decisions on small problems."""
from fractions import Fraction as F
from collections import Counter
from random import Random
from pathlib import Path
import json
import mixed
from check import race_law,flow
from grouped import Plan

class Branch(Exception):pass

def exhaustive(z,ss):
    # Execute the actual Python implementation with a branching coin.
    old=mixed.coin
    def toss(p,stream):
        assert 0<=p<=1
        if p in (0,1):return bool(p)
        choice=next(stream,None)
        if choice is None:raise Branch(p)
        return choice
    mixed.coin=toss
    target=[F(0)]*len(z.p)
    hits=F(0)
    leaves=0
    def run(path,bits,mass):
        nonlocal leaves,hits
        try:
            y=z.verify(path,iter(bits))
        except Branch as e:
            p=e.args[0]
            run(path,bits+(True,),mass*p)
            run(path,bits+(False,),mass*(1-p))
        else:
            target[y]+=mass
            hits+=mass*int(y in path)
            leaves+=1
    try:
        for path,mass in ss.items():run(path,(),mass)
    finally:mixed.coin=old
    assert tuple(target)==z.p
    return hits,leaves

def run():
    rng=Random(20261214)
    count=Counter()
    rows=[]
    for n in range(3,8):
        for k in range(1,min(n,4)+1):
            for rep in range(10):
                p=[rng.randint(1,40) for _ in range(n)]
                q=[rng.randint(1,25) for _ in range(n)]
                if rep==1:p=q=[1]*n
                if rep==2:p[0]=0
                if rep==3:p.append(13);q.append(0)
                if rep==4:q[0]=10**20
                h=[1,0,1,0,2,3,n,0,2,1][rep]
                M=[5,2,8,3,6,11,8,9,3,5][rep]
                z=Plan(p,q,k,h,M)
                ss=race_law(z.q,k,set(range(len(q))))
                ss={a:b for a,b in ss.items() if b}
                best=flow(z.p,ss)
                assert z.value<=best<=z.upper
                count['cases']+=1
                count['orders']+=len(ss)
                count['tight']+=z.value==best
                count['nonzero_loss']+=z.value<best
                if n<=4 and k<=3:
                    hit,leaves=exhaustive(z,ss)
                    assert z.value<=hit<=best
                    count['all_branches']+=1
                    count['leaves']+=leaves
                for j in range(4):assert z.p[z.verify(rng.choice(list(ss)),rng)]>0
                rows.append(dict(p=p,q=q,k=k,h=h,M=M,low=str(z.value),opt=str(best),high=str(z.upper)))
        print(n,count,flush=True)
    Path('audit.json').write_text(json.dumps(dict(counts=count,rows=rows),indent=2)+'\n')
if __name__=='__main__':run()
