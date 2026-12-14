"""Enclose the grouped floor for the five published laws and time the CPU prototype."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import platform
from statistics import median
from time import perf_counter_ns

from enclose import ceilf, enclose, floorf, ints

def histogram(p,q,h,m):
    """Weights are integers. Retain a common denominator m * sum(p) * sum(q)."""
    sp,sq=sum(p),sum(q)
    H=sorted(sorted((i for i,d in enumerate(q) if d),key=lambda i:-q[i])[:h])
    n=m+1+len(H)
    u=[0]*n
    v=[0]*n
    heavy={i:m+1+t for t,i in enumerate(H)}
    for i,(a,b) in enumerate(zip(p,q)):
        a,b=a*sq,b*sp
        if i in heavy:
            j=heavy[i]
            u[j],v[j]=m*a,m*b
        elif b==0:
            u[m]+=m*a
        else:
            j,r=divmod(m*a,a+b)
            u[j]+=j*(a+b-r)
            v[j]+=(m-j)*(a+b-r)
            u[j+1]+=(j+1)*r
            v[j+1]+=(m-j-1)*r
    assert sum(u)==sum(v)==m*sp*sq
    ix=sorted((i for i in range(n) if v[i]),key=lambda i:F(u[i],v[i]))
    data=[u[i] for i in ix],[v[i] for i in ix],sum(u),sum(v)
    return data,{j for j,i in enumerate(ix) if i>m}

def check_small():
    for row in json.loads(Path('audit.json').read_text())['rows']:
        if row['k']!=3:continue
        d,heavy=histogram(row['p'],row['q'],row['h'],row['M'])
        if len(d[1])<3:continue
        lo,hi,_,_=enclose(d,len(heavy),heavy_ranks=heavy)
        assert lo<=F(row['low'])<=hi

def main():
    import numpy as np
    from fast import verify
    check_small()
    root=Path('../verifier/fixtures')
    manifest=json.loads((root/'manifest.json').read_text())
    out=[]
    scale=10**15
    for case in manifest['runs']:
        if case['k']!=3:continue
        key=case['fixture']
        meta=manifest['fixtures'][key]
        path=root/meta['filename']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==meta['sha256']
        with np.load(path,allow_pickle=False) as z:
            p,q=z['p'],z['q']
        ip,iq=ints(p),ints(q)
        ss_lo=F(case['lower'])
        ss_hi=ss_lo+F(case['gap'])
        for h,m in [(16,64),(64,256)]:
            data,heavy=histogram(ip,iq,h,m)
            # Only the first two outputs concern the grouped law.
            lo,hi,_,_=enclose(data,len(heavy),heavy_ranks=heavy)
            assert lo<=hi<=ss_hi and hi-lo<F(1,2**80)
            orders=np.array([case['proposal']],dtype=np.int32)
            times=[]
            for seed in range(105):
                start=perf_counter_ns()
                estimate,token=verify(p,q,orders,h,m,seed)
                elapsed=perf_counter_ns()-start
                if seed>=5:times.append(elapsed)
                assert p[token[0]]>0 and float(lo)-1e-10<=estimate<=float(hi)+1e-10
            rec=dict(fixture=key,h=h,m=m,groups=len(data[1]),floor_lo=floorf(scale*lo),
                     floor_hi=ceilf(scale*hi),ss_minus_floor_hi=ceilf(scale*(ss_hi-lo)),
                     native_value=estimate,median_us=median(times)/1000)
            print(rec)
            out.append(rec)
    report=dict(scale=scale,host=[platform.platform(),platform.python_version(),np.__version__],
                times_per_row=100,rows=out)
    Path('fixtures.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
