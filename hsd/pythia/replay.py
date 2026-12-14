"""Enumerate the public HSD tree fixture on saved history-dependent predictions."""
from pathlib import Path
from statistics import mean
from collections import defaultdict
import argparse
import hashlib
import json
import os
import sys

for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'

import numpy as np

HERE = Path(__file__).resolve().parent
DIGESTS = {
    'verify_alg3_exact.py':'ca6d348e1592ca17495e17fe0b85b183aafe5f7f838ee41fef2bc2286090c9a2',
    'verify_hsd_exact.py':'b976a2f3ede8ff2d4c241da6f58cd084fb1609057a8fcaf55c822b751dacfc91',
    'verify_sampled_tree_wor.py':'e1566abcbb238cc05da0708c928779c952f30ba0e6017982f8ec6b492895b34c',
    'verify_ss_exact.py':'564b0ad46df2ca5f180f499e13603d3028f7b83a7809c02c44ef930e2fad369f',
    'ss_reference.py':'c565159a3fff847694eeae375dda5cc1b2416c059e23d612a66ecaff1b9532b2',
    'test_ss_exact.py':'d88b9a5ca5ca8adc295a645c2a4d9a7e74a60b56deb9690f01144ece26688597'
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_hsd(repo):
    folder=repo.resolve()/'tree-hsd'
    for name,expected in DIGESTS.items():
        if digest(folder/name)!=expected:
            raise ValueError(f'Expected the pinned HSD checkout with comparator patch applied: {name}')
    sys.path.insert(0,str(folder))
    import test_ss_exact
    return test_ss_exact


class Env:
    V = 5
    def __init__(self,row):
        self.laws={}
        for node in row['nodes']:
            path=tuple(node['path'])
            assert len(path)<=2 and all(0<=i<5 for i in path) and path not in self.laws
            assert len(set(node['ids']))==5 and all(0<=i<50277 for i in node['ids'])
            p,q = (np.asarray(node[key],dtype=np.float64) for key in ('p','q'))
            for law in p,q:
                assert law.shape==(5,) and np.min(law)>0 and abs(np.sum(law)-1)<1e-14
            self.laws[path]=p,q
        assert len(self.laws)==31

    def pq(self,path):
        return self.laws[path]


def completed(env, law):
    # Append target draws to any output shorter than three tokens. No second
    # draft tree is sampled, so the step's cost and length remain unchanged.
    full=defaultdict(float)
    def extend(seq,w):
        if len(seq)==3:
            full[seq]+=w
            return
        for token,p in enumerate(env.pq(seq)[0]):
            extend(seq+(token,),w*p)
    for seq,prob in law.items():
        assert 1<=len(seq)<=3
        extend(seq,prob)
    return full


def case(upstream,row):
    h=upstream.h
    env=Env(row)
    for path,(p,q) in env.laws.items():
        if len(path)<2:
            upstream.check_node(tuple(p.tolist()),tuple(q.tolist()))
    target=h.target_joint(env,(),3)
    assert len(target)==125 and abs(sum(target.values())-1)<1e-12
    trees=h.trees(env,2,2,2)
    assert len(trees)==8000 and abs(sum(w for tree,w in trees)-1)<1e-11
    result={'row':row['row']}
    for method,verify in upstream.METHODS.items():
        law=defaultdict(float)
        for tree,prob in trees:
            conditional=verify(env,tree)
            assert min(conditional.values())>=0 and abs(sum(conditional.values())-1)<1e-10
            for seq,weight in conditional.items():
                law[seq]+=prob*weight
        tv=float(h.tv(completed(env,law),target))
        assert abs(sum(law.values())-1)<1e-10 and tv<1e-10,(row['row'],method,tv)
        lengths=[float(sum(m for seq,m in law.items() if len(seq)==d)) for d in (1,2,3)]
        result[method]={'tokens':float(h.mean_len(law)),'tv':tv,'length_probs':lengths}
    return result


def summarize(cases,rows):
    out={'rows':len(rows),'trees':8000*len(rows),'node_checks':6*len(rows)}
    for model in ('p','q'):
        key=model+'_kept'
        out[key]={'root_mean':mean(r['nodes'][0][key] for r in rows),
                  'all_mean':mean(n[key] for r in rows for n in r['nodes'])}
    for method in ('rrsw','hsd','ss'):
        out[method]={'mean_tokens':mean(r[method]['tokens'] for r in cases),
                     'max_tv':max(r[method]['tv'] for r in cases)}
    diffs=[r['ss']['tokens']-r['hsd']['tokens'] for r in cases]
    out['ss_minus_hsd']={'mean':mean(diffs),'min':min(diffs),'max':max(diffs),
                         'relative_gain':mean(diffs)/out['hsd']['mean_tokens'],
                         'wins':sum(x>1e-10 for x in diffs),
                         'ties':sum(abs(x)<=1e-10 for x in diffs),
                         'losses':sum(x < -1e-10 for x in diffs)}
    return out


def main():
    if not __debug__:raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path,help='Patched upstream HSD repository root')
    parser.add_argument('--scores',type=Path,default=HERE/'scores.json')
    parser.add_argument('--save',type=Path,help='Write measured results instead of checking result.json')
    args=parser.parse_args()
    upstream=load_hsd(args.checkout)
    data=json.loads(args.scores.read_text())
    rows=data['rows']
    assert len(rows)==43 and len(set(r['row'] for r in rows))==43
    assert data['temperature']==0.7 and data['support']==5
    cases=[]
    for row in rows:
        measured=case(upstream,row)
        cases.append(measured)
        print(json.dumps(measured),flush=True,file=sys.stderr)
    result={'scores_sha256':digest(args.scores),'summary':summarize(cases,rows),'cases':cases}
    if args.save:
        args.save.write_text(json.dumps(result,indent=2)+'\n')
    else:
        expected=json.loads((HERE/'result.json').read_text())
        assert result['scores_sha256']==expected['scores_sha256']
        for new,old in zip(cases,expected['cases'],strict=True):
            assert old['row']==new['row']
            for name in upstream.METHODS:
                assert abs(old[name]['tokens']-new[name]['tokens'])<1e-9
                assert max(abs(x-y) for x,y in zip(old[name]['length_probs'],new[name]['length_probs'],strict=True))<1e-9
    print(json.dumps(result['summary'],indent=2))


if __name__=='__main__':
    main()
