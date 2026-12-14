"""Optimal assignment of a successive pair with arbitrary nonnegative token caps.

Plan(q, c) takes draft WEIGHTS and token capacities in probability units.
The default is exact Fraction arithmetic, including unbiased integer coins.
Use exact=False for the separate, approximate binary64 path. See PROOF.md.
"""
from dataclasses import dataclass
from fractions import Fraction
from itertools import accumulate
from math import isfinite
from random import SystemRandom


def coin(p, rng):
    if p <= 0:
        return False
    if p >= 1:
        return True
    if isinstance(p, Fraction):
        return rng.randrange(p.denominator) < p.numerator
    return rng.random() < p


def slopes(d, F, c):
    """Sorted normalized demand and cumulative slack after both reflections."""
    # Pass 1 raises the slopes just enough to avoid negative prefix slack.
    s, raised = 0, []
    increments = [y - x for x, y in zip(F, F[1:])]
    for a, f, v in zip(d, increments, c):
        t = max(v / a, (f - s) / a)
        raised.append(t)
        s = max(0, s + v - f)
    # Pass 2 trims excess from the right while respecting every lower bound.
    t, slack = raised[:], [0] * (len(d) + 1)
    for i in range(len(d) - 1, -1, -1):
        avail = increments[i] + slack[i + 1]
        if raised[i] >= avail / d[i]:
            t[i] = avail / d[i]
        else:
            slack[i] = max(0, avail - raised[i] * d[i])
    return t, slack


@dataclass
class Block:
    lo: int
    hi: int
    mass: object
    value: object


def round_blocks(d, t, slack, choose):
    """Realize a mixture of interval partitions. Endpoints are half open."""
    # Stack top is the leftmost block. Its preceding boundary is tight.
    stack = []
    for i in range(len(d) - 1, -1, -1):
        if stack and t[i] == stack[-1].value and slack[i] > 0:
            stack[-1].lo = i
            stack[-1].mass += d[i]
        else:
            stack.append(Block(i, i + 1, d[i], t[i]))
    done = []
    while len(stack) > 1:
        L = stack.pop()
        R = stack[-1]
        s = slack[L.hi]
        if s <= 0:
            done.append(L)
            continue
        a = (R.value - L.value) * L.mass * (R.mass / (L.mass + R.mass))
        b = s
        contact = False
        if len(stack) > 1 and slack[R.hi] > 0:
            limit = max(0, (stack[-2].value - R.value) * R.mass)
            if limit <= b:
                b = limit
                contact = True
        if a <= 0 or choose(b / (a + b)):
            R.value = (L.mass * L.value + R.mass * R.value) / (L.mass + R.mass)
            R.lo = L.lo
            R.mass += L.mass
            continue
        L.value -= b / L.mass
        if contact:
            stack.pop()
            stack[-1].lo = R.lo
            stack[-1].mass += R.mass
        else:
            R.value += b / R.mass
        if b == s:
            done.append(L)
        else:
            # L might revisit this cut. Every other surviving cut is unchanged.
            # Copy slack on entry at the call site to keep plans reusable.
            slack[L.hi] -= b
            stack.append(L)
    done.extend(stack)
    return done


def pair_prefix(d):
    """F[i] is the probability that both successive draws are in d[:i]."""
    n = len(d)
    tail = list(accumulate(d[::-1], initial=0))[::-1]
    D = A = 0
    F = [0]
    for i, x in enumerate(d):
        a = x / (D + tail[i + 1])
        F.append(F[-1] + x * A + a * D)
        D += x
        A += a
    F[n] = 1
    return F


class Plan:
    def __init__(self, q, c, *, exact=True, prefix=pair_prefix):
        conv = Fraction if exact else float
        q, self.c = [list(map(conv, v)) for v in (q, c)]
        if (len(q) != len(self.c) or any(v < 0 for v in q + self.c) or
                (not exact and not isfinite(sum(q + self.c)))):
            raise ValueError("finite nonnegative weights and capacities required")
        self.order = sorted((i for i, v in enumerate(q) if v),
                            key=lambda i: self.c[i] / q[i])
        if len(self.order) < 2:
            raise ValueError("fewer than two supported tokens")
        self.rank = {v: i for i, v in enumerate(self.order)}
        total = sum(q)
        self.d = [q[i] / total for i in self.order]
        self.F = list(map(conv, prefix(self.d)))
        if len(self.F) != len(self.d) + 1 or self.F[0] != 0 or self.F[-1] != 1:
            raise ValueError("expected normalized prefix probabilities")
        self.t, self.slack = slopes(self.d, self.F, [self.c[i] for i in self.order])
        self.b = [conv(0)] * len(q)
        for j, i in enumerate(self.order):
            self.b[i] = self.d[j] * self.t[j]
        self.covered = [min(x, y) for x, y in zip(self.b, self.c)]
        self.value = sum(self.covered)
        self.exact = exact
        self._pair = prefix is pair_prefix

    def blocks(self, choose):
        return round_blocks(self.d, self.t, self.slack[:], choose)

    def probability(self, i, j, blocks):
        """P(select i | observed pair {i,j}, fixed partition)."""
        if not self._pair or i == j:
            raise ValueError("requires a pair plan and distinct supported tokens")
        a, b = self.rank[i], self.rank[j]
        block = next(x for x in blocks if x.lo <= a < x.hi)
        if b < block.lo:
            return 1
        if b >= block.hi:
            return 0
        D = block.mass
        left, right = sum(self.d[:block.lo]), sum(self.d[block.hi:])
        rest = sum(self.d[h] for h in range(block.lo, block.hi) if h != b)
        x, y = self.d[a], self.d[b]
        # Positive form of 1−x+(1−left)(x−y)/D.
        num = left + rest + right * ((rest + x) / D)
        return num / ((1 - x) + (1 - y))

    def select(self, i, j, rng=None):
        """Select an endpoint with unconditional masses b, before clipping."""
        if rng is None:
            rng = SystemRandom()
        parts = self.blocks(lambda p: coin(p, rng))
        return i if coin(self.probability(i, j, parts), rng) else j

    def reserve(self, i, j, rng=None):
        """Return the reserved endpoint, or None for unused supply."""
        if rng is None:
            rng = SystemRandom()
        token = self.select(i, j, rng)
        b = self.b[token]
        return token if b > 0 and coin(self.covered[token] / b, rng) else None

    def sample(self, i, j, rng=None):
        """For probability capacities, complete the optimal target verifier."""
        if rng is None:
            rng = SystemRandom()
        mass = sum(self.c)
        if ((self.exact and mass != 1) or (not self.exact and abs(mass - 1) > 1e-12)):
            raise ValueError("sample requires capacities summing to one")
        token = self.reserve(i, j, rng)
        if token is not None:
            return token
        left = sum(x - y for x, y in zip(self.c, self.covered))
        for h, (x, y) in enumerate(zip(self.c, self.covered)):
            if x > y and coin((x - y) / left, rng):
                return h
            left -= x - y
        raise ArithmeticError("inconsistent residual")
