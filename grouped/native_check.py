"""Numerical integration of the compiled verifier over all small-case branches."""
import ctypes as c
import json
from itertools import permutations
from pathlib import Path
from random import Random
import numpy as np
from fast import verify
from grouped import Plan
from check import flow,race_law

func=c.CDLL(str(Path('trace.so').resolve())).integrate
i,p=c.c_int,c.c_void_p
func.argtypes=[i,p,p,i,i,p,i,p]
func.restype=i
def test(P,Q,h,m):
    p,q=np.array(P,dtype=float),np.array(Q,dtype=float)
    plan=Plan(P,Q,3,h,m)
    law=race_law(plan.q,3,set(range(len(q))))
    law={o:w for o,w in law.items() if w}
    optimum=float(flow(plan.p,law))
    ids=np.array(list(law),dtype=np.int32)
    weights=np.array(list(law.values()),dtype=float)
    result=np.zeros((len(ids),len(p)))
    cnt=func(len(p),p.ctypes.data,q.ctypes.data,h,m,ids.ctypes.data,len(ids),result.ctypes.data)
    assert cnt>0,(cnt,P,Q,h,m)
    reserve,samples=verify(p,q,ids,h,m,seed=57)
    assert np.isfinite(result).all()
    actual=(weights[:,None]*result).sum(axis=0)
    tv=float(np.abs(p/p.sum()-actual).sum()/2.)
    hit=float((weights*np.take_along_axis(result,ids,axis=1).sum(axis=1)).sum())
    err=float(np.abs(result.sum(axis=1)-1.).max())
    gap=abs(reserve-float(plan.value))
    assert np.all(p[samples]>0) and np.min(result)>=0
    assert max(tv,err,gap,reserve-hit,hit-optimum)<1.e-9,(tv,err,gap,reserve,hit,optimum,P,Q,h,m)
    return dict(orders=len(ids),branches=cnt,tv=tv,row_error=err,reserve_error=gap)
def main():
    rng=Random(570);rows=[]
    for n in range(3,9):
        for rep in range(24):
            p=[rng.randint(0,30) for i in range(n)]
            q=[rng.randint(1,80) for i in range(n)]
            h=rng.randint(0,n);m=rng.choice([1,2,3,5,16,64])
            if rep==0:p=q=[1]*n
            if rep==1:p[1:]=[0]*(n-1);p[0]=1
            if rep==2:p.append(1);q.append(0)
            if rep==3:q[0]=10**9;h=2
            if rep==4:p=q[:]
            if rep==5:h=n
            if rep==6:h=0
            rows.append(test(p,q,h,m))
        print(n,len(rows),flush=True)
    summary=dict(cases=len(rows),**{k:sum(x[k] for x in rows) for k in ['orders','branches']},
                 **{k:max(x[k] for x in rows) for k in ['tv','row_error','reserve_error']})
    print(summary)
    Path('native-check.json').write_text(json.dumps(summary,indent=2)+'\n')
if __name__=='__main__':main()
