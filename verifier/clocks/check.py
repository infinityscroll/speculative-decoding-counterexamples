from pathlib import Path
from flat import experiment
from itertools import product
from random import Random
import json
ROOT=Path(__file__).resolve().parent
def cases():
    # Every labeled assignment to P, B or outside through V=5 under three weight patterns.
    for n in range(1,6):
        for q in [[1]*n,list(range(1,n+1)),[1,13,2,13,3][:n]]:
            for partition in product(range(3),repeat=n):
                if 1 not in partition:continue
                P=[h for h,v in enumerate(partition) if v==0];B=[h for h,v in enumerate(partition) if v==1]
                for k in range(1,len(P)+len(B)+1):
                    yield 'all_partitions',q,P,B,k
    rng=Random(659102)
    for n in (6,7,8,9):
        for a in range(14):
            order=rng.sample(range(n),n)
            h=rng.randint(2,n-1);p=rng.randint(0,h-1)
            q=[rng.randint(1,80) for _ in order]
            k=rng.randint(1,min(h,5))
            yield 'random',q,order[:p],order[p:h],k
    for q,P,B in [([0,7,13,0,4,15],[0,1],[2,3,4]),
                  ([3,1,10**18,9,10001,15],[0],[1,2,3,4]),
                  ([10**30,10**30+1,10**30+2,10**30+3,1,1],[4],[0,1,2,3]),
                  ([2,3,7,11,13,17,19,23],[5,4,0],[1,3,2]),
                  ([11,1,5,2,9,3,13],[3],[0,1,2,4,5])]:
        for k in range(1,sum(q[i]>0 for i in P+B)+1):
            yield 'stress',q,P,B,k
def main():
    fields=['tuples','prefixes','clocks','pair_checks','strict_pairs','biased_first']
    counts={}
    for label,q,P,B,k in cases():
        result=experiment(q,P,B,k)
        a=counts.setdefault(label,dict(cases=0,**dict.fromkeys(fields,0)))
        a['cases']+=1
        for key in fields:a[key]+=result[key]
    counts['total']={k:sum(r[k] for r in counts.values()) for k in ['cases']+fields}
    examples=[]
    for q,P,B,k in [([1,2,1],[],[0,1],2),([4,2,6,9,3],[0],[1,2,3],3),([5,2,1,5,17,3],[4,5],[0,1,2,3],3),([4,2,1,7,8,3],[4],[0,1,2,3],4)]:
        examples.append(dict(q=q,P=P,B=B,k=k,**experiment(q,P,B,k,record=True)))
    invalid=0
    for args in [([1,2],[],[],1),([0,1],[1],[0],1),([0,1],[],[0,1],2),([3,5],[0],[1],3),([1],[],[0],0)]:
        try:experiment(*args)
        except ValueError:invalid+=1
    assert invalid==5
    counts['zero_mass_or_invalid_rejected']=invalid
    (ROOT/'summary.json').write_text(json.dumps(counts,indent=2)+'\n')
    (ROOT/'examples.json').write_text(json.dumps(examples,indent=2)+'\n')
    print(json.dumps(counts,indent=2))
if __name__=='__main__':main()
