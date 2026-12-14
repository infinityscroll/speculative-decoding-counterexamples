# Optimal one-step verification for successive proposals

Research draft, 14 December 2026. This derivation and its reference implementations were developed with AI assistance. Independent mathematical review is still needed.

## Result

A target model gives a probability distribution $p$ over a finite vocabulary of size $V$. A draft model gives $q$. Draw $k$ distinct proposals $X_1,\ldots,X_k$ by removing each sampled token and renormalizing $q$. Keep their sampling order. A verifier must return one token $Y$ with marginal law $p$. A **hit** means $Y\in\{X_1,\ldots,X_k\}$.

Sort the $n$ positive draft weights by increasing $p_i/q_i$, breaking ties in any fixed order. Keep the original target masses, including those outside the draft support. Assume $1\le k\le n$. Write $H_i$ for the first $i$ supported tokens, $P_i=p(H_i)$, and
$$
 F_i=\Pr(X_1,\ldots,X_k\in H_i),\qquad 0\le i\le n.
$$
In particular $F_0=P_0=0$ and $F_n=1$.

**Theorem.** Given exact $F$, a randomized verifier attains
$$
 \alpha^*=1-\max_{0\le i\le n}(F_i-P_i).
$$
Given a nonnegative lower bound on each increment of $F$, with total missing mass $\eta$ after slope adjustment, it can instead attain hit probability at least $\alpha^*-\eta$. Both verifiers return exactly the target law. The second requires refinable bounds to make a randomized decision. For positive integer draft weights, the supplied lower-bound oracles achieve $\eta\le 2^{-b}$ at requested precision $b\ge1$. The implementation also accepts zero weights by removing them from the draft support.

The upper bound is immediate. When all proposals lie in $H_i$, at most $P_i$ probability mass can hit there. [Hu et al., Theorems 4 and 7 and §4.2](https://arxiv.org/pdf/2502.18779v2#page=5) already give the sorted-prefix characterization. The problem addressed here is how to **sample** a valid output starting from those prefix masses.

The probability statements assume independent fair random bits and exact arithmetic on the supplied laws. They concern membership for one next-token decision. They give no guarantee about the continuation length of an unbalanced draft tree, latency, or training quality.

## 1. Increasing slopes

Let $D_i=q(H_i)$ and $\Delta F_i=F_i-F_{i-1}$. The slopes $u_i=\Delta F_i/q_i$ are nondecreasing. Here is the adjacent comparison behind the successive-sampling result of Hu et al.

Give every supported token an independent exponential clock of rate $q_i$. The winner is proportional to its rate, and the remaining clocks restart by memorylessness. Thus the ordered arrivals implement successive sampling. For consecutive tokens $i,j$, let $S$ precede both, let $a=q_i$, $d=q_j$, and let $c$ be the total rate outside $S\cup\{i,j\}$. Compare the marginal contribution of adding $i$ to $S$ with that of adding $j$ to $S\cup\{i\}$, dividing each by its rate.

For $k=1$ both slopes equal one. If $|S|<k-1$, the first marginal is zero. Otherwise fix the clocks in $S$. Let $s,t$ be their $(k-1)$-st and $k$-th arrivals, using $t=\infty$ if needed. Put $J=\int_s^t e^{-(a+d+c)v}\,dv$. The first normalized marginal is
$$
 e^{-(d+c)s}\int_0^s e^{-av}\,dv + J .
$$
For the second, a sufficient event is that $j$ arrives before $s$ with no outside arrival before $s$, regardless of $i$. Another disjoint sufficient event is that $j$ arrives between $s$ and $t$ before $i$ and every outside token. This gives the lower bound
$$
 e^{-cs}\int_0^s e^{-dv}\,dv + J .
$$
The first expression is at most the second since $e^{-ds-av}\le e^{-dv}$ for $0\le v\le s$. Averaging proves the slope assertion.

## 2. Fit masses to the target

Use a cumulative vector $G$ with $G_0=0$, $0\le\Delta G_i\le\Delta F_i$, and nondecreasing $\Delta G_i/q_i$. For the exact verifier take $G=F$. Write $G_n=1-\eta$. Compute
$$
 R_i=\max_{0\le j\le i}(G_j-P_j),\quad A_i=P_i+R_i,\quad
 E_i=\min_{i\le j\le n}(A_j-G_j),\quad B_i=A_i-E_i .
$$
Set $m_i=B_i-B_{i-1}$ on the draft support, and $m_i=0$ elsewhere. The verifier will first select a proposal with unconditional masses $m_i$, leaving probability $\eta$ for an immediate fallback.

We have $B_0=0,\ B_n=G_n,\ B_i\ge G_i$. The slopes of $A$ are nondecreasing. If $R$ increases at $i$, then $A_i=G_i$. The slope into $i$ is at most $\Delta G_i/q_i$ and the next slope at least $\Delta G_{i+1}/q_{i+1}$. Otherwise the slope into $i$ is the original target ratio, while its successor can only increase from the original ratio. The second pass preserves this order. If $E$ increases at $i+1$, then $B_i=G_i$ and the same adjacent comparison works. Otherwise the next slope is unchanged from $A$ and the preceding one can only decrease. Thus $m_i/q_i$ are sorted and nonnegative, since $B_1\ge G_1\ge0$.

The first pass adds total mass $R_n$ and the second only removes mass, so $\sum_i(m_i-p_i)_+\le R_n$. Conversely any prefix with $G_i-P_i=R_n$ has $B_i-P_i\ge R_n$. Hence
$$
 \sum_i(m_i-p_i)_+=R_n,\qquad
 \sum_i\min(m_i,p_i)=1-\eta-R_n.
$$

## 3. Draw a partition without enumerating partitions

Use the horizontal coordinate $D_i$. Start with the slopes $m_i/q_i$ as consecutive constant blocks. Cut permanently at each index where the slack $B_i-G_i$ is zero. During rounding, $B$ denotes the current cumulative masses. Inside any constant block the slack is concave in $D$, since $G$ has nondecreasing slopes. Checking both endpoints therefore suffices.

The leftmost unprocessed block starts at a tight cut. If its right cut is also tight, emit it permanently. Otherwise consider the first two blocks, of masses $l,h$ and slopes $v\le z$, with slack $s>0$ between them. Merge equal slopes. For unequal slopes there are two moves.

* Move $a=lh(z-v)/(l+h)$ mass to the left, equalizing the slopes.
* Move $b$ mass to the right, where $b=s$ unless the second block reaches the next slope $z'$ first. In that case $b=h(z'-z)$. Merge any resulting tie or emit the newly tight first block.

Use probabilities $b/(a+b)$ and $a/(a+b)$, respectively, so every original index preserves its current slope in conditional expectation. Endpoints away from the shared cut are unchanged. The shared slack stays nonnegative. Concavity preserves feasibility inside the blocks. Slopes cannot reverse across permanent cuts, since at a tight cut feasibility bounds the neighboring slopes by the corresponding slopes of $G$. A tie already present to the right can be merged before attempting a move.

Every step emits or merges a block. A stack implements the procedure in $O(n)$ operations. For a terminal block $I=H_r\setminus H_l$, both endpoints are tight, so its common slope is
$$
 v_I=\frac{G_r-G_l}{q(I)} .
$$
The partition can be drawn independently of the proposals. Equivalently, at initial tight cuts one may defer sampling each segment until needed. Only the segment containing the largest observed index is queried in the certified implementation. This has the same distribution as independent rounding of all segments in advance.

## 4. Select proportionally inside the last occupied block

For a fixed partition use the block $I=H_r\setminus H_l$ containing the largest observed index. Put $P=H_l$, $H=P\cup I$, $O=H_n\setminus H$. This block wins exactly on the event $E$ that the tuple lies in $H$ and meets $I$. Its probability is $f_I=F_r-F_l$. We need an observed token in $I$ with conditional law $q_i/q(I)$ given $E$. Simply taking the first observed member can be biased because the remaining draws must avoid $O$.

Let $X_a=i$ be the first member of $I$, and $T_s$ the time of arrival $s$. Independently draw a candidate $j$ proportional to $q_j$ on $I$. Keep $i$, switching to $j$ only when all three conditions hold.

1. $q_j>q_i$ and $X_b=j$ for some $b>a$.
2. The next arrival after the tuple exists and lies in $O$.
3. The delay from slowing the clock of $j$ after $T_a$ crosses that next arrival,
$$
 T_{k+1}-T_b < (q_j/q_i-1)(T_b-T_a).
$$

If $O$ is empty no switch is needed. The next arrival and times are auxiliary randomness. The verifier needs no model evaluations for them.

**Balance proof.** Fix a possible prefix of length $a-1$ in $P$, before conditioning on $E$. Let $S$ be the remaining total rate and $L_i$ the probability the remaining $k-a$ draws stay in $H$ after $i$ wins next. The surviving mass for first member $i$ is $q_iL_i/S$.

For $q_j>q_i$, couple the experiments after wins of $i$ and $j$. In the first, replace the remaining clock of $j$ by one for $i$, multiplying its residual time by $q_j/q_i$. This gives exactly the second experiment. Delaying one inside clock cannot turn a failure into success. It turns success into failure precisely when the delayed clock was selected, the next unselected arrival was outside, and the delay passes that arrival. Thus the probability of success and displacement, given an initial win by $i$, is $L_i-L_j$. Equal rates give equal survival probabilities by symmetry. Including the candidate draw, the unconditional flow after the fixed prefix is
$$
 M_{ij}=\frac{q_iq_j}{S q(I)}(L_i-L_j)_+ .
$$
The resulting mass at $i$ is
$$
 \frac{q_iL_i}{S}+\sum_{j\in I}(M_{ji}-M_{ij})
 =\frac{q_i}{q(I)}\sum_{j\in I}\frac{q_j L_j}{S}.
$$
Normalization gives the required law, which survives averaging over the disjoint possible prefixes.

**Computing the switch from the ordered tuple.** Conditional on the observed order, the gaps $T_s-T_{s-1}$ are independent exponentials of rates $\lambda_s=1-\sum_{t<s}q_{X_t}$. This follows by factoring the successive joint densities of the winner and gap. The next label is outside with probability $q(O)/\lambda_{k+1}$, independently of the gaps. Skip this step when $q(O)=0$.

Set $c=q_j/q_i-1>0$. The third condition compares the time to finish two independent chains of exponential stages. The late chain has rates $\lambda_{b+1},\ldots,\lambda_{k+1}$, the early chain $\lambda_{a+1}/c,\ldots,\lambda_b/c$. We require the late chain to finish first. For present rates $u,v$ respectively, advance the late chain with probability $u/(u+v)$ and otherwise the early one. Memorylessness proves the recursion. The boundary values are one for a finished late chain and zero for a finished early chain. This gives the exact probability with $O(k^2)$ arithmetic operations and $O(k)$ scratch entries per candidate. The certified implementation draws one candidate by assigning disjoint intervals only to eligible observed tokens. The remaining interval keeps $i$. Common rescaling of all rates does not affect the race.

## 5. Thin, clip, and complete the law

Write $g_I=G_r-G_l$. The winning block has $f_I>0$ almost surely. Keep it with probability $g_I/f_I$, independently of the within-block selection conditional on the block. For $G=F$ this always succeeds. The selected mass at token $i\in I$, given a fixed partition before drawing the tuple, is
$$
 f_I\frac{g_I}{f_I}\frac{q_i}{q(I)}=q_i v_I.
$$
Averaging the rounding from §3 gives $m_i$. Keep that token with probability $\min(1,p_i/m_i)$ on its positive-mass events. On **either** rejection, draw from the normalized fallback vector $(p_i-m_i)_+$ over the entire vocabulary. A zero fallback total requires no draw. The unconditional output law is $p$ by construction.

The reserved hit mass is $1-\eta-R_n$. Since $G_i\le F_i$, it is at least $\alpha^*-\eta$. Fallback may add hits. For $G=F$ the upper bound forces equality. For an approximate plan, the code reports the reserved mass as its guarantee.

## 6. Certified lower increments

The oracle contract at precision $s$ is a vector $0\le L_i\le\Delta F_i$ with $1-\sum_i L_i\le2^{-s}$. In `certified.py`, `propto` requests $s=b+1$, then sets
$$
 t_i=\max_{j\le i} 2^{-s}\left\lfloor 2^s L_j/q_j\right\rfloor,\qquad
 \Delta G_i=q_i t_i.
$$
By §1 each term in the maximum is at most $u_i$. Also $\Delta G_i\ge L_i-q_i2^{-s}$, so $\eta\le2^{1-s}=2^{-b}$. The construction needs downward bounds **per increment**. Checking the total alone would not certify an arbitrary oracle.

For one draw the increments are exact. For two draws the pair mass for distinct $i,j$ is $q_i a_j+q_j a_i$ with $a_i=q_i/(1-q_i)$. Round each $a_i$ down on a common dyadic scale of denominator $D$, then sum the pairs when their later index enters the prefix. Total loss is at most $\sum_i(1-q_i)/D\le n/D$, covered by the chosen precision.

For three draws, the probability of first seeing the unordered pair $i,j$ and then a distinct token $t$ equals $q_t C_{ij}$, with
$$
 C_{ij}=a_i a_j\left(1+\frac1{1-q_i-q_j}\right).
$$
This follows by adding the two orders of the pair and dividing by the remaining mass. `cubic.py` processes every pair touching the two heaviest tokens explicitly. For other pairs $a_i,a_j\le 1/2$, and
$$
 C_{ij}=a_i a_j+\sum_{u\ge1}
 [a_i^u(1+a_i)][a_j^u(1+a_j)] .
$$
Indeed $1-q_i-q_j=(1-q_i)(1-q_j)(1-a_i a_j)$. The relative tail after $L$ powers is at most $4^{-L}$.

To gather the increment at a newly added index $i$, count earlier pairs with third token $i$, and pairs $j,i$ with third token in the earlier prefix except $j$. For each separable feature $\phi$, the latter sum uses $\phi_i\sum_{j<i}(D_{i-1}-q_j)\phi_j$. On appending $i$, update the weighted sum by adding $q_i\sum_{j<i}\phi_j+D_{i-1}\phi_i$. Heavy tokens have zero light features. Every term counted has nonnegative weight. Flooring coefficients and features gives lower bounds. Increasing the precision and number of powers converges from below, and the final total is checked with integers.

For general $k$, [GRID.md](GRID.md) proves the oracle contract for `grid.py`. The main observation is that conditional on an ordered path the logarithm of the last arrival time is a mixture of translates of a log-Gamma density. The infinite log-grid has a uniform multiplicative upper error on every path. Shrinking it by a common factor and discarding positive terms produces one-sided masses for every maximum index simultaneously. A positive recurrence and integer enclosures preserve that direction under rounding. The analytic estimate uses the log-Gamma quadrature bound in [McLean, Theorems 1–2](https://arxiv.org/pdf/1606.00123#page=5).

## 7. Making the thinning decision exactly

The initial $g_I$ stays fixed. Generate an independent uniform $U$ in binary and decide $Uf_I<g_I$. If $g_I=0$, reject. If the initial missing mass is zero, accept every possible winning block. Otherwise, at precision $b_l=b+l(\operatorname{bitlength}(n)+12)$, recompute the lower prefix vector $G^{(l)}$ as needed. Its block increment $a_l$ encloses the unknown probability in
$$
 a_l\le f_I\le a_l+1-G^{(l)}_n .
$$
No nesting of the successive enclosures is required. With $64(l+1)$ bits of $U$, multiply the corresponding lower endpoints and upper endpoints. Decide when the entire product interval is on one side of $g_I$, and refine otherwise. Dyadic endpoint conventions have probability zero. This is `Plan.thin`.

The product interval has width at most $2^{-b_l}+2^{-64(l+1)} f_I$. An unresolved comparison therefore requires the actual $Uf_I$ to be within that distance of $g_I$. Conditional on a fixed partition, the winning probabilities are $f_I$, totaling one. Averaging the uniform bound over those blocks, the probability of still needing refinement after level $l$ is at most
$$
 \min\{1,\ 2n\,2^{-b_l}+2\,2^{-64(l+1)}\}.
$$
This proves almost sure termination and a geometrically decreasing tail after the first comparison. Each refinement changes the enclosure only. It never changes the original plan, block, or uniform variate. A timeout followed by unconditional fallback is outside this proof.

## 8. Costs and implementation limits

Sorting takes $O(V\log V)$ comparisons. With exact prefix masses available, both target fitting and a stack draw of the partition are linear. Given prefix sums, the one-candidate race costs $O(k^2)$ arithmetic operations. The small reference `exact.py` deliberately enumerates subsets for $F$, copies tuples during branching, and evaluates every eligible candidate. Its implementation is for validation. The subset recurrence adds a final token $i$ to a set $S\setminus\{i\}$ with probability $q_i/(1-q(S\setminus\{i\}))$, summing over $i\in S$.

For the general oracle, [GRID.md](GRID.md) gives $N=O((k+s)(s+\log(k+s)))$ grid nodes at requested precision $s\ge1$, with $O(Nnk)$ recurrence operations per precision attempt. One can bound working precision as follows. At $D=2^p$, the clock enclosures there have absolute errors $O(p^2/D)$, including multiplication by a clock argument below $p$ and the exponentially small tail above $p$. For one grid node put $\delta=O(p^2/D)$, including downward product rounding. The count recurrence has coefficients summing to one, with counts bounded by one, so its maximum error after $n$ tokens is $O(n\delta)$. A density entry is at most $n$, by summing at most one contribution per possible last token. Its maximum error increases at each token by at most the previous count error plus $O(n\delta)$, hence is $O(n^2\delta)$. The suffix products have error $O(n\delta)$. The total error across indices and nodes, including the downward step series, is $O(N n^3 p^2/2^p)$. The strict slack in the real grid therefore suffices at $p=O(s+\log(nN+1))$. The geometric precision increases in `grid.py` preserve a polynomial bound in these parameters. The triple oracle also has polynomial cost in precision after the vocabulary factor. Its light features have magnitude at most one and accumulative absolute flooring error at most two units per feature by the factor $a_i\le1/2$.

Consequently the certified construction uses expected $V\,\mathrm{poly}(k,b,\log(V+1))$ arithmetic operations including preparation and refinement, counting an operation on an integer or rational and a rational coin as unit operations. The tail bound in §7 absorbs polynomial growth with refinement level. These are arithmetic counts. Integer lengths, denominator growth, division, greatest common divisors, and random-bit consumption matter in practice. There is no worst-case time bound for the adaptive random comparison.

`certified.py` takes integer weights and uses rational thresholds. `integerize` preserves the exact ratios of the finite binary64 values supplied to it. It cannot restore probabilities lost in a prior softmax, truncation or underflow. The proposals must follow the same law as the weights passed to the verifier. Neither independent draws with replacement nor deterministic top-k selection obeys this law in general.

## Related work

[Hu et al.](https://arxiv.org/pdf/2502.18779v2#page=6) distinguish successive sampling from conditional Poisson sampling. [Global Resolution, Appendix S](https://arxiv.org/pdf/2511.15898#page=33) discusses extending a convex solver to sampling without replacement. The use of random ordered groups also has precedent in auction theory. [Cai, Daskalakis and Weinberg, §3, Theorem 5 and Corollary 2](https://arxiv.org/pdf/1112.4572#page=11) construct mixtures of hierarchical allocations for symmetric independent bidders. [Kleiner, Moldovanu and Strack](https://doi.org/10.3982/ECTA18312) study extreme points under majorization. The successive-sampling setting here requires accounting for how the identity of an earlier selected token changes the probabilities of later ones. Section 4 gives that correction. This document makes no priority claim.
