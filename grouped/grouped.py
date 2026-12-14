"""Exact arithmetic for token splitting and compression of repeatable labels."""
from fractions import Fraction as F
from math import prod
from random import SystemRandom
import mixed

def group_weights(p,q,H,M):
    # Split mass along p/(p+q). Group M has zero q and is kept only for fallback.
    h={i:M+1+c for c,i in enumerate(sorted(H))}
    P=[F(0)]*(M+1+len(H))
    Q=P[:]
    tokens=[]
    for i,(a,d) in enumerate(zip(p,q)):
        if i in H:
            atom={h[i]:(a,d)}
        elif d==0:
            atom={M:(a,d)}
        else:
            z=a+d
            l=int(M*a//z)
            # a = l * z0 + (l+1)*z1; d=(M-l)*z0+(M-l-1)*z1.
            z1=a-z*F(l,M)
            z0=z/M-z1
            atom={l:(l*z0,(M-l)*z0)}
            if z1:atom[l+1]=((l+1)*z1,(M-l-1)*z1)
        for g,(u,v) in atom.items():
            P[g]+=u;Q[g]+=v
        assert sum(y[0] for y in atom.values())==a and sum(y[1] for y in atom.values())==d
        tokens.append(atom)
    return P,Q,h,tokens

class Plan:
    def __init__(self,p,q,k=3,keepers=16,bins=64):
        if not all(type(x) is int for x in (k,keepers,bins)) or k<1 or keepers<0 or bins<1:
            raise ValueError('invalid k or grouping sizes')
        p,q=map(mixed.normalize,(p,q))
        if len(p)!=len(q) or sum(v>0 for v in q)<k:
            raise ValueError('invalid laws')
        self.p,self.q,self.k=p,q,k
        H=set(sorted((i for i,d in enumerate(q) if d),key=lambda i:-q[i])[:keepers])
        self.H=H
        P,Q,h,self.tokens=group_weights(p,q,H,bins)
        self.P,self.Q=P,Q
        self.core=mixed.Plan(P,Q,k,set(h.values()))
        self.value=self.core.value
        self.ratio={g:min(self.core.p[r],self.core.b[r])/self.core.q[r] for r,g in enumerate(self.core.ids)}
        self.fallback=[a-sum(d*self.ratio.get(g,0) for g,(_,d) in row.items())
                       for a,row in zip(p,self.tokens)]
        assert min(self.fallback)>=0 and sum(self.fallback)==1-self.value
        self.upper=self.check_cut()
        assert self.value<=self.upper
    def check_cut(self):
        # One maximizing group cut suffices, with independent fractional membership of each light token.
        core=self.core
        from itertools import accumulate
        caps=list(accumulate(core.p,initial=F(0)))
        j=max(range(len(caps)),key=lambda j:core.G[j]-caps[j])
        self.cut=j
        if not j:return F(1)
        S=set(core.ids[:j])
        X=[sum(v for g,(_,v) in row.items() if g in S) for row in self.tokens]
        demand=sum(a*x/d for a,d,x in zip(self.p,self.q,X) if d)
        # Evaluate mixed mass with no repeated original light token in S.
        e=[F(1)]+[F(0)]*self.k
        for i,x in enumerate(X):
            if i not in self.H:
                for m in range(self.k,0,-1):e[m]+=m*x*e[m-1]
        h=[i for i in self.H if X[i]]
        changes=mixed.cubic_changes(self.q,h) if self.k==3 else mixed.polynomial_changes(self.q,h,self.k)
        distinct=e[-1]+sum(sum(a*b for a,b in zip(e,dx)) for dx in changes.values())
        self.rounding=demand-caps[j]
        self.collision=core.G[j]-distinct
        assert min(self.rounding,self.collision)>=0
        return min(F(1),1-distinct+demand)
    def verify(self,drafts,rng=None):
        if rng is None:rng=SystemRandom()
        if len(drafts)!=self.k or len(set(drafts))!=self.k or any(not 0<=i<len(self.q) or not self.q[i] for i in drafts):
            raise ValueError('invalid drafts')
        # Introduce artificial repeats, then split each light occurrence independently.
        seen=[];labels=[];groups=[];unused=F(1)
        for _ in range(self.k):
            pick=mixed.categorical([unused]+[self.q[i] if i not in self.H else 0 for i in seen],rng)
            if pick: i=seen[pick-1]
            else:
                i=drafts[len(seen)]
                seen.append(i);unused-=self.q[i]
            labels.append(i)
            atom=self.tokens[i]
            g=list(atom)[mixed.categorical([v for _,v in atom.values()],rng)]
            groups.append(g)
        core=self.core
        ranked=[core.rank[g] for g in groups]
        block=next(b for b in core.blocks(lambda p:mixed.coin(p,rng)) if b.lo<=max(ranked)<b.hi)
        weights=mixed.flat(core.q,core.heavy,ranked,block.lo,block.hi)
        a=list(weights)[mixed.categorical(list(weights.values()),rng)]
        if mixed.coin(min(F(1),core.p[a]/core.b[a]),rng):
            return labels[ranked.index(a)]
        return mixed.categorical(self.fallback,rng)
