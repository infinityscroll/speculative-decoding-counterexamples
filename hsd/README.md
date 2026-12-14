# A joint sibling comparator for the HSD CPU checks

The [Hierarchical Speculative Decoding project](https://github.com/ZhouYuxuanYX/Hierarchical-Speculative-Decoding/tree/9272bce83125763a6b75b2d39ad7deec2c401bc6/tree-hsd) samples siblings in the order of successive sampling without replacement (SS). The optional `--ss` column measures how many tokens the verifier emits if it maximizes the probability of selecting a sibling at each current node. It reuses the project's tree enumeration, joint target distribution and horizon checks.

**Result.** On the 24 default cases the proposed verifier emitted 4.78% more tokens per step than tree HSD. Across 96 additional cases the advantage averaged 2.91%, with two losses on deeper trees. This comparison measures the number of emitted tokens on very small synthetic inputs. It leaves model throughput open.

## Comparisons on model outputs

| Input | Comparison against tree HSD | Check |
|---|---|---|
| Whisper tiny.en → small.en, 33 speakers | 1.23% more emitted tokens per step, 95% speaker-bootstrap interval 0.66% to 1.91% | [Regenerate 2,080 sampled trees and compare all three methods](speech/) |
| Pythia-14M → 31M, 43 prompts | 1.06% more emitted tokens per step with draft-only candidate selection, including 10 losses | [Verify both settings with exact arithmetic](pythia/) |

These are comparisons of single tree steps on fixed histories. The tests do not measure inference speed or output quality. For Whisper the estimates include sampling error. For Pythia the draft is restricted to five tokens and the target retains its full mass.

## Reproduce the synthetic test without editing your checkout

With Python 3.10+, NumPy and Git, run these commands from this directory. The first runs 24 cases. The second also runs the paired simulations and 96 alternate shapes and seeds.

~~~sh
python3 -B replay.py
python3 -B replay.py --full
~~~

[replay.py](replay.py) fetches three pinned upstream Python files and a README, verifies all four hashes and applies the patch in a temporary directory. Review the upstream code and patch before running them. For offline use, pass the path of an unmodified checkout to `--checkout`. Floating-point results are checked within 10⁻⁹. Simulated counts can vary with Python and NumPy versions.

[Report a reproduction or counterexample](https://github.com/infinityscroll/speculative-decoding-counterexamples/issues/new?template=reproduction.md). Of particular interest are cases where the methods disagree on expected length or where the sampled output departs from the target joint distribution.

## Run in a pinned HSD checkout

Place [hsd-extension.patch](hsd-extension.patch) in the root of an unmodified checkout at revision `9272bce83125763a6b75b2d39ad7deec2c401bc6`. Review the patch before applying it. The tests require Python 3.10+ and NumPy, and run entirely offline.

```sh
git apply --check hsd-extension.patch
git apply hsd-extension.patch
python -B tree-hsd/test_ss_exact.py --smoke
python -B tree-hsd/verify_sampled_tree_wor.py --ss
python -B tree-hsd/test_ss_exact.py --draws 1024
```

The patch adds a separate comparator, the published one-step verifier with its license, tests and documentation. It adds the comparator to the existing script only when requested. The default run was byte-identical before and after patching on Python 3.12.9, NumPy 2.5.5, arm64 CPU. The tests use no weights or GPU.

## What changed on the default checks

The 24 default cases use vocabulary sizes 3 and 4, depth 2, two sampled siblings per parent, both children expanded, three pairs of Dirichlet concentration and mixing parameters, and seeds 0–3. Each case has equal weight. Tokens per step include the final target token and range from 1 to 3.

| Verifier | Enumerated mean | Paired simulation mean | Maximum total variation from target across three-token joint laws |
|---|---:|---:|---:|
| RRSw | 2.636093 | 2.632813 | 1.23e−15 or less |
| Tree HSD | 2.641673 | 2.637899 | 1.26e−15 or less |
| Joint one-step SS | 2.767980 | 2.765503 | 1.29e−15 or less |

The enumerated SS result exceeded tree HSD on all 24 default cases. Its mean was 4.78% higher. The comparison covers a small synthetic test with history-dependent distributions. It establishes neither global tree optimality nor any inference speed advantage. Tree HSD can do better on other shapes. This experiment does not measure real-model throughput or adoption.

[extended.txt](extended.txt) gives the upstream program's six grouped rows. [paired.json](paired.json) gives each case's results and the joint histogram of lengths. The four entries in each histogram row are RRSw length, HSD length, SS length and count. Out of 24,576 paired trees, SS emitted more tokens than HSD 3,352 times, tied 20,045 times and emitted fewer 1,179 times.

## Does the result hold when fewer branches expand?

We chose four further shapes after inspecting the default comparison. We reduced the number of expansions per level to one and used fresh seeds 40–47 for each of the three original parameter pairs. Run the [extra comparison](stress.py) from this directory, pointing at the root of the patched HSD checkout. It uses the same target joint calculation as the defaults and checks a horizon one token longer than each tree. The [96 case records](stress.jsonl) include the full set of outcomes.

~~~sh
python3 -B stress.py /path/to/patched/HSD > repeat.jsonl
~~~

| Vocabulary | Width | Depth | Mean HSD | Mean joint SS | Higher mean per case for SS |
|---:|---:|---:|---:|---:|---:|
| 3 | 2 | 2 | 2.318681 | 2.381405 | 24 / 24 |
| 4 | 2 | 2 | 2.243599 | 2.334816 | 24 / 24 |
| 4 | 3 | 2 | 2.319591 | 2.362539 | 24 / 24 |
| 3 | 2 | 3 | 2.566537 | 2.645008 | 22 / 24 |

Over all 96 cases, the equally weighted means were 2.362102 (HSD) and 2.430942 (SS). The maximum total variation error for the new verifier was below 8.3 × 10⁻¹⁴. Tree HSD did better on two depth-three cases. At seed 46, concentration 0.5 and mix 0, it emitted 1.631082 versus 1.608859 tokens per step. At seed 40, concentration 0.3 and mix 0.5, it emitted 2.536300 versus 2.534959. These examples distinguish maximizing the chance of accepting a sibling now from maximizing the expected length of the entire step.

A second checkout at the pinned revision reproduced the full paired JSON on Python 3.12.7 and NumPy 2.2.6. The development team ran both replays. Independent replication would be useful, especially on new history-dependent trees.

## Checks and limits

1. The callback integrates the branch and rejection choices of the published selector, mapping from its internal sorted order back to the original token IDs. An early development run caught an indexing error in this conversion. The included test now checks the output marginal in original ID order with exact fractions at each root and first-level prefix. It checks the sibling probability against the optimum from all subset cuts. This covers 108 node distributions.
2. The upstream program enumerates the trees and extends the resulting step law to a three-token horizon. The comparison to the target joint uses floating-point arithmetic. The test fails above a total variation distance of 1e−9.
3. The independent simulation uses 1,024 draws per case from the enumerated tree distribution. For each common tree it samples lengths from the two upstream conditional laws and calls the unmodified SS selector along the accepted path, with separate random streams. This checks the conditional-law implementation against the actual selector. The final target token counts toward length whether or not it needs to be drawn explicitly.

## Sources

The [HSD code and documentation](https://github.com/ZhouYuxuanYX/Hierarchical-Speculative-Decoding/blob/9272bce83125763a6b75b2d39ad7deec2c401bc6/tree-hsd/verify_sampled_tree_wor.py) use the [Apache License 2.0](https://github.com/ZhouYuxuanYX/Hierarchical-Speculative-Decoding/blob/9272bce83125763a6b75b2d39ad7deec2c401bc6/LICENSE). The patch identifies changes to the test driver and README. The new `ss_reference.py` is a byte-identical copy of [verifier/exact.py](https://github.com/infinityscroll/speculative-decoding-counterexamples/blob/275a3bddfe2cf6afef37c1ecb4b107429a9ed585/verifier/exact.py) with the original MIT notice in `ss_reference.LICENSE`. Codex developed the callback and tests and ran the experiments. The published repository's copyright notice does not establish personal authorship of these AI-generated results. This local extension carries no endorsement by the upstream maintainers.
