"""A verifier for proposals with selected labels drawn without replacement.

The input is either a real ordered successive list (verify) or the mixed list
with repeats (verify_mixed).  All target probabilities are exact rationals.
"""
from fractions import Fraction as F
from itertools import combinations, accumulate
from random import SystemRandom
from functools import lru_cache
from math import factorial

from rounding import round_blocks


def normalize(v):
    v = tuple(map(F, v))
    s = sum(v)
    if not v or min(v) < 0 or s <= 0:
        raise ValueError("expected nonnegative weights with positive sum")
    return tuple(x/s for x in v)


def coin(p, rng):
    return rng.randrange(p.denominator) < p.numerator


def categorical(weights, rng):
    s = sum(weights)
    for i, w in enumerate(weights):
        if w and coin(w/s, rng):
            return i
        s -= w
    raise ArithmeticError("empty distribution")


def polynomial_changes(q, heavy, k):
    """Maximum-index -> newly available coefficients, indexed by light degree."""
    heavy = sorted(heavy)

    @lru_cache(None)
    def coeff(S, m):
        if not S:
            return F(1)
        W = 1 - sum(q[j] for j in S)
        r = coeff(S, m-1)/W if m else 0
        for i,j in enumerate(S):
            r += q[j] * coeff(S[:i]+S[i+1:], m) / (W+q[j])
        return r

    changes = {h: [F(0)]*(k+1) for h in heavy}
    for r in range(1, min(len(heavy), k)+1):
        for S in combinations(heavy, r):
            changes[S[-1]][k-r] += coeff(S, k-r)
    return changes


def cubic_changes(q, heavy):
    """O(h²) preprocessing on the h nonrepeatable labels, k=3."""
    H = []
    changes = {}
    prior = pairs = F(0)
    for i in sorted(heavy):
        x = q[i]
        a = 1/(1-x)
        A = x*(1+a+a*a)
        B, C = F(0), x*pairs
        for j in H:
            y = q[j]
            b = 1/(1-y)
            d = x*y*(a+b)/(1-x-y)
            B += d+x*y*(a+b+a*a+b*b)
            C += d*(prior-y)
            pairs += d
        changes[i] = [C, B, A, F(0)]
        H.append(i)
        prior += x
    return changes


def prefixes(q, heavy, k):
    """Return the mixed CDF and a per-prefix lower bound for full SS."""
    dx = cubic_changes(q, heavy) if k == 3 else polynomial_changes(q, heavy, k)
    coef = [F(0)]*k+[F(1)]
    distinct = [F(1)]+[F(0)]*k
    L = F(0)
    G, lower = [F(0)], [F(0)]
    for i,x in enumerate(q):
        if i in dx:
            coef = [a+b for a,b in zip(coef,dx[i])]
        else:
            L += x
            for m in range(k,0,-1):
                distinct[m] += x*m*distinct[m-1]
        G.append(sum(c*L**m for m,c in enumerate(coef)))
        lower.append(sum(c*e for c,e in zip(coef,distinct)))
    return G, lower


def repeat_risk(q, heavy, k, cut, repeat):
    """Upper bound on extra SS success loss after a mixed-success prefix."""
    c = sum(q[cut:])
    if not c or not repeat:
        return F(0)
    inside = q[:cut]
    if len(inside)<k:
        return repeat
    if k!=3:
        rho = c/(1-sum(sorted(inside,reverse=True)[:k-1]))
        return repeat*(1-(1-rho)**(k-1))

    def prob(used):
        return c/(1-used) if 1-used>c else F(1)

    light = [x for i,x in enumerate(inside) if i not in heavy]
    m = max(light)
    L, L2, L3 = [sum(x**r for x in light) for r in (1,2,3)]
    r, s = prob(m), prob(m+max(inside))
    bound = L3*(r+(1-r)*s)
    bound += 3*(L*L2-L3)*prob(2*m)
    for i in heavy:
        if i < cut:
            x = q[i]
            a = 1/(1-x)
            bound += x*(1+a+a*a)*L2*prob(m+x)
    assert bound<=repeat
    return bound


def race(late, early):
    # Probability that the late chain completes before the slowed early chain.
    v = [F(0)]+[F(1)]*len(early)
    for a in late[::-1]:
        for j in range(1,len(v)):
            b = early[-j]
            v[j] = (a*v[j]+b*v[j-1])/(a+b)
    return v[-1]


def flat(q, heavy, path, l, r):
    """Conditional law of the chosen proposal in the winning block [l,r)."""
    a = next(t for t,i in enumerate(path) if i >= l)
    i = path[a]
    out = {i:F(1)}
    outside = sum(q[r:])
    if not outside or a+1 == len(path):
        return out
    mass = sum(q[l:r])
    rates = [F(1)]
    for j in path:
        rates.append(rates[-1] - (q[j] if j in heavy else 0))
    for t in range(a+1,len(path)):
        j = path[t]
        if j < l or j not in heavy:
            continue
        flow = q[j]/mass * outside/rates[-1]
        if i in heavy:
            if q[j] <= q[i]:
                continue
            scale = q[i]/(q[j]-q[i])
            flow *= race(rates[t+1:], [v*scale for v in rates[a+1:t+1]])
        out[j] = flow
        out[i] -= flow
    assert min(out.values()) >= 0 and sum(out.values()) == 1
    return out


def fit(p, G):
    C = list(accumulate(p,initial=F(0)))
    A = [x+y for x,y in zip(C,accumulate((a-b for a,b in zip(G,C)),max))]
    E = list(accumulate((a-b for a,b in zip(A[::-1],G[::-1])),min))[::-1]
    B = [x-y for x,y in zip(A,E)]
    return [x-y for x,y in zip(B[1:],B)], [x-y for x,y in zip(B,G)]


class Plan:
    def __init__(self, p, q, k, heavy=()):
        self.target = p = normalize(p)
        q = normalize(q)
        # A repeatable group can supply arbitrarily many mixed-law draws.
        heavy = set(heavy)
        can_repeat = any(x>0 and i not in heavy for i,x in enumerate(q))
        if len(p) != len(q) or k < 1 or (k > sum(x>0 for x in q) and not can_repeat):
            raise ValueError("need common vocabulary and k possible steps")
        self.k = k
        self.ids = sorted((i for i,v in enumerate(q) if v),key=lambda i:p[i]/q[i])
        self.rank = {i:j for j,i in enumerate(self.ids)}
        self.heavy = {self.rank[j] for j in heavy}
        self.q = [q[i] for i in self.ids]
        self.p = [p[i] for i in self.ids]
        self.G,self.lower = prefixes(self.q,self.heavy,k)
        self.b,self.slack = fit(self.p,self.G)
        self.t = [v/w for v,w in zip(self.b,self.q)]
        assert self.t == sorted(self.t) and min(self.t)>=0 and sum(self.b)==1
        self.residual = list(p)
        for i,b in zip(self.ids,self.b):
            self.residual[i] = max(0,p[i]-b)
        self.value = 1-sum(self.residual)
        self.upper = 1-max(a-b for a,b in zip(self.lower,accumulate(self.p,initial=F(0))))
        cuts = list(zip(self.G,accumulate(self.p,initial=F(0))))
        self.cut = r = max(range(len(cuts)),key=lambda i: cuts[i][0]-cuts[i][1])
        self.risk = repeat_risk(self.q,self.heavy,k,r,self.G[r]-self.lower[r])
        self.upper = min(self.upper, self.value+self.risk)
        assert self.value <= self.upper

    def blocks(self, choose):
        return round_blocks(self.q, self.t, self.slack[:], choose)

    def project(self, drafts, rng):
        ids = [self.rank[i] for i in drafts]
        if len(ids)!=self.k or len(set(ids))!=self.k:
            raise ValueError("need k distinct ordered successive proposals")
        mixed, lights = [], []
        new = F(1)
        for _ in range(self.k):
            options = [new] + [self.q[j] for j in lights]
            pick = categorical(options,rng)
            if pick:
                mixed.append(lights[pick-1])
            else:
                j = ids[len(set(mixed))]
                mixed.append(j)
                new -= self.q[j]
                if j not in self.heavy:
                    lights.append(j)
        return tuple(self.ids[j] for j in mixed)

    def verify_mixed(self, proposals, rng=None):
        if rng is None:
            rng = SystemRandom()
        path = tuple(self.rank[i] for i in proposals)
        if len(path)!=self.k or any(path.count(i)>1 for i in set(path)&self.heavy):
            raise ValueError("invalid mixed proposals")
        highest = max(path)
        block = next(B for B in self.blocks(lambda p: coin(p,rng))
                     if B.lo <= highest < B.hi)
        out = flat(self.q,self.heavy,path,block.lo,block.hi)
        j = list(out)[categorical(list(out.values()),rng)]
        if coin(min(F(1),self.p[j]/self.b[j]),rng):
            return self.ids[j]
        return categorical(self.residual,rng)

    def verify(self, proposals, rng=None):
        if rng is None:
            rng = SystemRandom()
        return self.verify_mixed(self.project(proposals, rng), rng)
