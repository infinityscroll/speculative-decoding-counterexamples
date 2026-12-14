# How to verify distinct draft tokens

A small model proposes several **different** tokens for the same position. After each draw the sampler removes that token and renormalizes the remaining weights. Can the large model return one of those tokens as often as mathematically possible while still sampling from its own distribution?

This research release proposes a constructive answer. The [proof](THEOREM.md) converts a table of prefix probabilities into a randomized choice among the tokens actually observed. A second implementation computes lower bounds on those probabilities and refines them only as needed. Its tolerance applies to missed opportunities to reuse a token. The target distribution remains exact under the assumptions below.

## Start with four tokens

Run `python3 -B demo.py` from this directory. The demonstration checks every order of the drafts, verifies the target marginal and computes an independent maximum flow. It needs only the standard library.

| Target weights | Draft weights | Draws | Optimal hit probability |
|---|---|---:|---:|
| 57, 1, 1, 1 | 3, 1, 1, 1 | 3 | 1 |
| 1, 1, 1, 1 | 1, 2, 3, 4 | 2 | 827/840 |

In the [original example](../FOUR-TOKEN-REPORT.md), recursive rejection hits 191/200. The new general procedure hits 1. That example already had a hand-built optimal rule. The second example exercises the new clock correction and also requires a fallback.

### Why a correction is necessary

Sorting the tokens and taking the first draft in a winning group sounds plausible. It can bias the answer. In [this small case](clocks/negative.json) it gives 6/17 where the required probability is 1/3. The [clock argument](clocks/PROOF.md) shows exactly how often to switch to a heavier observed token. The method integrates over the time of the next hypothetical arrival. It uses no additional inference step.

## Try a verifier

~~~python
from certified import Plan

# Integer weights in the original vocabulary order. The fifth token is target-only.
plan = Plan(p=[10, 3, 2, 5, 1], q=[5, 4, 3, 2, 0], k=3, bits=24)
proposals = plan.draw()
output = plan.verify(proposals)
print(proposals, output, output in proposals)
print(float(plan.guarantee), float(plan.guarantee + plan.missing))
~~~

The two numbers bracket both the verifier's hit probability and the optimal one. You can pass an external ordered sample to `verify` if it uses the **same successive distribution**. Sorting proposals, deterministically taking the largest logits, or conditioning a batch of independent draws on distinctness generally changes the law. Both the exact and bounded methods assume exact arithmetic and independent unbiased random bits. The bounded method may refine its comparison for an unbounded time. Interrupting the comparison and falling back early can change the output distribution.

* [exact.py](exact.py) accepts positive draft weights. Its subset recursion is intended for small alphabets. It constructs an optimal verifier given exact prefix masses.
* [certified.py](certified.py) accepts integer weights, including zeros. The initial acceptance loss is bounded by `plan.missing`, at most 2 to the power minus `bits`. The [integer grid](GRID.md) handles larger draft counts. The [prefix formulas](prefix.md) explain the three-draw specialization.
* [pairs/](pairs/PROOF.md) gives a separate two-draft construction for general nonnegative capacities.

## Reproduce the checks

Run `sh check.sh` with Python 3.12 or newer. Add `--field` with NumPy installed to replay five saved Whisper and Pythia contexts. This requires no model downloads. [Fixture provenance and six bounds](REPLAY.md) include the sampling positions and selection caveat.

| Check | Coverage | What was checked |
|---|---:|---|
| [Exact verifier](exact-results.json) | 215 cases, 89,771 ordered lists | Full target marginal and agreement with maximum flow, one to seven drafts |
| [Bounded verifier](certified-results.json) | 120 cases, 14,184 lists | Integrate the true thinning probability, check target and bound, then exercise 3,360 random draws |
| [General grid](grid.json) | 304 cases, 2,160 increments | Componentwise lower bounds against a rational subset calculation |
| [Clock correction](clocks/summary.json) | 60,166 successful tuples | Compare two forms of the clock calculation and check conditional selection |

For the five three-draft cases with more than 50,000 supported tokens, each calculated interval is narrower than 10⁻¹⁰. The four-draft interval on one speech context is about 1.03 × 10⁻⁶ wide. These are bounds for specific saved weight vectors. Setup took about 0.7 seconds for three drafts and 22 seconds for the four-draft case on the test machine. This is a reference implementation for testing faster verifiers. No inference speedup is established.

## Context and review

[Hu et al., revision 2](https://arxiv.org/pdf/2502.18779v2#page=11) credit Jitendra Prajapati for identifying the sampling-law confusion and a counterexample. [Thomas and Pal, Appendix S](https://proceedings.iclr.cc/paper_files/paper/2026/file/83995c2acef585ae0f0d647154cfdd85-Paper-Conference.pdf#page=33) discuss extending their method to sampling without replacement. The earlier acknowledgment concerns the original problem. This follow-up was commissioned by Prajapati. Codex developed the proposed construction, arguments, code and experiments. Mathematical priority and external review remain open.

[Report a failing case or replication](https://github.com/infinityscroll/speculative-decoding-counterexamples/issues/new) with the target and draft weights, draw count, tolerance, and the expected marginal or acceptance bound. Particularly useful checks would be an independent implementation of the switch probability in §4 or a counterexample involving a highly uneven draft distribution.
