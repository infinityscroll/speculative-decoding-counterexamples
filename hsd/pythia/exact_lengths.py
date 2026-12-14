"""Independent exact length calculation at depth two with two successive children.

Uses only the Python standard library. No HSD code, model calls, tree enumeration,
or floating-point probability arithmetic after reading the stored binary64 laws.
"""
from fractions import Fraction as F
from itertools import accumulate
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
ZERO, ONE = F(0), F(1)


def normalized(v):
    vals=list(map(F,v))
    total=sum(vals)
    assert min(vals)>=0 and total>0
    return tuple(x/total for x in vals)


def minus(p,q):
    return tuple(max(ZERO,a-b) for a,b in zip(p,q))


def remove(q,i):
    return normalized([ZERO if j==i else a for j,a in enumerate(q)])


def overlap(p,q):
    return sum(min(x,y) for x,y in zip(p,q))


def ss_hits(p,q):
    # CDF of the largest rank among the two siblings. Classify by first draw,
    # then condition the second draw to lie in the prefix except that token.
    ids=sorted(range(len(q)),key=lambda i:p[i]/q[i])
    G=[ZERO]
    P=[ZERO]
    for end in range(1,len(ids)+1):
        S=ids[:end]
        total=sum(q[i] for i in S)
        G.append(sum(q[i]*(total-q[i])/(1-q[i]) for i in S))
        P.append(sum(p[i] for i in S))
    running=list(accumulate([g-x for g,x in zip(G,P)],max))
    A=[x+d for x,d in zip(P,running)]
    B=[a-min(x-y for x,y in zip(A[i:],G[i:])) for i,a in enumerate(A)]
    accepted=[ZERO]*len(p)
    for rank,j in enumerate(ids):
        accepted[j]=min(p[j],B[rank+1]-B[rank])
    assert min(accepted)>=0 and sum(accepted)==1-running[-1]
    return accepted


def root_attempts(p,q):
    # Yield (candidate, probability of reaching it, acceptance given reached).
    # Tree HSD and RRSw have equal first-edge probabilities after averaging
    # over the complete second level. They may differ on the second edge.
    residual=minus(p,q)
    for i,weight in enumerate(q):
        keep=min(ONE,p[i]/weight)
        yield i,weight,keep
        if keep<ONE:
            t,v=normalized(residual),remove(q,i)
            for j,mass in enumerate(v):
                if mass:
                    yield j,(weight-p[i])*mass,min(ONE,t[j]/mass)


def hsd_second(r,p,q):
    # Conditional on the current root attempt and its proposed label,
    # success at the child can occur directly or after one child rejection.
    capped=tuple(r*x for x in p)
    surplus=minus(capped,q)
    need=minus(q,capped)
    S=sum(surplus)
    assert sum(need)==S+1-r
    direct=overlap(capped,q)
    if not S:return direct
    backoff=S/sum(need)
    t=normalized(surplus)
    recovered=sum(x*backoff*overlap(t,remove(q,i))
                  for i,x in enumerate(need) if x)
    assert ZERO<=direct+recovered<=r
    # Full output measure across this child attempt, including misses.
    assert all(min(a,b)+backoff*sum(need)*v==a for a,b,v in zip(capped,q,t))
    return direct+recovered


def length_laws(row):
    nodes={tuple(n['path']):(normalized(n['p']),normalized(n['q']))
           for n in row['nodes'] if len(n['path'])<2}
    p,q=nodes[()]
    first=rr=hsd=ZERO
    for j,mass,r in root_attempts(p,q):
        a,b=nodes[j,]
        first+=mass*r
        rr+=mass*r*sum(w*keep for _,w,keep in root_attempts(a,b))
        hsd+=mass*hsd_second(r,a,b)
    ss=ss_hits(p,q)
    both=sum(w*sum(ss_hits(*nodes[j,])) for j,w in enumerate(ss))
    return {'rrsw':(1-first,first-rr,rr),'hsd':(1-first,first-hsd,hsd),
            'ss':(1-sum(ss),sum(ss)-both,both)}


def brackets(x):
    scale=10**15
    return [int(x*scale//1),int(-(-x*scale//1))]


def main():
    if not __debug__:raise RuntimeError('Enable assertions')
    raw=(HERE/'scores.json').read_bytes()
    target=json.loads((HERE/'result.json').read_text())
    assert hashlib.sha256(raw).hexdigest()==target['scores_sha256']
    rows=json.loads(raw)['rows']
    assert len(rows)==43
    values={k:[] for k in ('rrsw','hsd','ss')}
    largest=ZERO
    for row,measured in zip(rows,target['cases'],strict=True):
        assert row['row']==measured['row']
        for name,law in length_laws(row).items():
            assert min(law)>=0 and sum(law)==1
            mean=sum(t*x for t,x in enumerate(law,1))
            values[name].append(mean)
            diff=[abs(x-F(y)) for x,y in zip(law,measured[name]['length_probs'],strict=True)]
            largest=max(largest,*diff,abs(mean-F(measured[name]['tokens'])))
    assert largest<F(1,10**10)
    gains=[a-b for a,b in zip(values['ss'],values['hsd'])]
    means={k:sum(v)/len(v) for k,v in values.items()}
    for k,x in means.items():
        assert abs(F(target['summary'][k]['mean_tokens'])-x)<F(1,10**10)
    print(json.dumps(dict(scale=10**15,mean_tokens={k:brackets(v) for k,v in means.items()},
                          relative_gain=brackets(means['ss']/means['hsd']-1),
                          min_gain=brackets(min(gains)),max_gain=brackets(max(gains)),
                          wins=sum(g>0 for g in gains),ties=gains.count(ZERO),
                          losses=sum(g<0 for g in gains),largest_discrepancy=brackets(largest)),indent=2))


if __name__=='__main__':
    main()
