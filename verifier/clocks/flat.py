"""Independent rational implementation of the conditional flat-block transition. Standard library only."""
from fractions import Fraction as F
from functools import lru_cache
from itertools import permutations
from collections import defaultdict
from math import prod
ZERO=F(0); ONE=F(1)

def race(early,late,mult):
    """Probability sum of late gaps < mult * sum of early gaps. Lists contain rates."""
    assert early and late and min(early+late)>0 and mult>0
    # Each early clock's new rate is old rate / mult. Compete against the successive late clocks.
    # Finish the late chain first. Reverse one row at a time. One-dimensional memory.
    score=[ZERO]*len(late)+[ONE]
    for ra in reversed(early):
        for n in range(len(late)-1,-1,-1):
            rb=late[n]*mult
            score[n]=(ra*score[n]+rb*score[n+1])/(ra+rb)
    return score[0]

def transform(early,late,mult):
    """Separate check via the partial fractions of exponential-chain survival, no race DP."""
    assert len(set(early))==len(early)
    ans=ZERO
    for a in early:
        coeff=prod((F(other,other-a) for other in early if other!=a),start=ONE)
        moment=prod((b*mult/(a+b*mult) for b in late),start=ONE)
        ans+=coeff*moment
    return ans

def kernel(q,B,outside,t,check=False):
    """Given a positive-probability successful ordered tuple, return the conditional output law."""
    Q=sum(q[r] for r in B)
    a=next(h for h,x in enumerate(t) if x in B);i=t[a]
    result=[ZERO]*len(q);result[i]=ONE
    comp={}
    if outside==0:return result,comp
    # after[h] = total residual proposal mass just after arrival h (zero-based)
    residual=sum(q);after=[]
    for x in t:
        residual-=q[x]
        after.append(residual)
    assert after[-1]>=outside>0
    next_out=F(outside,after[-1])
    for b in range(a+1,len(t)):
        j=t[b]
        if j not in B or q[j]<=q[i]:continue
        c=F(q[j]-q[i],q[i])
        early=after[a:b]
        late=after[b:]
        v=race(early,late,c)
        if check:
            assert v==transform(early,late,c),(early,late,c)
            assert ZERO<v<ONE
        loss=next_out*v
        comp[j]=loss
        shift=F(q[j],Q)*loss
        result[j]+=shift;result[i]-=shift
    return result,comp

def experiment(q,P,B,k,checked=True,record=False):
    q=tuple(q);P=frozenset(P);B=frozenset(B)
    assert all(isinstance(x,int) and x>=0 for x in q)
    assert not P & B and P|B <= frozenset(range(len(q)))
    P=frozenset(r for r in P if q[r]);B=frozenset(r for r in B if q[r])
    H=frozenset(P|B);O=sum(q[x] for x in range(len(q)) if x not in H)
    Q=sum(q[x] for x in B);total=sum(q)
    if not B or k>len(H) or k<1:raise ValueError('conditioning event has zero mass or k is invalid')
    @lru_cache(None)
    def survive(inside,m):
        # Independent forward recursion. Never use gap times, priorities, or the sampled tuple.
        if m==0:return ONE
        if m>len(inside):return ZERO
        rate=sum(q[r] for r in inside)+O
        return sum((F(q[r],rate)*survive(inside-{r},m-1) for r in inside),ZERO)
    def mass(t):
        p=ONE;s=total
        for x in t:
            p*=F(q[x],s);s-=q[x]
        return p
    eligible=survive(H,k)
    # To subtract P-only outcomes, all non-P labels are disallowed, including B.
    @lru_cache(None)
    def only_P(inside,m):
        if m==0:return ONE
        if m>len(inside):return ZERO
        return sum((F(q[r],sum(q[v] for v in inside)+O+Q)*only_P(inside-{r},m-1) for r in inside),ZERO)
    eligible-=only_P(P,k)
    assert eligible>0
    raw=defaultdict(F);orig=defaultdict(F);received=defaultdict(F);switch=defaultdict(F)
    total_success=ZERO;sumout=defaultdict(F);firstout=defaultdict(F)
    num=edges=0;rows=[]
    for t in permutations(sorted(H),k):
        if B.isdisjoint(t):continue
        num+=1
        a=next(h for h,x in enumerate(t) if x in B)
        i=t[a];prefix=t[:a]
        w=mass(t)
        total_success+=w;raw[prefix]+=w;orig[prefix,i]+=w;firstout[i]+=w
        out,comparisons=kernel(q,B,O,t,check=checked)
        assert sum(out)==1 and min(out)>=0
        assert all(v==0 or (j in B and j in t) for j,v in enumerate(out))
        for j in B:
            received[prefix,j]+=w*out[j]
            sumout[j]+=w*out[j]
        for j,loss in comparisons.items():
            edges+=1;switch[prefix,i,j]+=w*loss
        if record:rows.append(dict(xyz=t,mass=str(w),out=list(map(str,out))))
    assert total_success==eligible
    pairs=strictpairs=0
    for prefix,w in raw.items():
        r=H.difference(prefix);rem=k-len(prefix)-1
        scale=mass(prefix)/(total-sum(q[x] for x in prefix))
        F_i={i:survive(r-{i},rem) for i in B}
        for i in B:
            assert orig[prefix,i]==scale*q[i]*F_i[i]
            assert received[prefix,i]==w*F(q[i],Q),(q,P,B,k,prefix,i)
            for j in B:
                if i==j:continue
                pairs+=1
                expected=scale*q[i]*max(ZERO,F_i[i]-F_i[j])
                if expected:strictpairs+=1
                assert switch[prefix,i,j]==expected,(prefix,i,j,F_i,switch[prefix,i,j],expected)
                assert (q[i]>=q[j])==(F_i[i]<=F_i[j]) or F_i[i]==F_i[j]
    target=[F(q[i],Q) if i in B else ZERO for i in range(len(q))]
    got=[sumout[i]/eligible for i in range(len(q))]
    assert got==target
    baseline=[firstout[i]/eligible for i in range(len(q))]
    return dict(tuples=num,clocks=edges,prefixes=len(raw),pair_checks=pairs,strict_pairs=strictpairs,
                biased_first=int(baseline!=target),success=str(eligible),first=list(map(str,baseline)),output=list(map(str,got)),rows=rows)
