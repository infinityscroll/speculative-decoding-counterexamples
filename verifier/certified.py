"""Adaptive verifier for integer masses. Ideal uniform random bits are assumed.
The arithmetic is integral/rational. No floating-point sampling thresholds are used.
"""
from fractions import Fraction as F
from itertools import accumulate
from bisect import bisect_right
from random import SystemRandom
from operator import index
from rounding import round_blocks
from exact import coin, race
from cubic import lower as cubic

def integerize(values):
    """Integers proportional to the exact binary64 values supplied by the caller."""
    pairs=[float(x).as_integer_ratio() for x in values]
    d=max(b for _,b in pairs)
    return [a*(d//b) for a,b in pairs]

def small(w,k,bits):
    if k==1:return list(w),sum(w)
    if k==3:return cubic(w,k,bits)
    if k==2:
        W=sum(w);den=1<<(bits+len(w).bit_length()+2)
        mass=prior=0; inc=[]
        for v in w:
            a=den*v//(W-v)
            inc.append(mass*a+v*prior)
            prior+=a;mass+=v
        return inc,W*den
    from grid import lower
    return lower(w,k,bits)

def propto(q,k,bits,oracle):
    # Lower every increment. The running maximum of lower slopes remains a lower bound.
    inc,den=oracle(q,k,bits+1)
    if len(inc)!=len(q) or min(inc)<0 or not 0<=((den-sum(inc))<<(bits+1))<=den:
        raise ArithmeticError('invalid lower mass oracle')
    W=sum(q);scale=1<<(bits+1);s=0;prefix=[0]
    for v,t in zip(q,inc):
        s=max(s,(t*W*scale)//(den*v))
        prefix.append(prefix[-1]+s*v)
    last=W*scale
    if not 0<=((last-prefix[-1])<<bits)<=last:raise ArithmeticError('insufficient accuracy')
    return prefix,last

def fit(c,G):
    # All quantities in a shared integer unit, G includes an initial zero.
    p=list(accumulate(c,initial=0))
    r=0; a=[]
    for x,y in zip(G,p):
        r=max(r,x-y);a.append(y+r)
    e=a[-1]-G[-1]
    for i in range(len(c),-1,-1):
        e=min(e,a[i]-G[i])
        a[i]-=e
    return a

def rotate(q,Q,ids,l,r,rng):
    # Exactly integrate the probability of the competing exponential clocks.
    h=next(j for j,i in enumerate(ids) if l<=i<r)
    i=ids[h]
    if r==len(q) or h+1==len(ids):return i
    rates=[Q[-1]]
    for x in ids:rates.append(rates[-1]-q[x])
    pick=rng.randrange(Q[r]-Q[l])
    for jpos in range(h+1,len(ids)):
        j=ids[jpos]
        if not l<=j<r or q[j]<=q[i]:continue
        if pick<q[j]:
            if rng.randrange(rates[-1])>=Q[-1]-Q[r]:return i
            slower=[F(a*q[i],q[j]-q[i]) for a in rates[h+1:jpos+1]]
            return j if coin(race(rates[jpos+1:],slower),rng) else i
        pick-=q[j]
    return i

class Plan:
    """Prepare once for a pair of distributions. The observed draft order is never used in planning."""
    def __init__(self,p,q,k,bits=24,oracle=small):
        p,q=tuple(map(index,p)),tuple(map(index,q))
        k,bits=index(k),index(bits)
        if len(p)!=len(q) or not p or min(p)<0 or min(q)<0 or sum(p)==0 or bits<1:
            raise ValueError('invalid integer weights or tolerance')
        self.ids=sorted((i for i,v in enumerate(q) if v),key=lambda i:F(p[i],q[i]))
        if not 1<=k<=len(self.ids):raise ValueError('invalid k')
        self.loc={j:i for i,j in enumerate(self.ids)}
        self.k=k;self.bits=bits;self.oracle=oracle
        self.q=tuple(q[i] for i in self.ids)
        self.Q=list(accumulate(self.q,initial=0))
        self.G,self.den=propto(self.q,k,bits,oracle)
        S=sum(p)
        self.total=self.den*S
        self.c=[a*self.den for a in p]
        g=[w*S for w in self.G]
        a=fit([self.c[i] for i in self.ids],g)
        self.slack=[x-y for x,y in zip(a,g)]
        self.cuts=[i for i,s in enumerate(self.slack) if s==0]
        self.b=[0]*len(p)
        for rank,t in enumerate(self.ids):self.b[t]=a[rank+1]-a[rank]
        self.fallback=list(accumulate(max(0,x-y) for x,y in zip(self.c,self.b)))
        self.guarantee=F(self.total-self.fallback[-1],self.total)
        self.missing=F(self.den-self.G[-1],self.den)
        assert sum(self.b)==g[-1] and min(self.b)>=0 and min(self.slack)>=0
        assert self.cuts[0]==0 and self.cuts[-1]==len(self.q)
        assert all(self.b[i]*q[j]<=self.b[j]*q[i] for i,j in zip(self.ids,self.ids[1:]))
        self.refinements=0
    def block(self,top,rng):
        # Tight cuts can be fixed first. Only the segment touching top affects this draw.
        j=bisect_right(self.cuts,top)
        l,r=self.cuts[j-1:j+1]
        if l+1==r:return l,r
        t=[F(self.b[self.ids[h]],self.q[h]) for h in range(l,r)]
        blocks=round_blocks([F(x) for x in self.q[l:r]],t,[F(v) for v in self.slack[l:r+1]],lambda p:coin(p,rng))
        B=next(B for B in blocks if B.lo<=top-l<B.hi)
        return l+B.lo,l+B.hi
    def thin(self,l,r,rng):
        # Decide U * true_block_mass < initial_lower_mass by refining bounds.
        goal=self.G[r]-self.G[l]
        if goal==0:return False
        if self.G[-1]==self.den:return True
        low=goal;high=goal+self.den-self.G[-1];d=self.den
        u=0;n=0;precision=self.bits
        while True:
            u=(u<<64)+rng.getrandbits(64);n+=64
            if (u+1)*high*self.den <= (goal*d)<<n:return True
            if u*low*self.den >= (goal*d)<<n:return False
            precision+=len(self.q).bit_length()+12
            G,d=propto(self.q,self.k,precision,self.oracle)
            low=G[r]-G[l];high=low+d-G[-1]
            self.refinements+=1
    def verify(self,drafts,rng=None):
        if rng is None:rng=SystemRandom()
        ids=[self.loc[index(x)] for x in drafts]
        if len(ids)!=self.k or len(set(ids))!=self.k:raise ValueError('not k distinct proposals')
        l,r=self.block(max(ids),rng)
        if self.thin(l,r,rng):
            i=self.ids[rotate(self.q,self.Q,ids,l,r,rng)]
            if self.b[i]<=self.c[i] or rng.randrange(self.b[i])<self.c[i]:return i
        if self.fallback[-1]==0:raise ArithmeticError('inconsistent residual')
        return bisect_right(self.fallback,rng.randrange(self.fallback[-1]))
    def draw(self,rng=None):
        if rng is None:rng=SystemRandom()
        ids=[];total=self.Q[-1]
        for _ in range(self.k):
            t=rng.randrange(total)
            for i in sorted(ids):
                if t>=self.Q[i]:t+=self.q[i]
            j=bisect_right(self.Q,t)-1
            ids.append(j);total-=self.q[j]
        return [self.ids[i] for i in ids]
