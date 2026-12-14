"""Downward integer bounds for each increment of the successive triple prefix law."""
def once(w,L,bits):
    n=len(w); W=sum(w); S=1<<bits
    a=max(range(n),key=w.__getitem__)
    b=max((i for i in range(n) if i!=a),key=w.__getitem__)
    pre=[0]
    for wi in w:pre.append(pre[-1]+wi)
    cor=[0]*n; score=[0]*n
    # c contributes to a pair sum in units of 1/S. Weighted c uses raw input masses.
    for h in (a,b):
        u=w[h]
        for i,v in enumerate(w):
            if i==h or (h==b and i==a):continue
            j=max(i,h)
            c=(S*u*v*(2*W-u-v))//((W-u)*(W-v)*(W-u-v))
            cor[j]+=c
            score[j]+=c*(pre[j]-w[min(i,h)])
    moment=[0]*(L+1); weighted=moment.copy()
    inc=[];pair=0
    for i,u in enumerate(w):
        tail=pre[i]
        f=[0]*(L+1)
        if i!=a and i!=b:
            f[0]=(S*u)//(W-u)
            if L:f[1]=(S*u*W)//((W-u)**2)
            for j in range(2,L+1):f[j]=(f[j-1]*u)//(W-u)
        # The light terms are products of fixed-point features, hence units 1/S².
        vnew=score[i]*S+pair*u
        pair+=cor[i]*S
        for j,r in enumerate(f):
            vnew+=weighted[j]*r
            pair+=moment[j]*r
            weighted[j]+=u*moment[j]+tail*r
            moment[j]+=r
        inc.append(vnew)
    return inc,S*S*W

def lower(w,k,bits):
    if k!=3 or len(w)<3 or min(w)<=0:raise ValueError('positive weights, k=3 required')
    # The following starting precision is an optimization only. Test the total exactly.
    L=(bits+5)//3
    m=bits+2*len(w).bit_length()+10
    while True:
        inc,den=once(w,L,m)
        gap=den-sum(inc)
        if gap<0:raise ArithmeticError('negative missing mass')
        if (gap<<bits)<=den:return inc,den
        L*=2;m*=2
