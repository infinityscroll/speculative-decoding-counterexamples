"""Exercise the browser solver in a classic script and CommonJS, then check it by rational max flow."""
from collections import defaultdict,deque
from fractions import Fraction as F
from itertools import combinations,permutations
from math import prod,isclose
from pathlib import Path
from random import Random
import json,subprocess

JS=Path(__file__).resolve().parent/'docs'/'solver.js'
def masses(q,k,law):
    # SS uses a forward recurrence on sets with no ordered tuples.
    by_size={0:F(1)}
    for d in range(1,k+1):
        new={}
        for ids in combinations(range(4),d):
            mask=sum(1<<i for i in ids)
            if law=='ss':
                rest=sum(q[i] for i in range(4) if i not in ids)
                new[mask]=sum(by_size[mask^(1<<i)]*F(q[i],q[i]+rest) for i in ids)
            else:
                new[mask]=F(prod(q[i] for i in ids))
        by_size=new
    total=sum(by_size.values())
    return {mask:x/total for mask,x in by_size.items()}

def optimum(p,sets):
    # Bipartite network. Supply nodes are proposal sets. A hit can route mass
    # only from a set to a token in it. Its demand capacity is the target mass.
    graph=defaultdict(set)
    residual=defaultdict(F)
    def edge(u,v,w):
        graph[u].add(v);graph[v].add(u)
        residual[u,v]=w
    src,sink=20,21
    for mask,mass in sets.items():
        edge(src,mask,mass)
        for i in range(4):
            if mask&(1<<i):edge(mask,16+i,F(1))
    for i,w in enumerate(p):edge(16+i,sink,F(w,sum(p)))
    value=F(0)
    while True:
        todo=deque([src]);back={src:None}
        while todo and sink not in back:
            u=todo.popleft()
            for v in sorted(graph[u]):
                if v not in back and residual[u,v]>0:
                    todo.append(v);back[v]=u
        if sink not in back:return value
        path=[];v=sink
        while v!=src:
            path.append((back[v],v));v=back[v]
        amt=min(residual[a] for a in path)
        value+=amt
        for a,b in path:residual[a,b]-=amt;residual[b,a]+=amt

def recursive_hits(p,q,k):
    # Condition on the entire ordered draft tuple. Compute the verifier's
    # full output distribution for that tuple by conditioning on its first
    # coin, then mix the kernels. This avoids the JS all-rejected recurrence.
    target=tuple(F(x,sum(p)) for x in p)
    def kernel(path,t,v):
        if not path:return t
        i=path[0]
        proposal=tuple(F(x,sum(v)) for x in v)
        keep=min(F(1),t[i]/proposal[i])
        if keep==1:return tuple(F(j==i) for j in range(4))
        excess=[max(F(0),a-b) for a,b in zip(t,proposal)]
        tail=kernel(path[1:],tuple(x/sum(excess) for x in excess),
                    tuple(0 if j==i else w for j,w in enumerate(v)))
        return tuple(keep*(j==i)+(1-keep)*x for j,x in enumerate(tail))
    output=[F(0)]*4
    hit=F(0)
    for path in permutations(range(4),k):
        probability=F(1)
        left=sum(q)
        for i in path:
            probability*=F(q[i],left)
            left-=q[i]
        law=kernel(path,target,q)
        assert min(law)>=0 and sum(law)==1
        for i,x in enumerate(law):
            output[i]+=probability*x
            if i in path:hit+=probability*x
    assert tuple(output)==target,(p,q,k,output)
    return hit

def check_value(v,x):
    assert v['fraction']==f'{x.numerator}/{x.denominator}',(v,x)
    assert isclose(v['rate'],float(x),rel_tol=5e-16,abs_tol=1e-18)

def check(pair,result):
    p,q,k=pair
    hit=recursive_hits(p,q,k)
    check_value(result['rrs'],hit)
    for law in ('ss','cps'):
        v=result[law]
        sets=masses(q,k,law)
        assert [t['mask'] for t in v['sets']]==sorted(sets)
        for t in v['sets']:check_value(t,sets[t['mask']])
        score=optimum(p,sets)
        check_value(v,score)
        if law=='ss':assert hit<=score
        else:assert result['rrs']['aboveCps'] is (hit>score)
        if k==1:assert hit==score
        # Check every bound, the displayed bottleneck and the tie convention.
        tight=[]
        for h in range(16):
            a=sum((w for s,w in sets.items() if s&h==s),F())
            b=F(sum(x for i,x in enumerate(p) if h&(1<<i)),sum(p))
            assert 1-(a-b)>=score
            if 1-(a-b)==score and h!=15:tight.append(h)
            if h==v['cut']:
                check_value(v['targetMass'],b)
                check_value(v['proposalMass'],a)
                check_value(v['deficit'],a-b)
        assert v['cut']==min(tight,key=lambda h:(-h.bit_count(),h))

def main():
    rng=Random(90375)
    cases=[([57,1,1,1],[3,1,1,1],3),([5,5,5,9],[5,5,5,1],3),
           ([9,5,5,5],[1,5,5,5],3)]
    cases.append(([1,1,1,1],[1,2,3,4],2))
    for k in (1,2,3):
        cases.extend([([1]*4,[1]*4,k),([1]*4,[99,1,1,1],k),
                      ([99,1,1,1],[1,99,99,99],k),([3,1,2,1],[6,2,4,2],k)])
        for _ in range(40):
            cases.append(([rng.randint(1,99) for _ in range(4)],
                          [rng.randint(1,99) for _ in range(4)],k))
    driver=r"""
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const filename=process.argv[1],solve=require(filename),world={};
assert.equal(solve,solve.solve);
vm.runInNewContext(fs.readFileSync(filename,'utf8'),world);
const valid=[1,1,1,1];
for (let bad of [[],[1,0,3,4],[1,100,3,4],[1,2,3.1,4],[1,2,NaN,4],['1',2,3,4],new Array(4),null]) {
  assert.throws(()=>solve(bad,valid,2));
  assert.throws(()=>solve(valid,bad,2));
}
for (let k of [0,4,2.5,NaN,'2']) assert.throws(()=>solve(valid,valid,k));
const cases=JSON.parse(fs.readFileSync(0,'utf8'));
const out=cases.map(([p,q,k])=>{
  Object.freeze(p);Object.freeze(q);
  const result=solve(p,q,k);
  assert.equal(JSON.stringify(world.solve(p,q,k)),JSON.stringify(result));
  return result;
});
process.stdout.write(JSON.stringify(out));
"""
    run=subprocess.run(['node','-e',driver,str(JS)],input=json.dumps(cases),text=True,capture_output=True)
    if run.returncode:raise RuntimeError(run.stderr)
    answers=json.loads(run.stdout)
    assert len(answers)==len(cases)
    assert [answers[0][x]['fraction'] for x in ('ss','cps')]==['1/1','19/20']
    assert answers[0]['rrs']==dict(fraction='191/200',rate=0.955,aboveCps=True)
    assert answers[0]['ss']['cut']==answers[0]['cps']['cut']==14
    for r in answers[1:3]:assert [r[x]['fraction'] for x in ('ss','cps')]==['161/176','1/1']
    for args,r in zip(cases,answers):check(args,r)
    print(f'Passed {len(cases)} pairs across both JS entry points, {len(cases)} RRS rates and marginals, {2*len(cases)} exact flow optima, {32*len(cases)} subset checks and 21 invalid inputs.')
if __name__=='__main__':main()
