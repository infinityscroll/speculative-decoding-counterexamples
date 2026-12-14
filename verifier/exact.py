"""Optimal one-step verification given exact prefix probabilities. Fraction reference.
All positive q. Token IDs in API are original indices. Internal indices are sorted.
"""
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from collections import defaultdict
import random, math
zero,one=F(0),F(1)
def norm(v):
    w=tuple(map(F,v));s=sum(w)
    if s<=0 or min(w)<0: raise ValueError('invalid weights')
    return tuple(x/s for x in w)
def cum(w):
    z=[zero]
    for x in w:z.append(z[-1]+x)
    return z
def increments(a):return [y-x for x,y in zip(a,a[1:])]

def cdf(q,k):
    """Exact prefix oracle for small cases, exponential when k varies."""
    n=len(q)
    masses=[zero]*(n+1)
    prev={():one}
    for depth in range(1,k+1):
        cur={}
        for s in combinations(range(n),depth):
            rem=one-sum(q[i] for i in s)
            cur[s]=sum(prev[s[:h]+s[h+1:]]*q[i]/(rem+q[i]) for h,i in enumerate(s))
        prev=cur
    for s,v in prev.items():masses[s[-1]+1]+=v
    assert sum(masses)==one
    return cum(masses[1:])

def fit(c,G):
    """Construct optimal selectable masses from ascending capacity ratios and prefix CDF G."""
    C=cum(c)
    n=len(c)
    R=zero; A=[]
    for j in range(n+1):
        R=max(R,G[j]-C[j])
        A.append(C[j]+R)
    E=A[n]-G[n]
    B=A[:]
    for j in range(n,-1,-1):
        E=min(E,A[j]-G[j])
        B[j]-=E
    assert B[0]==zero and B[n]==one and min(a-b for a,b in zip(B,G))>=0
    b=increments(B)
    assert sum(max(zero,x-y) for x,y in zip(b,c))==R
    return B,R

def race(left,right):
    """P(sum of Exp(left) < sum of independent Exp(right)) for rate lists."""
    v=[zero]+[one]*len(right)
    for a in left[::-1]:
        for j in range(1,len(v)):
            b=right[-j]
            v[j]=(a*v[j]+b*v[j-1])/(a+b)
    return v[-1]

def flat(q,ids,start,end):
    # ids are the ordered sampled indices. B = [start,end).
    k=len(ids)
    h=next(s for s,x in enumerate(ids) if x>=start)
    i=ids[h]
    out={i:one}
    if h+1==k or end==len(q):return out
    Q=sum(q[start:end]); outside=sum(q[end:])
    rates=[one]
    for x in ids:rates.append(rates[-1]-q[x])
    for l in range(h+1,k):
        j=ids[l]
        if j<start or q[j]<=q[i]:continue
        slowed=[v*q[i]/(q[j]-q[i]) for v in rates[h+1:l+1]]
        v=q[j]/Q * outside/rates[-1]*race(rates[l+1:],slowed)
        out[j]=v;out[i]-=v
    assert min(out.values())>=0 and sum(out.values())==one
    return out

def coin(prob,rng):
    return rng.randrange(prob.denominator)<prob.numerator

class Plan:
    def __init__(self,p,q,k):
        p,q=norm(p),norm(q)
        if len(p)!=len(q) or min(q)<=0 or not 1<=k<=len(q):raise ValueError('incompatible laws')
        self.n=len(p);self.k=k
        self.order=sorted(range(self.n),key=lambda i:p[i]/q[i])
        self.inv={t:i for i,t in enumerate(self.order)}
        self.p=tuple(p[i] for i in self.order)
        self.q=tuple(q[i] for i in self.order)
        self.Q=cum(self.q)
        self.G=cdf(self.q,k)
        self.B,self.loss=fit(self.p,self.G)
        self.b=increments(self.B)
        self.residual=[max(zero,a-b) for a,b in zip(self.p,self.b)]
        assert sum(self.residual)==self.loss
        for arr in (increments(self.G),self.b):
            s=[x/y for x,y in zip(arr,self.q)]
            assert s==sorted(s)
        # Each block stores exclusive right endpoint and common mass/weight.
        self.initial=tuple((j+1,self.b[j]/self.q[j]) for j in range(self.n))

    def transitions(self,state):
        # One leading block is tight and can be emitted, or move mass
        # between the first two blocks until one more constraint binds.
        start,blocks=state
        if not blocks:return
        i,x=blocks[0]
        L=self.Q[i]-self.Q[start]
        slack=self.G[start]+L*x-self.G[i]
        assert slack>=0
        if slack==0:
            yield one,(start,i),(i,blocks[1:])
            return
        j,y=blocks[1]
        R=self.Q[j]-self.Q[i]
        a=L*R*(y-x)/(L+R)
        if a==0:
            yield one,None,(start,((j,x),)+blocks[2:])
            return
        b=slack
        if len(blocks)>2:b=min(b,R*(blocks[2][1]-y))
        if b==0:
            assert len(blocks)>2 and blocks[2][1]==y
            yield one,None,(start,(blocks[0],)+blocks[2:])
            return
        assert a>0 and b>0
        yield b/(a+b),None,(start,((j,x+a/L),)+blocks[2:])
        if b==slack:
            yield a/(a+b),(start,i),(i,((j,y+b/R),)+blocks[2:])
        else:
            yield a/(a+b),None,(start,((i,x-b/L),)+blocks[2:])

    def blocks(self,rng):
        state=(0,self.initial)
        while state[1]:
            items=list(self.transitions(state))
            _,emitted,state=items[0 if len(items)==1 or coin(items[0][0],rng) else 1]
            if emitted:yield emitted

    def block_probabilities(self):
        """Branch enumeration for tests only. Return chance of each block appearing."""
        out=defaultdict(F)
        def visit(state,w):
            for chance,emitted,nxt in self.transitions(state):
                if emitted:out[emitted]+=w*chance
                if nxt[1]:visit(nxt,w*chance)
        visit((0,self.initial),one)
        return out

    def select(self,drafts,rng=None):
        """Return target token given one ordered successive draw of size k."""
        if rng is None:rng=random.SystemRandom()
        ids=[self.inv[i] for i in drafts];m=max(ids)
        if len(set(ids))!=self.k or len(ids)!=self.k:raise ValueError('wrong draft set')
        h,t=next((h,t) for h,t in self.blocks(rng) if h<=m<t)
        options=flat(self.q,ids,h,t)
        z=one
        for j,v in options.items():
            if coin(v/z,rng):break
            z-=v
        if coin(min(one,self.p[j]/self.b[j]),rng):return self.order[j]
        tot=self.loss
        for x,v in enumerate(self.residual):
            if v and coin(v/tot,rng):return self.order[x]
            tot-=v
        raise ArithmeticError('missing residual')
