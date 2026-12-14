# How to group tokens without changing the target distribution

Let $p$ be the target and $q$ the draft distribution. The input is an ordered list of $k$ distinct tokens drawn by successive sampling (SS). There must be at least $k$ positive draft weights. A hit means that the output belongs to the original list. The argument below assumes exact arithmetic and independent auxiliary randomness.

The [selective replacement construction](PROOF.md) gives a convenient intermediate sampling law. Keep $h$ large draft labels as singletons that cannot recur. Call them heavy. All other labels, called light, may now recur. Before looking at the proposals, fix the heavy set and a grid size $M$. The implementation takes the largest positive draft weights with ties resolved by original index.

## 1. Generate a mixed list from the actual drafts

If $U$ is the set already consumed from the SS list, assign weight $1-q(U)$ to consuming the next unused draft and weight $q_i$ to repeating each previously consumed light token $i$. A repeat does not consume another draft. The total is one minus the mass of the consumed heavy tokens. The conditional law of an unused draft is proportional to $q$ on the unseen tokens, giving the desired transition. All resulting occurrences still point to original drafts.

## 2. Split a light token between two ratios

For a light token with $q_i>0$ put $w=p_i+q_i$, $j=\lfloor M p_i/w\rfloor$ and $f=M p_i/w-j$. Split $w$ between indices $j$ and $j+1$ with weights $w(1-f)$ and $wf$. For the portion $w_r$ at index $r$, give it target and draft masses

$$
p_{ir}=w_r r/M, \qquad q_{ir}=w_r(1-r/M).
$$

These sum to the original $p_i$ and $q_i$ respectively. Index $M$ has zero draft mass and can receive any target-only token. Each heavy token has a private group containing its original pair. Summing within groups gives weights $P_g,Q_g$.

**Mark every light occurrence independently**, even when a token repeats. Give token $i$ mark $g$ with probability $q_{ig}/q_i$. Future eligible weights depend only on which heavy labels arrived. Thus the group sequence has the same mixed law on $(Q_g)$, with heavy singleton groups removed on use and light groups always eligible. Conditional on the entire group sequence, the original token at any chosen occurrence of light group $g$ has law $q_{ig}/Q_g$. This follows by factoring the path probability into the group transitions and the per-occurrence conditional weights. Reusing the mark of an earlier occurrence would break this argument.

## 3. Select using groups and return the original token

There are at most $M+h$ groups of positive draft mass. Apply sections 2–4 of the [mixed proof](PROOF.md) to these groups, sorted by increasing $P_g/Q_g$. If there are fewer than $k$ groups, at least one has positive repeatable mass. The auxiliary construction only needs $k$ possible arrivals. Comparisons with SS on the **group** vocabulary are unnecessary.

Let $b_g$ be the probability the block sampler offers group $g$ before clipping. Keep an offer with probability $\min(1,P_g/b_g)$ and use the first occurrence of that group to return its original token. Write $u_g=\min(P_g,b_g)$. Given the groups, the choice of offer and clip decision do not inspect the identities within a light group. The unconditional kept mass at token $i$ is therefore

$$
a_i=\sum_{g:Q_g>0}u_g q_{ig}/Q_g \leq p_i.
$$

The inequality holds termwise since $p_{ig}/q_{ig}=P_g/Q_g$ for every positive draft portion in a group. On rejection draw from the full residual $(p_i-a_i)$ normalized to sum to one. This returns exactly $p$. Every kept offer is a hit, and the fallback can hit too. With $G(S)$ the probability all mixed group labels fall in $S$, the floor is

$$
V=\sum_g u_g=1-\max_{\text{prefix }S}(G(S)-P(S)).
$$

For three draws the prefix calculation uses a cubic in the total light mass with coefficients built from heavy singletons and pairs. It needs $O(M+h^2)$ arithmetic after ordering the groups. Creating the histogram reads all original coordinates. A heap can find the heavy labels in $O(n\log(h+2))$ comparisons. The rational reference sorts to simplify checking. None of these operation counts measure end-to-end latency.

## 4. Bound the loss relative to uncompressed SS

Choose a maximizing prefix $S$. Let $x_i=\sum_{g\in S}q_{ig}$ and put $t_i=x_i/q_i$ for positive draft weights, otherwise zero. Imagine a random subset $T$ of original tokens with independent inclusion probabilities $t_i$, independent of the input and verifier. Its expected target mass is $D=\sum_i p_i t_i$.

For any fixed $T$, a hit must fail on at least the excess of the probability that all SS proposals lie in $T$ over $p(T)$. Average this inequality over $T$. Each distinct SS path acquires factor $\prod_i t_i$ over its members. Its unmarked probability is at least its mixed probability because the mixed sampler removes less mass at each step. Hence the averaged all-inside probability is at least $B$, the mixed mass with every mark in $S$ and **all underlying tokens distinct**. It follows that

$$
V \leq \Pr(\text{hit}) \leq \alpha_{SS} \leq \min(1,1-B+D).
$$

In the mixed prefix polynomial replace light power $L^r$ by $r!$ times the degree-$r$ elementary symmetric polynomial in the light $x_i$. Only distinct identities contribute. The heavy labels are already distinct and wholly inside or outside. This evaluates $B$. The untruncated upper bound exceeds $V$ by $(G(S)-B)+(D-P(S))$. The first term counts collisions. The second is nonnegative since any split between membership and exclusion puts the lower target-to-draft ratio inside first. [Plan.check_cut](grouped.py) implements this bound on small rational cases.

## 5. Check the saved large inputs

[fixtures.py](fixtures.py) uses a different upper bound for the original SS optimum, supplied by [the full reference computation](../verifier/REPLAY.md). The smaller grouped floor is enclosed separately. Convert each binary64 vector to proportional integers by clearing powers of two. Let the integer totals be $A$ and $B$. Write $a$ for an integer target weight times $B$, and $d$ for an integer draft weight times $A$. For $d>0$ use Euclidean division $Ma=j(a+d)+r$. In units of $1/(MAB)$ the two target contributions are $j(a+d-r)$ and $(j+1)r$. The draft contributions are $(M-j)(a+d-r)$ and $(M-j-1)r$.

The result is an exact integer histogram. The coefficient enclosures from [the mixed proof](PROOF.md) use the designated heavy singleton ranks, even when a light group has more mass than a heavy token. Subtracting the grouped lower bound from the saved full-law upper bound gives the reported maximum loss. No rounded native output enters that calculation.
