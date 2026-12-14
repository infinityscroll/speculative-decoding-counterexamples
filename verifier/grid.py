"""One-sided integer quadrature for successive-sampling prefix increments.

lower(weights, k, bits) returns integer masses and a common power-of-two denominator.
Each component is a lower bound. Total unclaimed mass is at most 2**(-bits).
See GRID.md for the proof. No floating point is used to produce the result.
"""
from math import isqrt
from operator import index


def _integer(x):
    if isinstance(x, bool):
        raise TypeError("expected an integer, got bool")
    return index(x)


def _schedule(k, bits):
    # h = log((d+1)/d) <= 1/d.  2*pi/h > 6d >= (k+bits+7) log(2).
    d = (7 * (k + bits + 7) + 59) // 60
    # ((d+1)/d)**d >= 2 and h*k is an explicit left-tail allowance.
    low = -d * (bits + 6) - k
    high = d * (2 * (k + bits + 7) - 1).bit_length()
    return d, low, high


def _step(d, bits, prec):
    # 2 atanh(1/(2d+1)) from below, then shrink for the pathwise upper factor.
    den = 1 << prec
    a = 2*d + 1
    power = a
    odd = 1
    h = 0
    while True:
        term = (2*den) // (power * odd)
        if not term:
            break
        h += term
        power *= a*a
        odd += 2
    shift = bits + 5
    return (h * ((1 << shift) - 1)) >> shift


def _clock(z, prec):
    """z = floor(x*2**prec). Lower bounds for exp(-x), 1-exp(-x), x exp(-x)."""
    D = 1 << prec
    if not z:
        return D-1, 0, 0
    if z >= prec * D:
        return 0, D-1, 0
    # At scale S the reduced argument x/2**r is in [z/S, (z+1)/S).
    r = max(0, z.bit_length()-prec) + isqrt(prec)
    w = prec + r
    S = 1 << w
    lo = hi = tlo = thi = S
    j = 0
    while thi > 1:
        j += 1
        tlo = (tlo*z // j) >> w
        thi = -((-thi*z // j) >> w)
        if j & 1:
            lo -= thi
            hi -= tlo
        else:
            lo += tlo
            hi += thi
    # Alternating-series remainder <= 1/S. Argument perturbation <= 1/S
    # decreases the exponential by at most another 1/S.
    lo = max(0, lo-2)
    hi = min(S, hi+1)
    for _ in range(r):
        lo = (lo*lo) >> w
        hi = (hi*hi + S-1) >> w
    return lo >> r, (S-hi) >> r, (z*lo) >> w


def _nodes(d, low, high, s, prec):
    # Common denominator s rescales time by the least remaining mass before draw k.
    # Generate each rational node exactly, with the fixed-point scale folded in.
    for j in range(low, high+1):
        if j < 0:
            yield pow(d, -j) << prec, pow(d+1, -j)*s
        else:
            yield pow(d+1, j) << prec, pow(d, j)*s


def _integrate(weights, k, bits, prec, plan, s):
    D = 1 << prec
    n = len(weights)
    accum = [0]*n
    d, low, high = plan
    h = _step(d, bits, prec)
    # A row represents contributions grouped by the largest INDEX in the set.
    # Every product and every sum in this recurrence is nonnegative.
    for num, den in _nodes(d, low, high, s, prec):
        local = {}
        items = []
        for q in weights:
            z = q*num // den
            vals = local.get(z)
            if vals is None:
                vals = _clock(z, prec)
                local[z] = vals
            items.append(vals)
        suffix = [D]*n
        for i in range(n-2, -1, -1):
            suffix[i] = (suffix[i+1]*items[i+1][0]) >> prec
        B = [D]+[0]*(k-1)
        W = [0]*(k-1)
        for i,(a,v,c) in enumerate(items):
            if i >= k-1:
                density = c*B[k-1] + v*W[k-2]
                accum[i] += (density*suffix[i]) >> (2*prec)
            if i == n-1:
                break
            B[k-1] = (a*B[k-1] + v*B[k-2]) >> prec
            for m in range(min(i+1,k-2), 0, -1):
                W[m] = (a*W[m] + v*W[m-1] + c*B[m]) >> prec
                B[m] = (a*B[m] + v*B[m-1]) >> prec
            W[0] = (a*W[0] + c*B[0]) >> prec
            B[0] = (a*B[0]) >> prec
    return [(x*h) >> prec for x in accum]


def lower(weights, k, bits):
    """Return (increments, denominator) in the supplied order, for integer weights > 0."""
    weights = tuple(_integer(x) for x in weights)
    k, bits = _integer(k), _integer(bits)
    n = len(weights)
    if not (1 <= k <= n and bits >= 0 and min(weights)>0):
        raise ValueError("require positive weights, 1 <= k <= len(weights), bits >= 0")
    if k == n:
        return [0]*(n-1)+[1], 1
    if k == 1:
        den = 1 << (bits + n.bit_length())
        total = sum(weights)
        return [q*den//total for q in weights], den
    plan = _schedule(k,bits)
    nodes = plan[2]-plan[1]+1
    s = sum(sorted(weights)[:n-k+1])
    prec = bits + (n*nodes*k).bit_length() + 14
    while True:
        den = 1 << prec
        inc = _integrate(weights,k,bits,prec,plan,s)
        missing = den - sum(inc)
        if missing < 0 or min(inc)<0:
            raise ArithmeticError("invalid one-sided probability bound")
        if missing << bits <= den:
            return inc, den
        # The real-valued grid already leaves strict slack. Increase rounding precision only.
        prec += max(16,prec//2)
