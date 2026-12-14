"""Cross-check the draft-only-support recurrence by evaluating every ordered tree."""
import argparse
from collections import defaultdict
from fractions import Fraction as F
from functools import lru_cache
from itertools import permutations
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from replay import completed,digest,load_hsd,summarize,np
from lengths import lengths


class Env:
    V=6
    def __init__(self,row):
        self.stop=np.array([0.,0.,0.,0.,0.,1.])
        self.laws={}
        for n in row['nodes']:
            p,q=(np.asarray(n[k],dtype=np.float64) for k in ('p','q'))
            assert p.shape==q.shape==(6,) and q[-1]==0 and min(q[:-1])>0 and min(p)>0
            assert abs(sum(p)-1)<1e-14 and abs(sum(q)-1)<1e-14
            self.laws[tuple(n['path'])]=(p,q)
        assert len(self.laws)==31

    def pq(self,ctx):
        if 5 in ctx:return self.stop,self.stop
        return self.laws[ctx]


def adapter():
    from ss_reference import norm,Plan,fit,increments
    from verify_ss_exact import conditional

    @lru_cache(maxsize=64)
    def prep(p,q):
        p=norm(p)
        q=norm(q)
        supported=q[:-1]
        # Plan gives the order and successive CDF. Fit unnormalized capacities
        # on the supported labels, retaining the missing target probability.
        core=Plan(p[:-1],supported,2)
        B,loss=fit([p[i] for i in core.order],core.G)
        sorted_b=increments(B)
        b=tuple(sorted_b[core.inv[i]] for i in range(5))
        residual=tuple(max(F(0),x-y) for x,y in zip(p,b+(F(0),)))
        assert sum(b)==1 and min(b)>=0 and sum(residual)==loss>0
        return p,supported,b,tuple(x/loss for x in residual)

    @lru_cache(maxsize=256)
    def distribution(p,q,kids):
        p,supported,b,res=prep(p,q)
        # b is a feasible selection law. The unchanged joint sibling callback
        # must therefore always select a proposal. Clip and recover the tail.
        selected=conditional(b,supported,kids)
        assert sum(selected[i] for i in kids)==1
        hit=tuple(w*min(F(1),p[i]/b[i]) if w else F(0) for i,w in enumerate(selected))+(F(0),)
        reject=1-sum(hit)
        out=tuple(x+reject*y for x,y in zip(hit,res))
        assert min(out)>=0 and sum(out)==1
        return out

    def check_node(p,q):
        target,draft=norm(p),norm(q)
        output=[F(0)]*6
        hit=F(0)
        masses={}
        for i,j in permutations(range(5),2):
            w=draft[i]*draft[j]/(1-draft[i])
            masses[i,j]=w
            law=distribution(p,q,(i,j))
            for t,prob in enumerate(law):
                output[t]+=w*prob
            hit+=w*(law[i]+law[j])
        assert tuple(output)==target
        bound=F(1)
        for mask in range(32):
            S={j for j in range(5) if mask & (1<<j)}
            forced=sum(x for (i,j),x in masses.items() if i in S and j in S)
            bound=min(bound,1-forced+sum(target[i] for i in S))
        assert hit==bound

    def ss_tree(env,tree):
        out={}
        def visit(path,prob):
            p,q=env.pq(path)
            kids=tree.get(path,())
            law=distribution(tuple(p.tolist()),tuple(q.tolist()),kids) if kids else p
            for i,x in enumerate(law):
                if not x:continue
                seq=path+(i,)
                if i in kids:
                    visit(seq,prob*float(x))
                else:
                    out[seq]=prob*float(x)
        visit((),1.)
        return out

    return check_node,ss_tree


def main():
    if not __debug__:raise RuntimeError('Enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--save',type=Path)
    args=parser.parse_args()
    h=load_hsd(args.checkout).h
    check_node,ss_tree=adapter()
    methods={'rrsw':h.rrsw_tree,'hsd':h.hsd_tree_wor,'ss':ss_tree}
    raw=HERE/'scores.json'
    exact=json.loads((HERE/'exact.json').read_text())
    assert digest(raw)==exact['scores_sha256']
    rows=json.loads(raw.read_text())['rows']
    assert len(rows)==43
    cases=[]
    largest=F(0)
    for row,entry in zip(rows,exact['cases'],strict=True):
        assert entry['row']==row['row']
        env=Env(row)
        for path,(p,q) in env.laws.items():
            if len(path)<2:check_node(tuple(p.tolist()),tuple(q.tolist()))
        trees=h.trees(env,2,2,2)
        assert len(trees)==8000 and abs(sum(w for tree,w in trees)-1)<1e-11
        target=h.target_joint(env,(),3)
        assert len(target)==156 and abs(sum(target.values())-1)<1e-12
        result={'row':row['row']}
        independent=lengths(row)
        for name,verify in methods.items():
            law=defaultdict(float)
            for tree,w in trees:
                conditional=verify(env,tree)
                assert min(conditional.values())>=0 and abs(sum(conditional.values())-1)<1e-10
                for seq,m in conditional.items():law[seq]+=w*m
            tv=float(h.tv(completed(env,law),target))
            assert tv<1e-10 and abs(sum(law.values())-1)<1e-10
            ratios=[float(sum(m for seq,m in law.items() if len(seq)==d)) for d in (1,2,3)]
            for x,y,(lo,hi) in zip(ratios,independent[name],entry[name],strict=True):
                largest=max(largest,abs(F(x)-y))
                assert lo<=y*exact['scale']<=hi
            result[name]={'tokens':float(h.mean_len(law)),'tv':tv,'length_probs':ratios}
        cases.append(result)
        print(row['row'],flush=True,file=sys.stderr)
    assert largest<F(1,10**10)
    result={'summary':summarize(cases,rows),'max_length_probability_error':float(largest),'cases':cases}
    if args.save:
        args.save.write_text(json.dumps(result,indent=2)+'\n')
    else:
        expected=json.loads((HERE/'result.json').read_text())
        for a,b in zip(cases,expected['cases'],strict=True):
            assert a['row']==b['row']
            for name in methods:
                assert abs(a[name]['tokens']-b[name]['tokens'])<1e-9
    print(json.dumps(result['summary'],indent=2))


if __name__=='__main__':
    main()
