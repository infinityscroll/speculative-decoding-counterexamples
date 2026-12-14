# Evaluating successive draft proposals

AI-generated research draft for independent review, 14 December 2026. There is no priority claim. The error statements concern real arithmetic. The [implementation note](GRID.md) describes the additional steps for one-sided integer bounds.

## The problem

Draw k distinct tokens successively with probabilities proportional to the remaining draft weights q. Normalize weights to sum to one. Write Qₖ(H) for the probability all k land in H. Given target p, [Hu et al., Theorems 4 and 7, §4.2](https://arxiv.org/pdf/2502.18779v2#page=6) give the best possible probability that the target output belongs to the proposal set,

    α* = 1 − max_H (Qₖ(H) − p(H)).

It suffices to consider the empty set and prefixes in descending qᵢ/pᵢ order. A zero target mass sorts first. Tokens with qᵢ=0 can be excluded without changing the maximum. Keep the original p mass on the retained alphabet. A simultaneous additive ε bound on all prefix probabilities gives the same bound on α* since taking the maximum is 1-Lipschitz in the supremum norm. The two algorithms below work in any supplied prefix order.

## Three draws in one scan after sorting

Let m be the draft mass of a prefix H and xᵢ=qᵢ. For any two distinct members i,j, put aᵢ=xᵢ/(1−xᵢ) and

    cᵢⱼ = aᵢ aⱼ [1 + 1/(1−xᵢ−xⱼ)].
    Q₃(H) = Σ_{i<j in H} cᵢⱼ (m−xᵢ−xⱼ).

Indeed the probability of first drawing i and j in either order is xᵢxⱼ[1/(1−xᵢ) + 1/(1−xⱼ)]. The third draw lands in H with probability (m−xᵢ−xⱼ)/(1−xᵢ−xⱼ). Multiplication gives the displayed terms.

Handle pairs involving either of the two heaviest items directly, in linear time. For any pair of remaining items,

    1−xᵢ−xⱼ = (1−xᵢ)(1−xⱼ)(1−aᵢaⱼ).
    cᵢⱼ ≈ aᵢ aⱼ + Σ_{d=1}^L [aᵢ^d/(1−xᵢ)] [aⱼ^d/(1−xⱼ)].

The second term approximates just the rational term by a geometric series, underestimating that term by a fraction (aᵢaⱼ)^L. Since two other items are at least as heavy as both of these, u=xᵢ+xⱼ≤1/2. Then aᵢaⱼ = xᵢxⱼ/(1−u+xᵢxⱼ) ≤ (u/(2−u))² ≤ 1/9. The largest product ρ of two distinct light-item odds gives a sharper bound. Use L=ceil(log(ε/2)/log ρ) when two such items exist. Nonnegativity implies

    (1−ε/2) Q₃(H) ≤ approximate Q₃(H) ≤ Q₃(H)

for every H at once. Consequently the approximate optimal acceptance is an upper estimate with additive truncation error at most ε/2. This is a relative estimate on the set probability. No lower bound on the smallest draft mass enters L.

For each rank-one term let φᵢ denote its factor, zero on the two heaviest items. Maintain M=Σ φⱼ and W=Σ φⱼ(m−xⱼ) in the old prefix. Maintain also the sum C of approximate pair coefficients and the current approximate Q₃. Appending i increases Q₃ by xᵢC for existing pairs and φᵢW per factor for new light pairs. Increase C by φᵢM per factor. Then update W by xᵢM+mφᵢ and M by φᵢ, using old values. Add the two corresponding direct contributions for heavy pairs when their later endpoint joins. The code accumulates masses avoiding subtraction of nearly equal values. The last probability is exactly one. Time is O(V(1+L)) after sorting, storage O(V+L) including all V outputs. The floating implementation restricts the supported mass range and uses compensated sums.

## A common quadrature for arbitrary k

The use of an exponential race, an integral and a reward-sorted dynamic program has substantial precedent. See [Jolly and Xavier, §5](https://arxiv.org/pdf/2607.11146#page=10) and [the independent chip model analysis](https://arxiv.org/pdf/2610.06028). We use a different quadrature from the former paper and transfer the classical log-Gamma estimate of [McLean, Theorem 1](https://arxiv.org/pdf/1606.00123#page=5) to the ordered paths of the race.

Attach independent exponential clocks of rates qᵢ. Their first k labels in order have the successive law. Put s equal to the mass excluding the k−1 largest weights. Conditional on any fixed ordered path, the k gaps to the kth arrival T are independent exponentials of rates λⱼ between s and 1, by memorylessness and independence of winning label and waiting time. Write each gap as Eⱼ/λⱼ for independent unit exponentials. The sum G of Eⱼ is Gamma(k,1), independent of their normalized proportions. Thus T=AG with A a random convex combination of 1/λⱼ, independent of G.

For the density in x=log(sT), each path is a mixture of translates of f_b(x)=exp(bx−exp x)/Γ(b) with b=k. At any translate the infinite trapezoid with spacing h differs from the integral by at most

    2 sec(θ)^b / (exp(2πθ/h)−1),   0<θ<π/2.

For completeness, shift the Fourier integral to imaginary part ±θ, choosing the sign for exponential decay. The L¹ norm of the shifted density is sec(θ)^b by substituting exp(x) cos(θ). Vertical ends vanish by exponential decay on the left and superexponential decay on the right. Poisson summation and the geometric sum of the bounds at nonzero multiples of 2π/h give the formula. Translation changes only phases. The same estimate sums over paths with their probability weights.

For 0<ε≤1 take θ=1 and use integer nodes lo through hi inclusive with

    h  = 6.28 / (log(8/ε) + b log sec(1))
    lo = floor(log(ε/4)/h) − b
    hi = ceil(log(2(b log 2 + log(4/ε)))/h).

The infinite-rule error is at most 2ε/(8−ε). For the left truncation, on the preceding interval of length h each density is at least exp(−bh) times its value at the grid point. Thus the omitted left sum is at most exp(bh) Pr(sT ≤ exp(lo h)). Unconditionally at least one of the items outside the k−1 heaviest must ring by T. Their minimum has rate s, so this probability is at most exp(lo h). The bound applies to the whole mixture, without conditioning on a rare ordered path. On the right every translate is decreasing past log b because sA≤1. Charge each omitted term to its preceding interval. Since sT≤G, the omitted mass is at most 2^b exp(−exp(hi h)/2), by the Gamma moment generating function at 1/2. Each tail costs at most ε/4. The sum of the three error bounds is below ε.

In fact summing absolute path errors still gives at most ε. Apply the infinite estimate to each conditional path, then sum the positive omitted tails over all paths. Every prefix picks a subset of those paths. The node count is independent of the ratio of the largest and smallest weights, although the physical times depend on s.

At t=exp(jh)/s, let B[d] be the prefix probability of d arrivals before t. Let W[d] be the density in log time of one arrival at t with exactly d earlier prefix arrivals, excluding any outside restriction. Initialize B[0]=1 and all other entries to zero. For z=qᵢt, a=exp(−z), v=1−a, update in descending d using old values and zeros for negative indices.

    W'[d] = a W[d] + v W[d−1] + za B[d]
    B'[d] = a B[d] + v B[d−1]

The three cases for W are a later clock, an earlier clock, and the arriving clock itself. Multiply W[k−1] by exp(−t times remaining outside mass) for the prefix contribution, sum over nodes and multiply by h. This gives O(VkN) arithmetic for N nodes with O(V+k) memory. The bound concerns arithmetic operations including elementary functions. It is not a claim about bit complexity.
