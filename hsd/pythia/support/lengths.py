"""Independent two-level length laws with positive target mass outside support."""
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from exact_lengths import F, ONE, ZERO, normalized, minus, remove, hsd_second, ss_hits, brackets


def attempts(p,q):
    assert len(p)==len(q)==6 and q[-1]==0 and p[-1]>0
    for i,weight in enumerate(q[:-1]):
        keep=min(ONE,p[i]/weight)
        yield i,weight,keep
        if keep<ONE:
            t,v=normalized(minus(p,q)),remove(q,i)
            for j,mass in enumerate(v):
                if mass:
                    yield j,(weight-p[i])*mass,min(ONE,t[j]/mass)


def lengths(row):
    nodes={tuple(n['path']):(normalized(n['p']),normalized(n['q']))
           for n in row['nodes'] if len(n['path'])<2}
    p,q=nodes[()]
    first=rr=hsd=ZERO
    for j,mass,r in attempts(p,q):
        a,b=nodes[j,]
        first+=mass*r
        rr+=mass*r*sum(w*keep for _,w,keep in attempts(a,b))
        hsd+=mass*hsd_second(r,a,b)
    # Restrict to the five draft labels without renormalizing the target.
    ss=ss_hits(p[:-1],q[:-1])
    both=sum(w*sum(ss_hits(nodes[j,][0][:-1],nodes[j,][1][:-1])) for j,w in enumerate(ss))
    return {'rrsw':(1-first,first-rr,rr),'hsd':(1-first,first-hsd,hsd),
            'ss':(1-sum(ss),sum(ss)-both,both)}


def main():
    if not __debug__:raise RuntimeError('Enable assertions')
    raw=(HERE/'scores.json').read_bytes()
    rows=json.loads(raw)['rows']
    assert len(rows)==43
    values={k:[] for k in ('rrsw','hsd','ss')}
    record=[]
    for row in rows:
        laws=lengths(row)
        for name,law in laws.items():
            assert min(law)>=0 and sum(law)==1
            values[name].append(sum(t*x for t,x in enumerate(law,1)))
        record.append(dict(row=row['row'],**{k:[brackets(x) for x in law] for k,law in laws.items()}))
    gains=[a-b for a,b in zip(values['ss'],values['hsd'])]
    means={k:sum(v)/len(v) for k,v in values.items()}
    print(json.dumps(dict(scores_sha256=hashlib.sha256(raw).hexdigest(),scale=10**15,
                          mean_tokens={k:brackets(v) for k,v in means.items()},
                          relative_gain=brackets(means['ss']/means['hsd']-1),
                          min_gain=brackets(min(gains)),max_gain=brackets(max(gains)),
                          wins=sum(g>0 for g in gains),ties=gains.count(ZERO),
                          losses=sum(g<0 for g in gains),cases=record),indent=2))


if __name__=='__main__':
    main()
