# Choosing the proposals from the draft alone

When only the draft model chooses the candidate set and the target retains every valid token, the joint sibling verifier gained **1.06% in mean tokens per step** over tree HSD. Across 43 prompts it won 25 times, tied 8 times and lost 10 times. The largest loss was 0.0251 tokens on row 345. This follow-up used the [same prompts and tree shape](../README.md) after the shared-support experiment had already been measured. The change affects both the draft support and the target distribution. Neither change alone can be credited with the difference in results.

| Verifier | Mean emitted tokens | Largest TV error through first outside token |
|---|---:|---:|
| RRSw | 1.931690 | < 1.44 × 10⁻¹⁴ |
| Tree HSD | 1.934801 | < 1.44 × 10⁻¹⁴ |
| Joint one-step SS with an outside category | 1.955333 | < 1.44 × 10⁻¹⁴ |

At each history Pythia-14m retains its five highest-probability valid tokenizer IDs, then samples two of them successively without replacement. Both branches expand the same way. Pythia-31m retains all 50,277 valid IDs, including special tokens. Both distributions use temperature 0.7. We treat special tokens as ordinary labels for this fixed-horizon calculation. At the root the draft's five labels carry an average of 63.03% of its original probability and 60.86% of the target's. The experiment accounts for the target probability outside those labels. It measures the expected length of one step, including the final target token. Latency and end-to-end decoding remain unmeasured.

## Why the outside category works

Each node has five draft labels and one aggregate category for every other valid ID. That category has zero draft probability. Its emission always ends verification of this tree. A decoder could resolve it into an actual outside ID using the target probabilities conditional on being outside. For RRSw and HSD, subtraction of any multiple of the draft law leaves outside weights in the original target proportions, so this aggregation preserves the length law. In the SS adapter, outside mass enters only through the residual and also retains its original proportions.

The [published one-step callback](../../hsd-extension.patch) expects positive draft weights. [The adapter](enumerate_support.py) uses its unmodified selection rule on the five supported labels. First compute their successive prefix masses $G$, ordered by $p_i/q_i$. Fit selectable masses $b$ using the original five target probabilities, whose sum can be below one. This is the fit in [the verifier theorem, §2](../../../verifier/THEOREM.md). Its fitted cumulative masses dominate $G$, so the optimal callback with target $b$ always selects a proposal. For selected label $i$, keep it with probability $\min(1,p_i/b_i)$. Complete any rejection from the positive part of $p-b$, setting $b$ to zero on the outside category. The resulting six-category marginal is exactly $p$. The code checks each marginal and the optimum over all 32 support subsets at all 258 expanded node distributions with rational arithmetic.

## What the tests check

[The tree replay](enumerate_support.py) integrates 344,000 trees with the pinned upstream RRSw and HSD callbacks and the SS adapter. For shorter emissions, complete to three labels with target draws. Once the outside category occurs, pad the remaining comparison positions with that same category. This gives 156 possible paths. The reported joint TV uses this stopped law, so it tests the decision to emit outside, without resolving individual outside IDs or testing later histories after such an emission. Only the [aggregated probabilities](scores.json) are saved.

[The independent calculation](lengths.py) uses [the two-level formulas](../README.md#independent-length-calculation) and the unrounded rational targets obtained by normalizing the saved binary64 values. It avoids both tree enumeration and the HSD code. Every per-row length probability agreed with the [tree replay](result.json) to within 2.89 × 10⁻¹⁴. The [integer brackets](exact.json) in units of 10⁻¹⁵ also establish the strict win and loss counts.

## Reproduce locally

Use Python 3.10 or later from this directory with the companion files one level above. The first commands need only the standard library. The [combined check](../check.py) also compares the recorded tree lengths with the exact calculations for both settings.

~~~sh
python3 -B ../check.py
python3 -B lengths.py > checked.json
cmp checked.json exact.json
~~~

To rerun the full tree comparison, use the same patched checkout and NumPy as in [the main replay](../README.md). To rebuild the saved scores use the pinned local models, tokenizers and test page from [the source manifest](../source.json).

~~~sh
python3 -B enumerate_support.py /path/to/patched/Hierarchical-Speculative-Decoding
python3 -B extract_support.py /path/to/models /path/to/300.json rebuilt.json
~~~

This is an exploratory result developed and tested by Codex. The 43 prompts can share articles, and the two small models may have encountered related text during training. The measurements apply to the specified one-step tree shape. No serving speed or external adoption was measured.
