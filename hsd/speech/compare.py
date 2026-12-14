"""Same-tree CPU comparison using the upstream HSD algorithms on actual speech posteriors."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
EOS = 50256
METHODS = ('rrsw','hsd','grouped')
METRICS = ('edges','tokens','first','second','terminal')
DIGESTS = {
    "verify_alg3_exact.py": "ca6d348e1592ca17495e17fe0b85b183aafe5f7f838ee41fef2bc2286090c9a2",
    "verify_hsd_exact.py": "b976a2f3ede8ff2d4c241da6f58cd084fb1609057a8fcaf55c822b751dacfc91",
    "verify_sampled_tree_wor.py": "6f676412e60792a0f0265ae7a1c3a3870e8ddccd8657a8273eaf84a21cb5e51c"
}


def load(hsd, grouped):
    for name, sha in DIGESTS.items():
        if hashlib.sha256((hsd/name).read_bytes()).hexdigest()!=sha:
            raise ValueError('HSD file mismatch: '+name)
    sys.path[:0]=[str(hsd.resolve()), str(grouped.resolve())]
    import verify_sampled_tree_wor as h
    from fast import verify
    return h,verify


class Env:
    def __init__(self, probs):
        self.probs = probs
        self.terminal = np.zeros(len(probs[()][0]))
        self.terminal[0] = 1

    def pq(self, ctx):
        if ctx in self.probs:
            return self.probs[ctx]
        # No new proposal at a leaf. The bonus token's identity is integrated out.
        assert len(ctx) == 2 or ctx[-1] == EOS
        return self.terminal, self.terminal


def collect(out, seq, dist, prob):
    # Replace only the final enumeration over bonus token IDs (sum of probabilities = 1).
    assert prob >= 0 and abs(dist.sum()-1)<1e-9
    out[seq] = out.get(seq,0.) + prob


def integrated(method, env, tree, eos=EOS):
    support = method(env, tree)
    assert abs(sum(support.values())-1.)<1e-9
    first=second=terminal=0.
    for seq,mass in support.items():
        if seq:
            first += mass
            if seq[-1] == eos:
                terminal += mass
        if len(seq)>1:
            second += mass
    return [first+second,1+first+second-terminal,first,second,terminal]


def baseline_self_test(h):
    # Compare direct enumeration over all output tokens against collect on fixed tiny trees.
    tests = 0
    for seed in range(6):
        env = h.Env(5,seed,0.5,0.5,0.,.25)
        for _ in range(2):
            tree = {(): (1,2,3),(1,):(3,2,0),(2,):(4,1,0)}
            if _:
                tree[(3,)]=(0,1,4)
            for fn in (h.rrsw_tree,h.hsd_tree_wor):
                full = fn(env,tree)
                d=defaultdict(float)
                for seq,pr in full.items():
                    d[seq[:-1]]+=pr
                with patch.object(h,'_emit',collect):
                    compact=fn(env,tree)
                assert sum(abs(d[k]-compact.get(k,0)) for k in set(d)|set(compact))<1e-10
                tests+=1
    return tests


def grouped_estimates(verify, env, trees, seed, reps):
    """One batched call for each actual history. Reuse is only across repeated offline draws."""
    paths = defaultdict(list)
    for j,tree in enumerate(trees):
        for ctx,kids in tree.items():
            paths[ctx].append((j,kids))
    rng=np.random.default_rng(seed)
    hits={}
    for ctx,orders in paths.items():
        p,q=env.pq(ctx)
        ids=np.repeat([seq for _,seq in orders],reps,axis=0)
        value, tokens = verify(p,q,ids,64,256,int(rng.integers(2**63)))
        assert 0<=value<=1+1e-9 and np.all(p[tokens]>0)
        for (j,kids), draws in zip(orders,tokens.reshape(-1,reps),strict=True):
            hits[j,ctx] = {t:float(np.mean(draws==t)) for t in kids}
    out=[]
    for j,tree in enumerate(trees):
        root=hits[j,()]
        first=sum(root.values())
        second=0.
        terminal=root.get(EOS,0.)
        for tok,p in root.items():
            if tok!=EOS:
                child=hits[j,(tok,)]
                second+=p*sum(child.values())
                terminal+=p*child.get(EOS,0.)
        out.append([first+second,1+first+second-terminal,first,second,terminal])
    return out


def prepare(path):
    with np.load(path,allow_pickle=False) as data:
        meta=json.loads(str(data['meta']))
        raw=data['logits']
    assert hashlib.sha256(raw.tobytes()).hexdigest()==meta['sha256']
    v=raw.astype(np.float64)
    v=np.exp((v-v.max(axis=-1,keepdims=True))/0.7)
    v/=v.sum(axis=-1,keepdims=True)
    contexts=[()]+[(i,) for i in meta['children']]
    assert len(contexts)==len(v) and raw.shape[1:]==(2,51864)
    probs={key:tuple(row)for key,row in zip(contexts,v)}
    trees=[]
    for top,children in meta['trees']:
        tree={():tuple(top)}
        for token,kids in zip(top,children,strict=True):
            if token==EOS:
                assert not kids
                continue
            tree[token,]=tuple(kids)
        for ctx,kids in tree.items():
            assert len(kids)==len(set(kids))==3 and all(probs[ctx][1][i]>0 for i in kids)
        trees.append(tree)
    assert len(trees)==32
    return meta,Env(probs),trees


def score(h,verify,path,seed,reps):
    meta,env,trees=prepare(path)
    with patch.object(h,'_emit',collect):
        rrs=[integrated(h.rrsw_tree,env,t) for t in trees]
        hsd=[integrated(h.hsd_tree_wor,env,t) for t in trees]
    grouped=grouped_estimates(verify,env,trees,seed,reps)
    for values in (rrs,hsd,grouped):
        for e,n,a,b,c in values:
            assert -1e-9<=b<=a+1e-9<=1+2e-9 and abs(n-e-1+c)<1e-9
    return {**meta,'reps':reps,'seed':seed,'metrics':METRICS,'rrsw':rrs,'hsd':hsd,'grouped':grouped}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--hsd',required=True,type=Path,help='Pinned upstream tree-hsd directory')
    p.add_argument('--grouped',type=Path,default=HERE.parents[1]/'grouped')
    p.add_argument('--data',type=Path,required=True)
    p.add_argument('--reps',type=int,default=32)
    p.add_argument('--limit',type=int,default=33)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--wait',action='store_true')
    args=p.parse_args()
    h,verify=load(args.hsd,args.grouped)
    print('validated final-token marginalization',baseline_self_test(h),flush=True)
    inputs=json.loads((HERE/'inputs.json').read_text())['inputs']
    start=time.perf_counter()
    with args.out.open('w') as f:
        for j,item in enumerate(inputs[:args.limit]):
            for offset in (0,3):
                path=args.data/(item['id']+'-'+str(offset)+'.npz')
                while True:
                    run=json.loads((args.data/'run.json').read_text())
                    entry=next((v for v in run['entries'] if v['id']==item['id'] and v['offset']==offset),None)
                    if entry:break
                    if not args.wait or time.perf_counter()-start>900:raise FileNotFoundError(path)
                    time.sleep(1.)
                if 'skipped' in entry:continue
                x=score(h,verify,path,[173723,j,offset],args.reps)
                assert x['audio_hash']==item['sha256'] and x['id']==item['id'] and len(x['prefix'])==offset
                print(json.dumps(x,separators=(',',':')),file=f,flush=True)
                print(j,item['id'],offset,*(round(float(np.mean(np.array(x[k])[:,0])),4)for k in METHODS),
                      round(time.perf_counter()-start,1),flush=True)


if __name__=='__main__':
    main()
