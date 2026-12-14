"""Integer-only probability bounds after reading the stored binary32 logits, with T=7/10 exactly.
No estimated optimum, transport identity, prefix theorem, DP quadrature, or RRS calculation is used.
"""
from pathlib import Path
import hashlib,json,math
import struct

M=10**34
def ceil(x,y):return (x+y-1)//y
def upper_ratio(x,y):
    assert y>0 and x>=0
    return ceil(x*M,y)
def mul(x,y):return ceil(x*y,M)
def exp_interval(value,peak):
    # Enclose exp(-(peak-value)*10/7) in [a/M,b/M] by range reduction and alternating series.
    if value==-math.inf:return 0,0
    u,v=value.as_integer_ratio();w,z=peak.as_integer_ratio()
    a,b=(w*v-u*z)*10,7*v*z*256
    assert 0<=a<=b
    term_lo=term_hi=lo=hi=M
    for j in range(1,29):
        term_lo=(term_lo*a)//(b*j)
        term_hi=ceil(term_hi*a,b*j)
        if j%2:lo-=term_hi;hi-=term_lo
        else:lo+=term_lo;hi+=term_hi
    # Degree 28 is an upper bound, degree 27 a lower bound on [0,1].
    lo-=term_hi
    assert 0<=lo<=hi
    for _ in range(8):
        lo=(lo*lo)//M;hi=ceil(hi*hi,M)
    return lo,hi

def weights(x):
    peak=float(max(x))
    return tuple(zip(*(exp_interval(float(v),peak) for v in x)))

def e23(w,h):
    a=b=c=0
    for i,v in enumerate(w):
        if i!=h:
            c+=b*v;b+=a*v;a+=v
    return b,c

def bound(p,q,h,limit=64,index=128):
    pl,pu=weights(p);ql,qu=weights(q)
    pmin=pl[h]*M//sum(pu)
    qmin=ql[h]*M//sum(qu)
    # Conditional Poisson sampling. The probability of including h is
    # w_h e2(w_-h)/(w_h e2(w_-h)+e3(w_-h)), monotone in numerator, antitone in e3.
    good=qu[h]*e23(qu,h)[0]
    miss=e23(ql,h)[1]
    cps_hit=upper_ratio(good,good+miss)
    cps_max=M-pmin+cps_hit
    # Successive sampling. Bound the probability of missing h in three consecutive draws.
    miss_basic=mul(mul(M-qmin,M-qmin),M-qmin)
    basic=pmin-miss_basic
    # Sum the common branches explicitly. After a draw of an omitted tail token,
    # the probability of seeing h on the next draw can only increase.
    indices=sorted((i for i in range(len(q)) if i!=h),key=lambda i:-qu[i])
    head=indices[:limit]
    tail=sum(qu[i] for i in indices[limit:])
    L,U=sum(ql),sum(qu)
    miss_ss=mul(upper_ratio(tail,L),mul(M-qmin,M-qmin))
    for i in head:
        a=L-ql[i]; b=U-qu[i]
        miss_after_i=mul(upper_ratio(tail,a), M-ql[h]*M//b)
        for j in head:
            if i!=j:
                last=M-ql[h]*M//(b-qu[j])
                miss_after_i+=mul(upper_ratio(qu[j],a),last)
        miss_ss+=mul(upper_ratio(qu[i],L),miss_after_i)
    # Any coupling of an output of marginal p and a draft set accepts at least
    # Pr[out=h]-Pr[h absent]; no coupling accepts more than Pr[out!=h]+Pr[h present].
    ss_min=pmin-miss_ss
    bounds={'p_min':pmin,'q_min':qmin,'cps_hit_max':cps_hit,'cps_max':cps_max,'ss_basic_min':basic,'ss_min':ss_min,'gap_min':ss_min-cps_max}
    return {'index':index,'token':h,'temperature':'7/10','k':3,'explicit_branches':limit,'denominator':M,'numerators':bounds,'approx':{k:v/M for k,v in bounds.items()}}

if __name__=='__main__':
    base=Path(__file__).resolve().parent
    raw=(base/'scores.f32').read_bytes()
    if hashlib.sha256(raw).hexdigest()!='538761867833ea2ec92e49da75d255f7dc0fa188275529cd21f7b5d7bd87a3cc':
        raise ValueError('score file hash mismatch')
    scores=struct.unpack('<103728f',raw)
    out=bound(scores[:51864],scores[51864:],391,64,128)
    expected=json.loads((base/'certificate.json').read_text())
    if out['numerators']!=expected['numerators'] or out['denominator']!=expected['denominator']:
        raise ValueError('integer results differ')
    assert out['numerators']['gap_min']*10000>548*out['denominator']
    print(json.dumps(out,indent=2))
