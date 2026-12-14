# Selective replacement for one-step speculative verification

Research draft developed with AI assistance. Independent review is pending.

## Statement

Let $p$ and $q$ be discrete target and proposal laws. Let $1\le k\le n=|\operatorname{supp}(q)|$. The input is a list of $k$ distinct tokens drawn successively from $q$, removing each chosen token and renormalizing. A verifier returns one token with marginal law $p$. A hit means it belongs to the input list.

Designate an arbitrary set $D$ of $h$ supported tokens as **heavy** before seeing the input. All other supported tokens are **light**. Consider an auxiliary law that deletes each heavy token on arrival while leaving light tokens eligible every time. This interpolates between independent draws and successive sampling (SS).

Order the supported tokens by increasing $p_i/q_i$, with fixed tie breaking. Let $H_r$ be the first $r$ and $P_r=p(H_r)$, retaining the original target masses. For $0\le r\le n$, let $G_r$ and $F_r$ be the probabilities that all $k$ arrivals belong to $H_r$ under the auxiliary law and SS, respectively.

**Claim.** The maximum possible hit probability under the auxiliary law is
$$
 \alpha_D=1-\max_r(G_r-P_r).
$$
There is a randomized verifier for actual SS inputs with exact output law $p$ and hit probability at least $\alpha_D$. This floor increases weakly as tokens are added to $D$. For $k\ge2$ the floor equals the SS optimum if and only if at least one maximum-deficit prefix is the entire support or contains only heavy tokens. The empty prefix counts. For $k=1$ all choices agree.

For $k=3$, prefix evaluation needs $O(n+h^2)$ arithmetic operations after sorting. A computable upper bound on the difference between the SS optimum and the floor uses one additional scan. These are arithmetic counts. Rational bit lengths, the sort, and verifier costs matter separately.

[Hu et al., revised paper, Theorems 4 and 7](https://arxiv.org/pdf/2502.18779v2#page=5) give the SS prefix characterization. The construction below adapts the block verifier in [the companion theorem](../verifier/THEOREM.md). The extensions concern which tokens may repeat, how to sample given those repeats, and how to bound the resulting loss.

## 1. Projecting the observed list

Start with no consumed tokens. If the set consumed so far is $U$, select among the following options in proportion to their weights.

* Read the next unused entry of the input list, with weight $1-q(U)$.
* Repeat a consumed light token $j$, with weight $q_j$ for each $j\in U\setminus D$.

Repeat until the auxiliary list has length $k$. The total weight is $1-q(U\cap D)$. Conditional on taking a new token, the next unused SS token has probability $q_i/(1-q(U))$ for every unseen $i$. The extra random choices depend only on the consumed prefix, so they leave the unobserved SS tail conditionally unchanged. Multiplication gives the required transition probabilities for every eligible token. All auxiliary labels belong to the input.

Equivalently, give each token an independent Poisson process of rate $q_i$. For each heavy token discard all arrivals except its first. Superpose the remaining arrivals and retain the first $k$. Promoting a light token to heavy deletes only repeat occurrences. The earlier list's distinct labels all remain in the new list. Therefore promotions can only decrease every $G_r$ and $F_r\le G_r$.

## 2. Convexity of prefix masses

The slopes $(G_r-G_{r-1})/q_r$ increase weakly. To see this, let $S$ precede adjacent labels $i,j$. Compare the marginal for $i$ added to $S$ with the marginal for $j$ added to $S\cup\{i\}$. In the former event, the first arrival outside $S$ has to be $i$. In the latter event, restrict attention to the subevent where it is $j$. Fix a possible ordered prefix in $S$ of length $a-1<k$ before that first arrival. Its probability is common. After division by $q_i$ or $q_j$, the probabilities of the next arrival are equal.

After $i$, the suffix must lie in $S$ plus any repeats of $i$. After $j$, it may lie in $S\cup\{i\}$ plus any repeats of $j$. Couple residual clocks. Keep the same arrivals from $S$ and from outside $S\cup\{i,j\}$. If $i$ is light its future process is identical in both experiments. If heavy it is available only after $j$. In the second experiment all $j$ arrivals are allowed, with none available if $j$ is heavy. In the first experiment any $j$ arrival would violate the constraint. The second experiment thus has at least as many allowed arrivals before its first prohibited arrival. Its survival probability is at least that of the first. Sum over the fixed prefixes.

## 3. Allocating and rounding blocks

On the event that all auxiliary proposals belong to $H_r$, at most $P_r$ probability mass can produce a hit. This gives the claimed upper bound. For attainability define
$$
 R_i=\max_{j\le i}(G_j-P_j),\quad A_i=P_i+R_i,\quad
 E_i=\min_{j\ge i}(A_j-G_j),\quad B_i=A_i-E_i.
$$
Write $b_i=B_i-B_{i-1}$ on the support, zero otherwise. Then $B_0=0,B_n=1,B\ge G$. Slopes refer throughout to the horizontal coordinate $q(H_i)$. The slopes of $A$ increase weakly. At a rise of $R$, $A_i=G_i$, so the incoming slope is bounded above by the incoming slope of $G$ and the outgoing slope bounded below by the outgoing slope of $G$. Otherwise the incoming slope is $p_i/q_i$ and the next slope is at least $p_{i+1}/q_{i+1}$. Likewise if $E_{i+1}>E_i$, then $B_i=G_i$. Otherwise the next slope of $B$ equals that of $A$ while the preceding one can only decrease. This proves $b_i/q_i$ are sorted and nonnegative. The first pass adds $R_n$ mass, and the second only subtracts. At a maximizing prefix $B_i-P_i\ge R_n$, so $\sum_i(b_i-p_i)_+=R_n$.

Draw an independent ordered partition into intervals whose average token slopes are $b_i/q_i$ in expectation. Here are details of the algorithm from [the companion theorem, §3](../verifier/THEOREM.md). Start with these slopes and cut permanently wherever the cumulative mass equals $G$. Inside each segment merge adjacent equal slopes. A constant block has concave slack above $G$, so endpoint feasibility suffices. Process two consecutive leftmost blocks inside a segment with masses $l,m$, slopes $v<w$, and shared slack $s>0$. Shift $a=lm(w-v)/(l+m)$ mass left to equalize slopes, or shift $c$ mass right until the shared cut becomes tight or the second block hits its next slope. Thus $c=s$ capped by $m(w'-w)$ if the next slope $w'$ lies within that segment. Use probabilities $c/(a+c)$ and $a/(a+c)$, respectively, preserving every token's slope in expectation. A tie on the right can be merged beforehand. Every move merges a block or finalizes its boundary. Feasibility at a tight boundary ensures that slopes on opposite sides remain ordered. At termination each block $I=H_r\setminus H_l$ has slope
$$
 v_I=(G_r-G_l)/q(I).
$$

## 4. Selecting a token inside the winning block

Use the block containing the largest observed auxiliary rank. For a fixed block $I$ this event has probability $G_r-G_l$. Put $O=\operatorname{supp}(q)\setminus H_r$. Let position $a$ hold the first observed member $i\in I$. Independently choose a candidate $j\in I$ with probability $q_j/q(I)$. Start by selecting $i$. Switch to $j$ only if all the following hold.

1. The candidate $j$ is heavy and occurs at a later position $b$.
2. The next arrival after the $k$ proposals is in $O$.
3. Either $i$ is light, or $i$ is heavy with $q_j>q_i$ and
$$
 T_{k+1}-T_b < (q_j/q_i-1)(T_b-T_a),
$$
where $T_s$ denotes the time of arrival $s$. When $O$ is empty no switch is needed.

The next arrival and times are internal randomness. To prove balance, condition on the prefix through position $a-1$ in $H_l$, before conditioning on which block wins. Let $S$ be the remaining total rate and $L_i$ the chance of avoiding $O$ through position $k$ after seeing $i$ next.

* Two light choices have identical remaining laws.
* After a light $i$, changing the winner to a heavy $j$ removes precisely the remaining clock of $j$ and leaves the light processes unchanged. Deleting that clock converts success to failure precisely when it was observed in the suffix and the next unselected arrival is outside.
* After a heavy $i$, changing the winner to a heavier $j$ replaces the residual $j$ clock by an $i$ clock. Multiply its time from $T_a$ by $q_j/q_i$ to couple the experiments. This delay converts success to failure precisely when the delayed clock was selected, the next arrival was outside, and the delay crosses that arrival. Equal rates give equality. Reverse comparisons use the reverse coupling.

Thus flow from $i$ to $j$ after the fixed prefix is $M_{ij}=q_iq_j(L_i-L_j)_+/(S q(I))$. The selected mass at $i$ equals
$$
 q_i L_i/S+\sum_{j\in I}(M_{ji}-M_{ij})
 =\frac{q_i}{q(I)}\sum_{j\in I}\frac{q_jL_j}{S}.
$$
Summing over prefixes gives $q_i/q(I)$ conditional on the block winning.

Conditional on the ordered auxiliary labels the gaps are independent exponentials with rates $\lambda_s=1-\sum_{t<s,\ X_t\in D}q_{X_t}$. This follows from the independent exponential minimum and winner at each step. The probability of the auxiliary outside arrival is $q(O)/\lambda_{k+1}$. For the delay comparison race the late chain of rates $\lambda_{b+1},\ldots,\lambda_{k+1}$ against the earlier chain of rates $\lambda_{a+1},\ldots,\lambda_b$ divided by $q_j/q_i-1$. At current rates $u,v$, advance the late chain with probability $u/(u+v)$, otherwise the early one. The late chain must finish first. This recursion gives an exact rational switch probability for rational inputs. It requires $O(k^2)$ operations per candidate. The reference sums the candidate probabilities for all eligible observed tokens.

For each fixed partition the selected mass is $q_i v_I$, hence $b_i$ on averaging. Keep that selection with probability $\min(1,p_i/b_i)$ on positive-mass events. Redraw any rejection from the vector $(p-b)_+$ normalized over the full vocabulary. The marginal is $p$. Kept mass is $1-R_n=\alpha_D$, which saturates the auxiliary hit upper bound. The fallback may hit additional unused SS tokens.

## 5. Exact equality test and a loss certificate

Taking every label heavy proves $\alpha_{\mathrm{SS}}=1-\max_i(F_i-P_i)$. Because $F_i\le G_i$, equality of optima requires and suffices for a maximizing auxiliary prefix with $G_i=F_i$. Full support and all-heavy prefixes have this property. Conversely take $k\ge2$, any light token $j$ inside, and positive outside probability. The auxiliary sequence consisting only of $j$ has mass $q_j^k>0$, and the next unused SS label can be outside with positive probability. Thus $G_i>F_i$. This proves the exact criterion for the guaranteed floor.

For any auxiliary maximizing prefix $H$,
$$
 0\le\alpha_{\mathrm{SS}}-\alpha_D\le G(H)-F(H).
$$
On auxiliary success without repeats all SS labels were consumed and are inside. Given any auxiliary success path with $d$ distinct labels, exactly $k-d$ additional SS draws must stay inside. Conditional on previous success each has outside probability at most
$$
 \rho=\min\left(1,\frac{q(H^c)}{1-\text{mass of the largest up to }k-1\text{ labels in }H}\right).
$$
For full support the loss is zero. Consequently the probability of auxiliary success with repeats times $1-(1-\rho)^{k-1}$ is a valid bound.

For three draws let $L_t=\sum_{i\in H\setminus D}q_i^t$, $L=L_1$, $m$ the largest light weight inside, $z$ the largest weight inside, and $c=q(H^c)>0$. Use zero loss for an all-heavy prefix. Define $f(u)=c/(1-u)$ when $1-u>c$, otherwise $f(u)=1$. For heavy weight $x$ put $a_x=1/(1-x)$ and $A_x=x(1+a_x+a_x^2)$. The sharper bound is
$$
 L_3\{f(m)+(1-f(m))f(m+z)\}
 +3(LL_2-L_3)f(2m)
 +L_2\sum_{x\in H\cap D}A_x f(m+x).
$$
The sum indexes tokens, counting equal weights separately. All three draws agree with probability $L_3$ on inside light tokens. Then two further SS draws must stay inside. Exactly two distinct light tokens with one repeated have probability $3(LL_2-L_3)$. A heavy token of weight $x$ and a light token drawn twice have probability $A_x L_2$ summed over its three possible positions. Each of the last two cases requires one further SS draw. The arguments of $f$ bound the masses consumed before these draws. For fewer than three labels inside, $F(H)=0$ directly.

## 6. Computing prefixes

For a subset $S$ of heavy tokens and $t$ light draws let $C(S,t)L^t$ be the probability of seeing exactly the heavy set $S$ and $t$ draws from the light portion of the current prefix, in arbitrary order. Classifying the last draw gives $C(\varnothing,t)=1$ and for nonempty $S$
$$
 C(S,t)=[t>0]\frac{C(S,t-1)}{1-q(S)}
 +\sum_{i\in S}\frac{q_i C(S\setminus\{i\},t)}{1-q(S)+q_i}.
$$
Omit the first term for $t=0$. Only states with $|S|+t\le k$ occur. For the prefix polynomial add $C(S,k-|S|)$ to coefficient $k-|S|$ when the final member of $S$ enters. Evaluation costs $O(nk+\mathrm{poly}(k)\sum_{r\le k}\binom hr)$ arithmetic operations with incremental powers. The subset term can be large. Replacing $L^t$ by $t!$ times the elementary symmetric polynomial of degree $t$ in inside light weights counts exactly the auxiliary successes with no repeats. Update these weighted polynomials in decreasing degree by adding $tq_i$ times the previous degree on insertion of a light token.

For $k=3$, write $M$ for inside heavy mass and for each unordered heavy pair define
$$
 d_{xy}=\frac{xy(a_x+a_y)}{1-x-y}.
$$
Grouping the possible orders by number of heavy tokens gives
$$
 G=L^3+A L^2+B L+C,\quad A=\sum_x A_x,
$$
$$
 B=\sum_{\{x,y\}}\{d_{xy}+xy(a_x+a_y+a_x^2+a_y^2)\},
 \qquad C=\sum_{\{x,y\}}d_{xy}(M-x-y).
$$
Here $d_{xy}$ counts the pair in the first two positions before multiplication by the last eligible mass. The other terms in $B$ put the light draw first or second. At insertion of heavy $x$, increment $C$ by $x$ times the previous sum of pair coefficients plus $\sum_{y\text{ prior}}d_{xy}(M_{\mathrm{prior}}-y)$. Maintaining the pair sum gives the stated quadratic dependence on $h$.

## 7. Reproducible checks and scope

Run the following in this directory. The first script uses the Python standard library. The others use NumPy and the sibling [saved fixtures](../verifier/REPLAY.md).

~~~sh
python3 -B check.py
python3 -B enclose.py
python3 -B profile_mixed.py
~~~

[check.py](check.py) independently enumerates both proposal laws and the projection, computes exact maximum flows, and sums over terminal partitions and auxiliary paths. It checks every token's final probability, block balance, hit mass, equality test, bounds and cubic recurrence. The [recorded results](checks.json) cover 256 small cases, including 225 strictly mixed cases, 42,061 auxiliary ordered paths, 12,554 SS paths and 619 terminal partitions. The equality test certified all 135 equal cases. A seeded 5,000-draw smoke check separately exercises the randomized interface.

[enclose.py](enclose.py) converts each saved binary64 law to proportional integers. The ratio order uses exact comparisons. Enclose each positive heavy coefficient contribution down and up on a common dyadic scale $2^{96}$. For $C$, multiply the pair enclosures by exact nonnegative integer weights with one extra denominator equal to the draft total. All light masses, target prefix sums and polynomial evaluations thereafter use integers. Maximizing the lower and upper deficits gives an enclosure for the mixed optimum. At the prefix maximizing the lower deficit, subtracting the exact repeat bound from that deficit also lower bounds the SS deficit, even if a different prefix maximizes its exact value. The script checks 100 small random instances at 4 and 96 bits before replaying the five saved contexts. The [records](enclosures.json) round outward to multiples of $10^{-15}$.

For the 32 largest draft weights designated heavy, the following limits apply to the saved laws for three drafts. Floors are rounded down and loss bounds up. Loss is measured in absolute probability.

| Context | Guaranteed floor | Maximum remaining loss |
|---|---:|---:|
| heldout-0 | 0.999328333606992 | 0.000000000298 |
| heldout-108 | 0.974328475140110 | 0.000000103270 |
| text-0 | 0.962368013181548 | 0.000000198033 |
| text-50 | 0.835606779760659 | 0.000250459601 |
| paired_speech-128 | 0.980971446370745 | 0.000000106725 |

[profile_mixed.py](profile_mixed.py) separately times floating-point prefix evaluation including sorting. These measurements omit block sampling and inference. The rational reference verifier is intended for small cases. The examples establish no population-level gain, serving speed or adoption. The earlier [Global Resolution appendix S](https://arxiv.org/pdf/2511.15898#page=33) considers sampling without replacement via convex minimization. [UniVer](https://arxiv.org/pdf/2605.04543#page=6) studies multi-step verification. The search did not establish priority for selective replacement or its use in verification.
