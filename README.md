# Verifying multiple drafts without replacement

[**Try the four-token calculator**](https://infinityscroll.github.io/speculative-decoding-counterexamples/) · [Open in Colab](https://colab.research.google.com/github/infinityscroll/speculative-decoding-counterexamples/blob/main/verify_drafts.ipynb) · [Reverse the gap](https://infinityscroll.github.io/speculative-decoding-counterexamples/#3,5,5,5,9,5,5,5,1) · [Download the verifier](https://github.com/infinityscroll/speculative-decoding-counterexamples/releases/tag/verifier-v0.2.0)

The calculator enumerates both sampling laws using rational arithmetic. Run `python3 -B check_demo.py` with Node.js installed to compare it against an independently implemented maximum flow on 136 inputs under each law. The test also checks the recursive rejection sampler’s hit rate and full output distribution by enumerating ordered drafts.

**December 2026 update.** [Hu et al., revision 2](https://arxiv.org/pdf/2502.18779v2#page=11) distinguish successive sampling from conditional Poisson sampling and acknowledge Jitendra Prajapati's report. The counterexamples below concern the original paper.

**What changed in Table 1?** The [original caption](https://arxiv.org/pdf/2502.18779v1#page=8) treated differences as gaps to the upper bound. The [revised caption](https://arxiv.org/pdf/2502.18779v2#page=8) explains that recursive rejection on successive drafts is compared with the optimum for a different proposal law. This affects how to interpret four model pairs across three tasks. For example, the Vicuna-7B translation figures of 36.9% and 36.4% remain the same. The [calculator](https://infinityscroll.github.io/speculative-decoding-counterexamples/) shows how this ordering can arise even in exact arithmetic.

The [new verifier](verifier/README.md) goes from calculating the best possible one-step acceptance rate to choosing an output token. Its [proposed proof](verifier/THEOREM.md) covers any number of distinct successive draws. Exact checks matched maximum flow in 215 small cases. [Whisper and Pythia replays](verifier/REPLAY.md) test the bounded version at vocabulary scale. This is a Codex-developed research prototype awaiting independent review.

## Three ways to test the verifier

[Run the notebook](verify_drafts.ipynb) to change the draft weights, check the exact output probabilities and recompute the grouped bounds. The notebook needs Python, NumPy and access to the pinned GitHub archive.

* **[Whisper speech](hsd/speech/) and [Pythia text](hsd/pythia/).** On 33 LibriSpeech speakers, the grouped verifier emitted an estimated **1.23% more tokens per step** than tree HSD. With Pythia and five draft-selected candidates, the joint verifier averaged **1.06% more**, winning on 25 prompts, tying on eight and losing on ten. Both are offline comparisons of step length. The speech [score archive](https://github.com/infinityscroll/speculative-decoding-counterexamples/releases/tag/model-tree-v0.1.0) enables replay without the models.
* **[The HSD project’s CPU benchmark](hsd/README.md)** measures tokens per step on history-dependent synthetic trees. Joint selection averaged **4.78% more than tree HSD** in its 24 default cases. In 96 additional cases the new method led 94 times and tree HSD led twice. [Run the comparison](hsd/replay.py) with Python, NumPy and Git. The results concern token counts, with no throughput claim.
* **[A tree with two proposals per node](univer/README.md).** On the UniVer reproduction's small synthetic fixture, replacing sequential RRSw with the joint selector raises expected accepted depth from **3.859 to 4.773 out of five** under fresh proposals and fixed node scores. Both methods reach depth five on the original fixed sample. The adapter calls the pinned upstream branch. This comparison concerns its RRSw baseline only.
* **[Three proposals over a full vocabulary](grouped/README.md).** A new construction reduces the decision to 320 groups on five saved Whisper and Pythia inputs. Integer bounds put the guaranteed hit rate **within 0.0054 percentage points of optimal** on each input. The exact reference and the numerical C++ prototype have separate checks. No end-to-end speedup has been established.

[How grouping preserves the target](grouped/GROUPS.md) · [Selective replacement proof](grouped/PROOF.md) · [Test the CPU implementation](grouped/fixtures.py)

## Why the distinction matters in speech

On [one retrospectively selected Whisper prediction](whisper/README.md), every valid coupling under successive sampling hits a proposal with probability above 97.48%. Under conditional Poisson sampling even the best coupling falls below 92.01%. The gap exceeds **5.48 percentage points** on that input. The standalone integer check uses the original float32 scores and the Python standard library.

~~~sh
python3 -ISB whisper/verify.py
python3 -B verifier/demo.py
sh verifier/check.sh
~~~

## The original optimum calculation

An exact counterexample family contradicts the without-replacement optimum calculation in Hu et al., *Towards Optimal Multi-draft Speculative Decoding* (ICLR 2025). The published formula returns 100% while the actual optimum can approach zero under the paper's stated sampling law. An eight-token instance gives 100% versus 79.9555%.

These are our evaluations of the published formula on constructed distributions, not the paper's experimental measurements.

| Exact case | Formula | True optimum |
|---|---:|---:|
| Four tokens, three drafts, original witness | 95% | 100% |
| Four tokens, three drafts, family witness | 100% | 161/176 ≈ 91.4773% |
| Eight tokens, seven drafts, family witness | 100% | 6580499/8230200 ≈ 79.9555% |
| Family n=m², V=n+1, m→∞ | 100% | tends to 0% |

The original witness also makes the paper's recursive-rejection rule achieve 95.5%, above the calculated 95% optimum. The original underestimate invalidates upper-bound validity; the family overestimates invalidate claimed exactness. A 100% estimate remains a valid loose upper bound.

Read [REPORT.md](REPORT.md), the [family proof](family/PROOF.md), the [independent review](family-independent/REVIEW.md), and the [original witness](FOUR-TOKEN-REPORT.md).

## Constructive repair and broader support

The [addendum](addendum/README.txt) supplies a valid exponential-clock proof of q-convexity for the successive sampler. This preserves sorted-prefix minimization, while leaving the published probability evaluator incorrect. For two drafts, a corrected [exact acceptance-value oracle](addendum/repair/repair.py) takes O(V log V) comparisons and O(V) arithmetic operations; it does not construct an optimal verification kernel or claim a runtime speedup. [Proof](addendum/repair/PROOF.md) · [Separate review](addendum/repair-review/REVIEW.md).

A [second proof](addendum/relevance/PROOF.md) extends the discrepancy to **three drafts and every finite vocabulary size V≥5**, with an overestimate of at least **7.4006 percentage points**. The enlarged-vocabulary values are bounds, and the fixed-gap example concentrates 99.9% of its probability on four tokens. A separate corollary permits arbitrarily small total variation between p and q with shrinking positive error. Neither result establishes prevalence in trained models. [Independent bound check](addendum/relevance-review/REVIEW.txt).

## Reproduce

Python 3.8 or newer, standard library only:

```sh
python3 -B verify_all.py
```

The command verifies file integrity and executes separately written rational-arithmetic implementations in an isolated temporary directory. It checks the original witness and RRS rule, both finite family witnesses, every relevant subset cut, explicit output marginals, and positive controls for the alternative product-weighted sampling law. It also replays the repaired two-draft oracle, separate structural-proof controls, and exact large-vocabulary bounds. It does not infer the infinite-family theorem from finite enumeration: that claim has an analytic proof and a separate proof review.

No model inference, API, solver, network or paid compute is needed. Source PDFs are linked and hashed, not redistributed or re-extracted by the verifier. [PACKAGING-NOTES.json](PACKAGING-NOTES.json) records the portability-only changes to frozen source scripts.

## Scope and status

The paper specifies successive renormalized sampling but calculates probabilities for iid draws conditioned on the entire batch being distinct. The latter law makes the disputed formula correct, but changes the stated protocol.

The general transport identity, q-convexity itself, with-replacement results and separate Greedy sampler are not refuted. No experimental table has been corrected and no runtime speedup is claimed. Large-draft asymptotics need not be practical; no frequency of these distributions in trained models has been measured.

A bounded primary-source check found no prior correction, which does not establish priority. A later ICLR 2026 paper invokes the affected calculation in an extension discussion; its main iid algorithm is outside this result. See [NOVELTY-AND-DOWNSTREAM.md](NOVELTY-AND-DOWNSTREAM.md).

Specific novelty and external human scientific validation remain unverified. The derivation, code and separate checks were developed with Codex assistance; separate agent checks are not external human peer review.
