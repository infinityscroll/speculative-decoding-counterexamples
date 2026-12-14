"""Exhaust all draft orders, partition branches and output marginals on small cases."""
import json,itertools,random
from fractions import Fraction as F
from collections import defaultdict,deque
from exact import Plan,flat,norm,one,zero,coin

def flow(p,sets):
    n=len(p);source=-1;target=-2
    cap=defaultdict(F);adj=defaultdict(set)
    def add(x,y,v):
        cap[x,y]+=v;adj[x].add(y);adj[y].add(x)
    for i,x in enumerate(p):add(i,target,x)
    for j,(s,v) in enumerate(sets.items(),n):
        add(source,j,v)
        for x in s:add(j,x,1)
    total=F()
    while True:
        seen={source:None};queue=deque([source])
        while queue and target not in seen:
            node=queue.popleft()
            for x in adj[node]:
                if x not in seen and cap[node,x]>0:
                    seen[x]=node;queue.append(x)
        if target not in seen:return total
        x=target;delta=F(1)
        while x!=source:
            u=seen[x];delta=min(delta,cap[u,x]);x=u
        x=target
        while x!=source:
            u=seen[x];cap[u,x]-=delta;cap[x,u]+=delta;x=u
        total+=delta

def test(P,Q,k):
    n=len(P);plan=Plan(P,Q,k)
    p=plan.p;q=plan.q;b=plan.b
    blocks=plan.block_probabilities()
    probs=defaultdict(F);selected=[F(0)]*n;output=[F(0)]*n
    hit=zero
    switch=zero
    # Use the observed conditional law for every possible maximum, before
    # integrating out the ordered draws. Compute both rejection and fallback.
    bytop={i:[(a,t,c) for (a,t),c in blocks.items() if a<=i<t] for i in range(n)}
    for items in bytop.values():assert sum(c for a,t,c in items)==1
    for ids in itertools.permutations(range(n),k):
        mass=one;left=one
        for v in ids: mass*=q[v]/left; left-=q[v]
        probs[frozenset(ids)]+=mass
        weights=defaultdict(F)
        for h,t,c in bytop[max(ids)]:
            opts=flat(q,ids,h,t)
            assert set(opts)<=set(ids)
            for v,w in opts.items():weights[v]+=c*w
            if len(opts)>1:switch+=mass*c*(1-next(iter(opts.values())))
        assert sum(weights.values())==one
        unused=zero
        for v,w in weights.items():
            if not w:continue
            selected[v]+=mass*w
            a=mass*w*min(one,p[v]/b[v])
            output[v]+=a;hit+=a
            unused+=mass*w-a
        if unused:
            assert all(not plan.residual[v] for v in ids)
            for i,gap in enumerate(plan.residual):output[i]+=unused*gap/plan.loss
    assert sum(probs.values())==1 and selected==list(b) and output==list(p), (P,Q,k,b,selected,p,output,blocks)
    best=flow(p,probs)
    assert hit==best==one-plan.loss
    return dict(n=n,k=k,p=P,q=Q,alpha=str(best),orders=sum(1 for _ in itertools.permutations(range(n),k)),
       blocks=len(blocks),swap=str(switch))
def main():
    rng=random.Random(5241)
    rows=[]
    for n in range(2,8):
        cases=[([1]*n,[1]*n),([0]*(n-1)+[1],[10**i for i in range(n)]),
               (list(range(1,n+1)),list(range(n,0,-1)))]
        for _ in range(6 if n<7 else 2):
            cases.append(([rng.randrange(0,29) for i in range(n)],[rng.randrange(1,20) for i in range(n)]))
        for k in range(1,n+1):
            for P,Q in cases:rows.append(test(P,Q,k))
        print(n,len(rows),flush=True)
    out=dict(cases=len(rows),orders=sum(r['orders'] for r in rows),ks=sorted(set(r['k'] for r in rows)),
         positive_loss=sum(F(r['alpha'])<1 for r in rows),switch_cases=sum(F(r['swap'])>0 for r in rows))
    print(out)
    with open('exact-results.json','w') as f:json.dump(dict(summary=out,rows=rows),f,indent=2)
if __name__=='__main__':main()
