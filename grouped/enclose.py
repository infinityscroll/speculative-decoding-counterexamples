"""Deterministic rational enclosures for mixed and SS optima at k=3."""
from fractions import Fraction as F
from pathlib import Path
import hashlib, json
from mixed import Plan, repeat_risk


def ints(v):
    pairs = [float(x).as_integer_ratio() for x in v]
    den = max(d for _,d in pairs)
    return [x*(den//d) for x,d in pairs]


def ordered(p,q):
    ix = sorted((j for j,w in enumerate(q) if w), key=lambda j:F(p[j],q[j]))
    return [p[j] for j in ix],[q[j] for j in ix],sum(p),sum(q)


def floorf(t):
    return t.numerator // t.denominator


def ceilf(t):
    return -floorf(-t)


def enclose(data,count,bits=96,heavy_ranks=None):
    p,q,P,Q = data
    assert len(q)>=3 and 0<=count<=len(q)
    H = set(sorted(range(len(q)),key=lambda j:-q[j])[:count]) if heavy_ranks is None else set(heavy_ranks)
    assert len(H)==count and all(0<=i<len(q) for i in H)
    scale = 1<<bits
    # A and B are scaled by scale. C is scaled by scale*Q.
    A,B,C,D = [0,0],[0,0],[0,0],[0,0]
    X, L, prior, past = 0, 0, 0, []
    common = scale*Q**3
    denom = P*common
    nm = Q*Q
    cut, mx, hi = 0,0,0
    for i,w in enumerate(q):
        if i in H:
            x=F(w,Q)
            a=1/(1-x)
            for j,roundf in enumerate((floorf,ceilf)):
                A[j]+=roundf(scale*x*(1+a+a*a))
                C[j]+=w*D[j]
            for u in past:
                y=F(u,Q)
                b=1/(1-y)
                d=x*y*(a+b)/(1-x-y)
                e=d+x*y*(a+b+a*a+b*b)
                for j,roundf in enumerate((floorf,ceilf)):
                    v=roundf(scale*d)
                    B[j]+=roundf(scale*e)
                    C[j]+=v*(prior-u)
                    D[j]+=v
            prior+=w
            past.append(w)
        else:
            L+=w
        X+=p[i]
        S=L*scale
        # G = L^3 + A L^2 + B L + C, L normalized by Q.
        down = ((S+A[0]*Q)*L*L+(B[0]*L+C[0])*nm)*P-X*common
        up   = ((S+A[1]*Q)*L*L+(B[1]*L+C[1])*nm)*P-X*common
        if down>mx:
            cut,mx=i+1,down
        hi=max(hi,up)
    lower=1-F(hi,denom)
    upper=1-F(mx,denom)
    # Any cut gives an upper bound on SS. Use the largest lower deficit.
    if all(j in H for j in range(cut)) or cut==len(q):
        risk=F(0)
    elif cut<3:
        risk=F(1)
    else:
        light=[w for j,w in enumerate(q[:cut]) if j not in H]
        L=F(sum(light),Q)
        L2=F(sum(w*w for w in light),Q*Q)
        L3=F(sum(w**3 for w in light),Q**3)
        m=F(max(light),Q)
        c=F(sum(q[cut:]),Q)
        def prob(used):
            return c/(1-used) if 1-used>c else F(1)
        r,s=prob(m),prob(m+F(max(q[:cut]),Q))
        risk=L3*(r+(1-r)*s)+3*(L*L2-L3)*prob(2*m)
        for i in H:
            if i<cut:
                x=F(q[i],Q)
                a=1/(1-x)
                risk+=x*(1+a+a*a)*L2*prob(m+x)
    return lower,upper,min(F(1),upper+risk),cut


def small_check():
    from random import Random
    rng=Random(841)
    for _ in range(100):
        n=rng.randrange(3,10)
        p=[rng.randrange(999) for _ in range(n+1)]
        q=[rng.randrange(1,999) for _ in range(n)]+[0]
        data=ordered(p,q)
        count=rng.randint(0,n)
        ix=sorted(range(n),key=lambda i:F(p[i],q[i]))
        H=sorted(ix,key=lambda i:-q[i])[:count]
        plan=Plan(p,q,3,H)
        truth=Plan(p,q,3,range(n))
        for bits in (4,96):
            lo,hi,bound,_=enclose(data,count,bits)
            assert lo<=plan.value<=hi and truth.value<=bound
            if bits==96:
                assert hi-lo<F(1,2**80)


def main():
    import numpy as np
    small_check()
    src=Path('../verifier/fixtures')
    manifest=json.loads((src/'manifest.json').read_text())
    records=[]
    M=10**15
    for case in manifest['runs']:
        if case['k']!=3:
            continue
        name=case['fixture']
        path=src/(name+'.npz')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==manifest['fixtures'][name]['sha256']
        with np.load(path,allow_pickle=False) as f:
            p,q=ints(f['p']),ints(f['q'])
        data=ordered(p,q)
        reflo=F(case['lower'])
        refhi=reflo+F(case['gap'])
        prev=F(0)
        for h in (0,2,8,32):
            lo,hi,bound,cut=enclose(data,h)
            assert prev<=hi<=refhi and reflo<=bound
            assert hi-lo<F(1,2**80)
            prev=lo
            gap=bound-lo
            if h==32:
                assert gap<F(251,10**6)
            records.append(dict(fixture=name,h=h,cut=cut,
                    mixed_lo=floorf(M*lo),mixed_hi=ceilf(M*hi),
                    ss_hi=ceilf(M*bound),loss_hi=ceilf(M*gap),
                    ref_loss_lo=max(0,floorf(M*(reflo-hi))),
                    ref_loss_hi=ceilf(M*(refhi-lo))))
            print(name,h,float(lo),float(gap))
    Path('enclosures.json').write_text(json.dumps(dict(scale=M,rows=records),indent=2)+'\n')


if __name__=='__main__':
    main()
