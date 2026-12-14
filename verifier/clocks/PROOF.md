# Selecting a proposed token from one flat block

## Claim and assumptions

Let a finite set of tokens have nonnegative weights $q_r$. Remove zero-weight tokens. Write $q_A=\sum_{r\in A}q_r$. Partition the remaining support into $P,B,O$ and put $H=P\cup B$. Assume $q_B>0$ and $1\le k\le |H|$. Let $X_1,\ldots,X_k$ be successive draws, removing each chosen token and renormalizing the remaining weights. Condition on the event $E$ that every draw lies in $H$ and at least one lies in $B$.

There is a randomized rule on the observed ordered tuple that always returns a member of the tuple in $B$ and has conditional marginal $q_i/q_B$ for each $i\in B$. The claim is conditional on $E$, and even holds after fixing any possible ordered prefix strictly before the first member of $B$. It concerns the selection inside one block. The construction of blocks and the choice among them require a separate argument.

## Rule

Use independent exponential clocks of rates $q_r$. Their order has the stipulated successive law, since the first winner has probability proportional to its rate and the residual clocks after each arrival retain their independent exponential laws. Denote arrival times by $T_a$, starting at $T_0=0$. Given the observed ordered tuple, the gaps $G_a=T_a-T_{a-1}$ are independent exponentials with rates
$$
\lambda_a=\sum_r q_r-\sum_{h<a} q_{X_h}.
$$
This follows by factoring the density of a specified sequence of winners and gaps into the product of winner probabilities and exponential gap densities. The same formula applies to the next gap if any tokens remain. Its winner has probabilities proportional to the remaining rates, independently of all these gaps.

Let $X_a=i$ be the first token in $B$. Draw a candidate $j$ independently with probabilities $q_j/q_B$. Keep $i$ unless all the following occur.

1. $q_j>q_i$ and $X_b=j$ for some $b>a$.
2. The next arrival after the tuple exists and lies in $O$.
3. Delaying the residual clock of $j$ from time $T_a$ moves it past the next arrival, so
$$
T_{k+1}-T_b < (q_j/q_i-1)(T_b-T_a).
$$

If they all occur, return $j$. When $q_O=0$, always keep $i$. This also covers the case where no clock remains. The strict inequality is immaterial on continuous ties. Equal-weight candidates stay put.

The rule can sample the required randomness conditionally from the tuple. Only the gaps after $a$ through $k+1$ are required. Instead of drawing the next label one can draw a Bernoulli with parameter $q_O/\lambda_{k+1}$. For an implementation using only observed tokens, condition on these same simulated gaps and the Bernoulli outcome. Give each qualifying observed $j$ a disjoint interval of length $q_j/q_B$ on a single uniform draw. Return $i$ on the remainder. This is the same categorical law after integrating out the unobserved candidate. It takes $O(k)$ work given the block totals and total weight.

## Proof by flow balance

Fix an admissible ordered prefix in $P$ of length $a-1$. The remaining total is $S=\lambda_a$. Work conditionally on this prefix having occurred before conditioning on the winner at $a$ or on future success. Let $F_i$ be the probability of the remaining $k-a$ winners all belonging to $H$, given that $i\in B$ wins at $a$. The surviving mass for first block member $i$ is $q_i F_i/S$.

Suppose $q_j>q_i$. After $i$ wins, all other residual clocks are independent exponentials. Couple to the experiment in which $j$ wins instead by replacing the remaining clock of $j$ with one for $i$. Multiply its residual time by $q_j/q_i$. The replacement has rate $q_i$ and remains independent of the other clocks. Every other clock is untouched, so the two experiments give the required conditional laws.

This coupling delays one inside clock. It cannot convert a failure into a success. Given success in the first experiment, it causes failure in the second exactly when the delayed clock was among the selected suffix, the next clock was outside, and the delay moves the inside clock past that next clock. Only one previously unselected clock can enter the suffix. Thus the joint probability of success and displacement, conditional on winner $i$, is $F_i-F_j$. Conditional on success the displacement probability is $(F_i-F_j)/F_i$. The distinction matters when converting to flow.

Equal weights imply equal success probabilities by relabeling. Exchanging the roles proves that the outgoing mass from $i$ to any $j$, including the independent candidate draw, is
$$
M_{ij}=\frac{q_i q_j}{S q_B}(F_i-F_j)_+.
$$
Consequently the surviving mass ending at $i$ equals
$$
\frac{q_i F_i}{S}+\sum_{j\in B}(M_{ji}-M_{ij})
=\frac{q_i}{q_B}\sum_{j\in B}\frac{q_j F_j}{S}.
$$
The sum on the right is exactly the probability after the fixed prefix that the next label is in $B$ and the suffix succeeds. Normalizing gives $q_i/q_B$. Mixing over the disjoint choices of the prefix gives the claim.

## Exact tuple probabilities

For $c=q_j/q_i-1>0$, compare an early chain of exponential stages with rates $\lambda_{a+1}/c,\ldots,\lambda_b/c$ to a late chain with rates $\lambda_{b+1},\ldots,\lambda_{k+1}$. The event of interest is the late chain finishing first. With current original rates $A,B'$, advance the early chain with probability $A/(A+cB')$, or the late one with probability $cB'/(A+cB')$. The terminal values are zero when the early chain finishes and one when the late chain finishes. Multiplying this race probability by $(q_j/q_B)(q_O/\lambda_{k+1})$ gives the probability of output $j$ on the given successful tuple. The implementation uses one row of memory.

For a separate check, all early rates are distinct because only positive-rate clocks win. Writing $A$ for the list of original early rates and $L$ for the list of late rates, the same race probability is
$$
\sum_{a'\in A}
\left(\prod_{x\in A\setminus\{a'\}}\frac{x}{x-a'}\right)
\left(\prod_{y\in L}\frac{cy}{a'+cy}\right).
$$
The first product is the coefficient of the exponential term in the survival function of the sum of early exponentials, obtained by partial fractions of the product of their Laplace transforms. The second product integrates that exponential over the late sum. This is an independent rational cross-check and can suffer cancellation in floating point.

## Exact checks and counterexamples to modified rules

Run `python3 -B check.py` and `python3 -B negative_controls.py`. Every computation uses integer or rational arithmetic. The tests cover all assignments of up to five labeled tokens to the three sets for three weight patterns, plus random and adversarial cases. The 2,976 test runs include repeated instances where those patterns coincide. They cover 60,166 successful tuples, 11,615 ordered prefixes, 19,262 ordered pair-flow identities and 14,643 comparisons of the two clock calculations. The uncorrected first-block rule was biased on 615 test runs. See `summary.json` and `examples.json`.

In a four-token example with $q=(1,2,1,1)$, $P=\{2\}$, $B=\{0,1\}$, and $k=2$, the success probability is $17/30$. The first block token is 0 with conditional probability $6/17$. The corrected probability is $1/3$. Dropping the outside-winner check instead gives $16/51$, and scaling the candidate clock from time zero instead of the first block arrival gives $115/357$. These two negative controls are recorded in `negative.json`.
