"""Randomized interval rounding. Use rational masses, slopes and slack."""
from dataclasses import dataclass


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
