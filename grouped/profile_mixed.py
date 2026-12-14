"""Evaluate mixed three-draft membership bounds. Floating estimates only."""
from pathlib import Path
from fractions import Fraction
from time import perf_counter
from statistics import median
import numpy as np
import hashlib, json

SRC = Path('../verifier/fixtures')


def mixed3(p, q, count):
    # Sort only positive draft support by ascending target ratio.
    support = np.flatnonzero(q)
    ix = support[np.argsort(p[support]/q[support],kind='stable')]
    q = q[ix]
    p = p[ix]
    A, B, C = 0.,0.,0.
    heavy = np.sort(np.argpartition(q,-count)[-count:]) if count else []
    x = q[heavy] if count else np.empty(0)
    rest = q.copy()
    if count:
        rest[heavy] = 0
        # Heavy coefficients change at most count times.
        h = 1/(1-x)
        z = x*(1+h+h*h)
        a = z.cumsum()
        col,row = np.tril_indices(count,-1)
        D = x[col]*x[row]*(h[col]+h[row])/(1-x[col]-x[row])
        b = np.bincount(col,weights=D+(z[col]-x[col])*x[row]+x[col]*(z[row]-x[row]),minlength=count).cumsum()
        prev = np.r_[0.,x.cumsum()[:-1]]
        prior = np.r_[0.,np.bincount(col,weights=D,minlength=count).cumsum()[:-1]]
        c = (x*prior+np.bincount(col,weights=D*(prev[col]-x[row]),minlength=count)).cumsum()
        lens = np.diff(np.r_[0,heavy,len(q)])
        A,B,C = [np.repeat(np.r_[0.,v],lens) for v in (a,b,c)]
    L = rest.cumsum()
    G = ((L + A)*L + B)*L+C
    P = p.cumsum()
    cut = int(np.argmax(G-P))
    value = min(1.,1.-(G[cut]-P[cut]))
    # At the maximizing cut, if every SS sample lies inside, its prefix event
    # is also successful after projection. Missing mass arises only from repeats.
    f = rest[:cut+1]
    L2,L3 = f@f,np.sum(f*f*f)
    l = L[cut]
    A1 = A[cut] if count else 0.
    repeat = 3*(l*L2-L3)+A1*L2+L3
    inside = q[:cut+1]
    outside = q[cut+1:].sum()
    if outside<=0:
        upper = value
    elif len(inside) < 3:
        upper = min(1.,value+repeat)
    else:
        def prob(used):
            return outside/(1.-used) if 1.-used>outside else 1.
        m = f.max()
        r,s = prob(m),prob(m+inside.max())
        risk=L3*(r+(1.-r)*s)+3*(l*L2-L3)*prob(2*m)
        for j in range(count):
            if heavy[j] <= cut:
                risk += z[j]*L2*prob(m+x[j])
        upper = min(1., value+risk)
    return dict(value=value, upper=upper, cut=cut+1, risk_naive=float(repeat))


if __name__=='__main__':
    manifest = json.loads((SRC/'manifest.json').read_text())
    rows=[]
    for case in manifest['runs']:
        if case['k']!=3:
            continue
        key=case['fixture']
        path=SRC/(key+'.npz')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==manifest['fixtures'][key]['sha256']
        with np.load(path,allow_pickle=False) as f:
            p,q=f['p'],f['q']
        truth=float(Fraction(case['lower']))
        gap=float(Fraction(case['gap']))
        prev=0.
        for count in (0,1,2,4,8,16,32):
            times=[]
            for _ in range(5):
                start=perf_counter()
                rec=mixed3(p,q,count)
                times.append(perf_counter()-start)
            assert prev-2e-11<=rec['value']<=truth+gap+2e-11
            assert truth<=rec['upper']+2e-11
            prev=rec['value']
            rows.append(dict(fixture=key,h=count,**rec,ms=median(times)*1000,ref_lo=truth,ref_gap=gap))
            print(key,count,round(rec['value'],10),'ref gap',round(truth-rec['value'],10),
                  'risk',round(rec['upper']-rec['value'],10),'ms',round(median(times)*1000,3))
    Path('profile.json').write_text(json.dumps(rows,indent=2)+'\n')
