# An optimal two-proposal verifier by random ordered partitions

This AI-generated research draft needs independent review. The claim concerns one next-token decision under successive sampling. All equalities concerning probabilities assume exact arithmetic. Complexity counts arithmetic operations and random coins, not bit operations on arbitrarily large rational numbers.

## Statement

A finite vocabulary has nonnegative draft weights q with at least two positive entries, and nonnegative capacities c in probability units. Draw two distinct proposals by sampling from q, removing the sampled entry, and renormalizing. A rule can reserve either token or neither. The unconditional probability of reserving i must be at most cᵢ. We construct a rule maximizing the probability of reserving any token.

For a probability target c the unreserved mass is completed to the target law. This gives an optimal membership coupling. Capacities smaller or larger than one in total are allowed when computing reservations. The setup costs O(V log V) operations, including sorting. A fresh assignment costs O(V) operations and O(V) storage. No table of pairs is needed. Fraction arithmetic is a reference implementation whose actual time can be much larger.

## 1. Lower bounds from prefixes

Discard zero draft weights, leaving their capacities at the original scale for the final completion. Normalize the remaining weights to d. Sort by nondecreasing cᵢ/dᵢ, with any fixed tie break. Define hᵢ=1/(1−dᵢ), aᵢ=dᵢhᵢ. The probability of an unordered pair {i,j} is

    Wᵢⱼ = dᵢdⱼ(hᵢ+hⱼ).

Let Dᵢ, Aᵢ and Cᵢ denote the cumulative sums of d, a and c, respectively. Fᵢ is the probability both proposals land in the first i tokens in this order. Initial values at zero are zero. Accumulating the new pairs gives

    ΔFᵢ = dᵢ Aᵢ₋₁ + aᵢ Dᵢ₋₁.
    uᵢ = ΔFᵢ/dᵢ = Aᵢ₋₁ + hᵢ Dᵢ₋₁.

These slopes strictly increase. The difference uᵢ₊₁−uᵢ equals aᵢ+dᵢhᵢ₊₁+Dᵢ₋₁(hᵢ₊₁−hᵢ). The third summand is at least −Dᵢ₋₁aᵢ because hᵢ₊₁≥1 and hᵢ−1=aᵢ.

Any rule leaves at least R=maxᵢ(Fᵢ−Cᵢ) unreserved, including the empty prefix. Indeed, the first i tokens can absorb at most Cᵢ of the supply Fᵢ trapped there. We attain this bound constructively, without assuming a prefix sufficiency theorem.

## 2. Choosing a full assignment before clipping

Write

    Rᵢ = max_{0≤j≤i}(Fⱼ−Cⱼ)
    B′ᵢ = Cᵢ + Rᵢ
    Eᵢ = min_{i≤j≤n}(B′ⱼ−Fⱼ)
    Bᵢ = B′ᵢ − Eᵢ
    bᵢ = Bᵢ−Bᵢ₋₁,   tᵢ = bᵢ/dᵢ.

By definition B₀=0, Bₙ=Fₙ=1 and Bᵢ≥Fᵢ. The first pass only adds mass, totaling R. The second only removes mass, since Eᵢ is nondecreasing. Hence sum (bᵢ−cᵢ)₊ ≤ R.

The first pass preserves sorted slopes. If R increases at i, then B′ᵢ=Fᵢ. Since B′≥F, the i-th slope is at most uᵢ and the next at least uᵢ₊₁. Otherwise the i-th slope is the original cᵢ/dᵢ and the next can only increase. The second pass preserves sorted slopes as well. If E increases at i+1, then Eᵢ=B′ᵢ−Fᵢ, so Bᵢ=Fᵢ and the same adjacent-slope argument applies. Otherwise the next slope stays unchanged and the i-th can only decrease. All final slopes are nonnegative because B₁≥F₁=0 and they are sorted.

The code implements the equivalent forward and backward recurrences. The forward slack at i is max(0, previous slack + cᵢ − ΔFᵢ). The forward increment is max(cᵢ, ΔFᵢ − previous slack). In the backward pass cap that increment by ΔFᵢ plus the final slack at i, leaving the difference as slack at i−1.

## 3. Sampling one partition in linear time

View t as contiguous constant blocks, splitting at every tight cut Bᵢ=Fᵢ. In any flat block, the slack B−F is concave in the horizontal coordinate D because t is constant and u is increasing. Nonnegative slack at each block endpoint therefore suffices.

Process blocks from left to right. The left boundary of the first remaining block is tight. If its right boundary is tight, emit the block permanently. Otherwise let L and H be the first two remaining blocks, with masses l and m, slopes v and z, and positive slack s at their shared boundary. The two possible moves are

* Transfer mass α=(z−v)lm/(l+m) from H to L, merging the two slopes.
* Transfer mass β from L to H, until the shared boundary becomes tight or H touches its next block. Thus β=min(s,m(next slope−z)) if the next boundary is slack. Use β=s if there is no next block or the next boundary is tight.

A tight boundary cannot be crossed by a slope reversal. On its two sides the slopes are bounded above and below by the two adjacent u values. During a move, feasibility of the changed boundary and unchanged external endpoints gives feasibility of both blocks by concavity. The same argument permits tied u values, splitting permanently at tight boundaries.

Take the first move with probability β/(α+β), otherwise take the second. This preserves each index's slope in conditional expectation. Merge any new tie when it occurs and emit a block whenever its right boundary becomes tight. All surviving boundaries except the shared one have unchanged slack. The implementation keeps the unprocessed blocks on a stack. Each step emits a block or merges two blocks, so the number of steps is linear. Every terminal block has tight endpoints. Consequently a block covering indices l+1 through r has slope

    v = (Fᵣ−Fₗ)/(Dᵣ−Dₗ).

Preservation of expectations over this finite procedure gives the original tᵢ as the mean final slope at each index.

## 4. Assigning the observed pair inside the partition

Draw the partition independently of the observed proposals. If the tokens are in different blocks, select the one in the later block. Suppose both are in block B with mass D, preceded by prefix P of mass L. Put A_B=sum_{i∈B} aᵢ, A_P=sum_{i∈P} aᵢ. For the unordered pair {i,j} in B give endpoint i the following *unconditional portion of the pair mass*, dividing by Wᵢⱼ to obtain the conditional probability.

    Hᵢⱼ = dᵢdⱼ [ hⱼ + (1−L)(hᵢ−hⱼ)/D ].

The two portions sum to Wᵢⱼ. To see nonnegativity, divide out dᵢdⱼhᵢhⱼ. The remaining factor is

    1−dᵢ + (1−L)(dᵢ−dⱼ)/D
    = L + (D−dⱼ) + (1−L−D)(D−dⱼ+dᵢ)/D ≥ 0.

The code uses the positive form. Summing incoming portions for i, dividing by dᵢ, and adding its wins against P gives

    A_P + L hᵢ + A_B − aᵢ + (1−L)(hᵢ−A_B/D)
    = 1 + A_P + A_B − (1−L) A_B/D.

This is constant throughout the block. All pairs in P∪B except those entirely in P contribute exactly one winner in B, so the constant is precisely the terminal block slope. The same conclusion holds for singletons. Taking expectations over partitions makes the unconditional winner mass at i equal to bᵢ.

## 5. Reservation and target completion

Clip selected token i independently with probability min(1,cᵢ/bᵢ) of keeping it when bᵢ>0. The uncovered total is sum (bᵢ−cᵢ)₊ ≤ R. Section 1 proves the reverse inequality, giving optimality for arbitrary capacities.

For a probability target, on a nonreservation draw from the normalized remaining vector (c−b)₊, including the original unsupported tokens. This yields c exactly. Any additional membership hits would contradict the upper bound because the hits of a target-law sampler themselves give feasible reservations. Thus this also solves the unrestricted two-successive-draft membership problem.

## 6. Two distinct uses after the first of three proposals

Given X=x with w=min(1,pₓ/qₓ), r=1−w, and b⁰=(p−q)₊ normalized, ordinary RRS has conditional output law μ=wδₓ+r b⁰. The remaining proposal law d is q renormalized off x. Using Plan(d, μ) to select among Y,Z and complete the target attains the optimal conditional X-preserving hit probability w + plan.value. Every return of x is a hit and the other hits form a feasible reservation on Y,Z. This claim does not extend to unrestricted couplings that change μ.

For a different constraint, suppose a fixed suffix verifier on the rejecting branch leaves miss masses mⱼ conditional on rejecting X. Use capacities r mⱼ/w on the accepting branch if w>0. A reserved j sends that much first-accept mass from x to j. On rejecting X with a suffix miss j, replace its output by x with probability w·plan.covered[j]/(r mⱼ) whenever the denominator is positive. These transfers balance token by token. The gain w·plan.value is maximal among exchanges from the accepting branch against those fixed miss events. Every such move ends at a real draft. This preserves every hit under the original shared randomness. The conditional optimum in the preceding paragraph need not preserve this stronger pathwise property.

## Prior art and scope

[Hu et al., §§4.1–4.2](https://arxiv.org/pdf/2502.18779v2#page=5) characterize sorted-prefix optimal values for successive proposals. [Global Resolution, Appendix S](https://arxiv.org/pdf/2511.15898#page=33) discusses extending its optimizer beyond independent proposals. The objective and prefix method predate this code.

Related geometry is established in auction theory. [Cai, Daskalakis and Weinberg, §3, Theorem 5 and Corollary 2](https://arxiv.org/pdf/1112.4572#page=11) give constructive hierarchical allocation for symmetric independent bidders. [Kleiner, Moldovanu and Strack](https://doi.org/10.3982/ECTA18312) study extreme points under majorization. [The football model and martingale transport](https://arxiv.org/abs/2503.07145) concerns realizing tournament scores. The proposed contribution here is an explicit weighted rule for successive pairs with arbitrary caps and a linear-time randomized realization after sorting. The literature search did not establish priority.

For independent draws with replacement the sorted-prefix mass is Dᵏ. In that simpler setting the same block construction can select the first occurrence in the latest represented block, by conditional proportionality of the independent labels. The weighted correction above is needed to account for the successive-pair law.
