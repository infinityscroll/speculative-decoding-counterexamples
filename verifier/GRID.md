# Certified lower increments for successive proposals

`grid.lower(weights,k,bits)` takes positive integer weights in any fixed order, $1\le k\le n$, and integer $b=\text{bits}\ge0$. It returns nonnegative integers $L_i$ and a power of two $D$. For the largest index $M$ among the first $k$ successive draws, the guarantees are

$$
0\le L_i/D\le \Pr(M=i),\qquad
0\le D-\sum_i L_i\le 2^{-b}D.
$$

Thus each entry bounds the corresponding prefix CDF increment from below. Summing any subset underestimates its probability by at most the same total missing mass. No subtraction of approximate CDFs is used. The construction specializes the log-Gamma trapezoid and positive last-item recurrence discussed in [the quadrature derivation](prefix.md). The one-sided scaling and all rounding in this implementation are explicit. It is a Python reference using only integer arithmetic for the bounds.

## Pathwise one-sided quadrature

Give each token an independent exponential clock of its integer rate $q_i$. The successive proposal law is their arrival order. Put $s$ equal to the sum remaining after deleting the $k-1$ heaviest rates. Conditional on any specific ordered path of length $k$, the time to its last arrival is $T=\sum_j E_j/\lambda_j$, where the independent $E_j$ have unit exponential law and $\lambda_j\ge s$ are the remaining rates before each draw. The sum $G=\sum_j E_j$ is Gamma with shape $k$ and rate one. Its normalized proportions are independent of $G$, as follows by changing variables from the independent exponentials to the sum and proportions. Thus $sT=AG$ for a random $0<A\le1$ independent of $G$. The path-conditional density in $x=\log(sT)$ is a mixture of translates of

$$
 f(x)=\exp(kx-\exp x)/\Gamma(k).
$$

For any translate the infinite trapezoid of step $h$ differs from one by at most
$$
 2\sec(1)^k/(\exp(2\pi/h)-1).
$$
Indeed the Fourier integral can be moved to imaginary height $+1$ or $-1$ to get exponential decay in either frequency direction. Its absolute integral on either shifted contour is $\sec(1)^k$, by substitution $u=e^x\cos(1)$. The vertical ends vanish exponentially at the left and superexponentially at the right. Poisson summation gives the bound by summing the nonzero frequencies $2\pi m/h$ geometrically. Translation changes only phases. Positive mixing preserves the bound.

Set
$$
 d=\lceil 7(k+b+7)/60\rceil,\quad h=\log(1+1/d),\quad \beta=2^{-b-5}.
$$
Since $\cos(1)\ge1/2$, $h\le1/d$, and $2\pi/h>6d\ge0.7(k+b+7)>(k+b+7)\log2$, the displayed error is less than $\beta$. **Multiply by $1-\beta$**. On every path the result is at most $(1-\beta)(1+\beta)\le1$. Dropping any positive grid terms retains a lower bound. Weighting the remaining terms by path probabilities and summing only paths with maximum index $i$ proves the separate one-sided bound on each increment.

## Why the finite grid has strict slack

Use indices from $l=-d(b+6)-k$ through $u=d\lceil\log_2(2(k+b+7))\rceil$, inclusive. The identity $(1+1/d)^d\ge2$ follows from the first two binomial terms.

* Each translated density on the interval of length $h$ preceding a node is at least $e^{-kh}$ times its node value. Summed over all paths, the omitted left mass is at most $e^{kh}\Pr(sT\le e^{lh})$. At least one arrival from outside the heaviest $k-1$ tokens is required. That group's first arrival has rate $s$, so the omitted sum is at most $e^{(l+k)h}\le 2^{-b-6}$.
* Every translated density is decreasing above $\log k$ since $A\le1$. Charge each omitted right term to its preceding interval. The total is at most $\Pr(G\ge e^{uh})\le 2^k\exp(-e^{uh}/2)\le2^{-b-7}$, using the Gamma moment generating function at $1/2$.

These two tail estimates are needed only for the total probability. The scaled, finite, exact-arithmetic rule therefore loses at most $2\beta+2^{-b-6}+2^{-b-7}<2^{-b}$. There is strict room for rounding, even for arbitrarily uneven input weights.

## Positive recurrence

At node $t=((d+1)/d)^j/s$, let $a_i=e^{-q_i t}$, $v_i=1-a_i$ and $c_i=q_i t\,a_i$. For the tokens preceding index $i$, let $B_r$ be the probability of exactly $r$ arrivals before $t$, and $W_r$ the log-time density of an arrival at $t$ with exactly $r$ earlier arrivals. Start with $B_0=1$ and zeros elsewhere. The density for maximum index $i$ is

$$
 (c_i B_{k-1}+v_i W_{k-2})\prod_{j>i}a_j.
$$

The arriving token is either $i$ itself, or a preceding token with $i$ already present. Every later index must still be absent. Append $i$ by
$$
 B'_r=a_iB_r+v_iB_{r-1},\qquad
 W'_r=a_iW_r+v_iW_{r-1}+c_i B_r,
$$
where negative indices are zero and the right side uses old rows. The implementation updates downward and stores only the necessary entries. It multiplies suffix survival factors from right to left. These operations are monotone in all supplied nonnegative quantities, so independent lower bounds and downward rounding are safe throughout.

## Integer enclosures

The denominator at working precision $p$ is $D=2^p$. Nodes are exact rational powers. The step uses the positive series $h=2\sum_{m\ge0}(2d+1)^{-2m-1}/(2m+1)$. Floor each term in units of $1/D$ and stop at its first zero. Shrink by $1-\beta$ and floor again.

For $x=q_i t$, compute $z=\lfloor Dx\rfloor$. The function `_clock` returns separate lower bounds on $e^{-x}$, $1-e^{-x}$ and $x e^{-x}$. If $z=0$, the first is at least $1-1/D$ and the others can be bounded by zero. If $z\ge pD$, the second is at least $1-1/D$ and the others can be bounded by zero.

Otherwise choose $r$ so $S=D2^r$ gives $0\le z/S\le1/2$. Evaluate the alternating series for $e^{-z/S}$ with integer interval bounds for each unsigned term at scale $S$, stopping at an upper term of one unit or less. The neglected remainder is at most one unit. The true reduced argument is within one unit above $z/S$, and the exponential's derivative has magnitude at most one there. Subtract two units from the lower bound and add one to the upper bound, clipping to the valid interval. Square $r$ times with directed rounding. The upper endpoint gives a lower bound for $1-e^{-x}$. Multiplying the lower endpoint by $z/D$ gives a lower bound for $xe^{-x}$.

Finally check the integer inequality $(D-\sum L_i)2^b\le D$. On failure, increase precision and repeat the same finite grid. For fixed inputs all bounds converge. In the Taylor recurrence each unsigned term width in units is at most half the preceding width plus two. There are $O(p+r)$ terms, since the integer upper endpoint at least halves up to a ceiling. Squaring amplifies the accumulated width by at most $2^r$ plus rounding, canceled by the extra $2^r$ in $S$. The resulting physical width is $O((p+r)/D)$. The finite positive recurrence and step bounds therefore converge to the scaled finite rule. Its strict slack ensures termination. For $k=1$ direct dyadic flooring suffices, and for $k=n$ the final increment is exactly one.

For $N=u-l+1$ nodes the positive recurrence needs $O(Nnk)$ arithmetic operations and $O(n+k)$ working integers. The clock enclosures, exact powers, preliminary sort and possible precision increases have additional costs. The bound is not a wall-clock or machine-word complexity claim.

## Reproduction

Run `python3 -B grid_check.py` to regenerate `grid.json`. The test uses an independent rational recursion on sets of already observed labels. It compares all 2,160 individual increments over 304 runs, including sizes through ten, 600-digit weight ratios, requested precisions through 83 bits, and every valid draw count for each test vector. A second ordered-permutation calculation checks 59 small references. Separate decimal endpoint checks exercise the exponential enclosures. None of these tests are required to trust a returned numerical tolerance. The proof and final integer check establish the bound.
