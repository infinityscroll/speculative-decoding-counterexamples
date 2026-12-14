# Two-level verification on Pythia predictions

With proposals chosen from the draft model alone, **the joint sibling verifier averaged 1.9553 tokens per step versus 1.9348 for tree HSD**. The difference was 1.06% across 43 WikiText-2 prompts. The new rule won on 25 prompts, tied on eight and lost on ten. Its largest loss was 0.0251 tokens on row 345.

This is an offline calculation of expected length for one step. Counting the final target token, each step emits one to three tokens. The experiment measures neither inference speed nor text quality.

| Candidate selection | RRSw | Tree HSD | Joint SS | Change vs HSD | Wins / ties / losses |
|---|---:|---:|---:|---:|---:|
| [Draft alone](support/README.md) | 1.931690 | 1.934801 | 1.955333 | +1.06% | 25 / 8 / 10 |
| [Shared five-token restriction](DESIGN.md) | 2.448116 | 2.457506 | 2.581375 | +5.04% | 43 / 0 / 0 |

Each row compares methods on the same distribution of trees for that setting. Changes use the ratio of the two means. RRSw is recursive rejection sampling without replacement. Tree HSD is hierarchical speculative decoding on a sampled tree. Joint SS applies the [one-step verifier](../../verifier/THEOREM.md) to siblings drawn by successive sampling without replacement.

The [shared restriction](result.json) was tested first. It keeps the five largest sums of draft and target probabilities at each history, then normalizes both distributions on those five labels. This uses target information to select proposals. At the root those labels retain 69.43% of the target probability on average.

The [draft-only follow-up](support/DESIGN.md) was designed after seeing that result. It uses the draft model's own five most likely labels and preserves the target probability of every valid ID. The five labels account for just 60.86% of target mass at the root on average. The remaining target mass is represented by an outside category. Both the proposal rule and the target law changed between experiments, so the difference between the two gains cannot be attributed to a single factor. [All follow-up rows](support/result.json) are included.

## Quick check without model files

From this directory run the following with Python 3.10 or later. The check needs only the standard library. All inputs are local.

~~~sh
python3 -B check.py
~~~

[check.py](check.py) verifies the saved score hashes, matching source rows, probability vectors and tree histories. It recomputes the length distribution for every method and prompt using exact fractions, compares it with the recorded floating-point enumeration, and checks the published means and win, tie and loss counts. It checks the consistency of the recorded total variation errors. Recomputing those errors requires the tree replay below.

The two scripts can also be run separately. Their JSON output should match [the draft-only brackets](support/exact.json) and [the shared brackets](exact.json), respectively. The brackets use units of 10⁻¹⁵. Exact arithmetic refers to the normalized binary64 vectors stored after inference.

~~~sh
python3 -B support/lengths.py
python3 -B exact_lengths.py
~~~

## Replay the tree enumeration

This step uses Python 3.10+, NumPy and a separate local checkout of [HSD revision 9272bce8](https://github.com/ZhouYuxuanYX/Hierarchical-Speculative-Decoding/tree/9272bce83125763a6b75b2d39ad7deec2c401bc6) with [the comparator patch](../hsd-extension.patch) applied. Follow the [checkout instructions](../README.md#run-in-a-pinned-hsd-checkout) first. Pass the checkout root containing the patched tree-hsd directory. Both programs check six source digests before importing the code. Neither fetches model files.

~~~sh
python3 -B support/enumerate_support.py /path/to/patched/Hierarchical-Speculative-Decoding
python3 -B replay.py /path/to/patched/Hierarchical-Speculative-Decoding
~~~

At each parent there are 20 ordered pairs of distinct proposals from five labels. The root and both children are expanded. This gives 20³ = 8,000 trees per prompt and 344,000 trees per setting. Each tree is weighted by its probability. At all 258 proposal nodes per setting the code checks the one-step output marginal and the optimum over all support subsets with rational arithmetic.

For the output-law check, complete shorter emissions to three positions with target draws. These extra draws are excluded from step lengths. Compare the resulting probabilities with the products of direct conditional target probabilities using total variation distance, half the sum of absolute discrepancies.

* [Draft alone](support/enumerate_support.py) checks 156 paths through the first outside label, padding subsequent positions with that category. It tests the probability of emitting outside. The saved vectors do not distinguish individual outside IDs. The largest discrepancy in total variation was below 1.44 × 10⁻¹⁴.
* [Shared restriction](replay.py) checks all 125 three-token paths. Maximum total variation was below 3.51 × 10⁻¹⁴. The largest difference in any length probability or expected length from the separate rational calculation was below 2.04 × 10⁻¹³.

## Inputs and optional reconstruction

[Source information](source.json) gives pinned file hashes and URLs for [Pythia-14m](https://huggingface.co/EleutherAI/pythia-14m/tree/cf967c0a9a04383db6f7b1108d86b2962634b4ac) as draft and [Pythia-31m](https://huggingface.co/EleutherAI/pythia-31m/tree/e556ace21b489575e94e9d50b6dad2fcc7419679) as target. Each setting uses the same 43 eligible WikiText-2 raw test rows from zero-based indices 320–399, following an earlier one-step sample that ended at 319. Both tokenizers agreed. Rows with at least 33 tokens supplied an initial 32-token prompt without added special tokens. Rows may share articles or overlap with model training.

Each setting has 1,333 histories. Both models score each history using CPU eager float32 inference. Compute binary64 softmax probabilities at temperature 0.7 over the 50,304-class heads. For candidate ranking consider only the 50,277 valid tokenizer IDs and break ties by smaller ID. The draft-only calculation normalizes the target over those valid IDs. Special tokens count as ordinary labels for the fixed horizon. Each local label maps to an actual token ID at its current node. Both models then score each extended history afresh.

The [draft-only scores](support/scores.json) and [shared scores](scores.json) contain probabilities, retained masses, local ID mappings and source row hashes. The package omits input text, prompt sequences, model weights and raw logits.

To rebuild the scores, prepare directories named 14m and 31m under the model directory. Each requires model.safetensors, tokenizer.json and config.json matching [the manifest](source.json). Supply WikiText's offset 300, length 100 test page in Hugging Face rows JSON format. The manifest gives the page URL and digest. The reference used NumPy 2.3.3, PyTorch 2.9.0, Transformers 4.57.1, tokenizers 0.22.1 and safetensors 0.6.2. The two local re-extractions were byte-identical in the reference environment. Results can vary with the inference runtime.

~~~sh
python3 -B extract.py /path/to/models /path/to/300.json rebuilt-shared.json
python3 -B support/extract_support.py /path/to/models /path/to/300.json rebuilt-draft.json
~~~

## Independent length calculation

The following recurrence gives a second calculation for the same two-level tree without calling the upstream verifier. At each root attempt let $t,v$ be the current target and draft laws. Candidate $i$ has initial acceptance factor $r=\min(1,t_i/v_i)$. After rejection draw the next candidate with $i$ removed, using a target proportional to $(t-v)_+$. There are at most two attempts.

For RRSw, multiply $r$ by the probability of a hit when the same two attempts are run at the child. For HSD, let $p,q$ denote the target and draft laws at the child of the current root candidate. Define

$$
 S=\sum_j(rp_j-q_j)_+,\qquad D_j=(q_j-rp_j)_+.
$$

The first child proposal gives direct two-edge acceptance $\sum_j\min(rp_j,q_j)=r-S$. If $S=0$ this is the whole two-edge probability. Otherwise set $h=S/(S+1-r)$. A first child proposal $j$ leads to a stop at the child with unconditional mass $hD_j$. The sum of these masses is $S$, so the root acceptance averaged over child proposals is exactly $r$. After a stop the conditional target is $u=(rp-q)_+/S$, and the remaining proposal law $q^{(-j)}$ removes $j$. The probability of accepting both edges on this root attempt is

$$
 r-S+\sum_j hD_j\sum_y\min(u_y,q_y^{(-j)}).
$$

Multiply by the probability of reaching each root candidate and sum. For SS, compute the two-draw prefix probability by summing $q_i(q(H)-q_i)/(1-q_i)$ over $i\in H$. The cumulative passes in [the verifier theorem, §2](../../verifier/THEOREM.md) give selectable masses $b_i$. The joint mass of selecting and keeping root proposal $i$ is $a_i=\min(b_i,p_i)$. The probability of two accepted edges is $\sum_i a_i\alpha_i$, where $\alpha_i$ is the child's own optimum. The one-step rule exhausts the available hit probability, so fallback cannot add a hit. If the first-edge and two-edge probabilities are $A,B$, the length distribution is $(1-A,A-B,B)$.

## Credit and scope

[WikiText-2 by Stephen Merity and colleagues](https://huggingface.co/datasets/Salesforce/wikitext/blob/b08601e04326c79dfdd32d625aee71d232d685c3/README.md) draws on work by Wikipedia contributors. See the repository's [source and licensing notes](../../verifier/REPLAY.md#source-credit-and-sharing-boundaries). The [upstream HSD project](https://github.com/ZhouYuxuanYX/Hierarchical-Speculative-Decoding) supplies the baseline verifiers and tree enumerator under [Apache 2.0](../APACHE-2.0.txt). The comparator patch retains the [MIT notice](../../LICENSE) for the reference verifier.

Jitendra Prajapati commissioned this follow-up. Codex developed the adapters and analysis and ran the checks. The second calculation provides an implementation cross-check. The experiment has no independent external replication or upstream endorsement.
