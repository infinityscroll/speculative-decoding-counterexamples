# Whisper on the same sampled trees

The grouped verifier accepted an estimated **1.83745 draft tokens per step** on this LibriSpeech sample. Tree HSD accepted **1.80240**. The paired difference was **+0.03505** accepted tokens, with a 95% speaker-bootstrap interval of **+0.01878 to +0.05306**. The relative increase was **1.94%** (interval 1.02% to 3.05%).

Counting the final target token and respecting end-of-transcript stops, the grouped verifier emitted **1.23% more tokens per step** than tree HSD (interval 0.66% to 1.91%). A step includes all proposals and verification for one fixed tree. Neither figure measures wall-clock speed, latency or transcription accuracy.

| Method | Accepted draft tokens per step | Emitted tokens per step |
|---|---:|---:|
| Recursive rejection without replacement (RRSw) | 1.80154 | 2.80141 |
| Tree hierarchical speculative decoding (HSD) | 1.80240 | 2.80227 |
| Grouped verifier | 1.83745 | 2.83681 |

| Paired comparison | Extra accepted draft tokens, 95% interval | Extra emitted tokens, 95% interval |
|---|---:|---:|
| Grouped minus HSD | +0.03505 [0.01878, 0.05306] | +0.03455 [0.01866, 0.05215] |
| Grouped minus RRSw | +0.03591 [0.01859, 0.05545] | +0.03540 [0.01849, 0.05470] |

The grouped estimate exceeded HSD on 31 of 33 speaker means. It was lower by 0.01783 accepted tokens for speaker 6938 and 0.00024 for speaker 8280. Small differences can reflect finite sampling. The median speaker difference was +0.01806. Leaving out each speaker in turn gave mean differences between +0.03034 and +0.03670. These diagnostics describe the same sample.

## Reproduce the analysis

Place [summary.py](summary.py), [inputs.json](inputs.json) and [rows.jsonl](rows.jsonl) together. From that directory run the following with Python 3.10 or later and NumPy. The reference used Python 3.13.7 and NumPy 2.5.5.

~~~sh
python3 -B summary.py > reproduced.json
cmp reproduced.json summary.json
~~~

The script checks the speaker and clip identifiers, exclusions, audio digest references, tree structure, group draw counts and metric identities. It prints the per-speaker means, estimates, bootstrap intervals, position breakdown and sensitivity checks in [summary.json](summary.json). This replay analyzes recorded observations. It requires neither audio nor model files, and cannot independently verify the original predictions. The SHA-256 digest of rows.jsonl is c8f73332d92b2affba45aabfaff5ab9c24fd1dc01662dd87628b278d7dd26619.

## What was measured

The [design](DESIGN.md) selected one clip per speaker from [LibriSpeech test-other](https://www.openslr.org/12/), excluding 264 utterances used earlier. Among remaining utterances for each speaker, it chose the smallest SHA-256 of the string speech-trees-v1/ followed by the utterance ID. The [manifest](inputs.json) lists selected clips, file hashes and exclusions. Speakers can recur across the two studies. The selected utterances differ.

The draft model was Whisper tiny.en and the target was Whisper small.en. Both used the same audio features, CTranslate2 CPU float32 scores and temperature 0.7. The comparison kept the English vocabulary with the shared suppression rules, masked IDs above 50256, and suppressed blank output at the start. It imposed no top-k vocabulary restriction. The models were evaluated at the start of each clip and after three greedy target tokens. One clip, 3538-142836-0008, ended before the second position was available. Its starting position stayed in the analysis. This yielded 65 contexts from 33 speakers.

At each context, 32 trees were drawn by sampling three distinct tokens successively from the draft distribution, removing each token and renormalizing. Every nonterminal root proposal got three children from the distribution conditioned on that specific token. All methods used the same 2,080 sampled trees. The extraction scored 1,029 context-specific nodes, reusing scores for repeated histories within a context. There was no pruning. Tree sampling used NumPy seeds [173722, input index, prefix length].

[compare.py](compare.py) integrates both [upstream baseline rules](https://github.com/ZhouYuxuanYX/Hierarchical-Speculative-Decoding/blob/9272bce83125763a6b75b2d39ad7deec2c401bc6/tree-hsd/verify_sampled_tree_wor.py) over their internal choices, conditional on each tree, using floating point. It sums out the final target token's identity. A check compared this marginalization with explicit final-token enumeration on 24 small cases.

The [grouped implementation](https://github.com/infinityscroll/speculative-decoding-counterexamples/tree/b2aa6ab6ee09ca6db869d1f0c27e48ad28bc4501/grouped) keeps 64 high-probability tokens separate and uses 256 intervals for the rest. At each ordered sibling triple, 32 independent selector trials estimate how often each child is chosen. Root selection frequencies weight child selection frequencies. This yielded 265,088 selector draws, with seeds derived from [173723, input index, prefix length]. The saved rows contain these combined estimates, tree IDs and score hashes. They omit individual selector draws and raw logits. The experiment does not test the entire output distribution for these speech contexts.

## Estimand and uncertainty

The primary metric counts accepted draft edges. It equals the probability of reaching the first level plus the probability of reaching the second level. An accepted end-of-transcript token counts as an edge and ends the step. The emitted count equals one plus accepted edges minus the probability of ending on an accepted end token. A final target draw counts as an emission even if it is an end token.

Average first over the 32 trees in each context, then over available positions within each speaker, then equally across all 33 speakers. On each of 10,000 paired bootstrap replicates, resample 33 speaker indices with replacement. Carry all positions, trees and methods for each selected speaker together. Use NumPy PCG64 seed 173724, input-manifest order and linearly interpolated 2.5th and 97.5th percentiles. Relative change is the ratio of the two means minus one, recomputed within each replicate. The resample count and speaker weighting were specified in the design. The analysis chose the seed, percentile convention and 10⁻⁹ tolerance for counting numerical ties.

The intervals describe variation under speaker resampling with the observed trees and verifier estimates held fixed. For a separate diagnostic, the estimated Monte Carlo standard error of the primary grouped-minus-HSD difference is 0.00580 edges for these fixed contexts. It uses within-context sample variances of paired tree differences divided by 32, combines them with squared context weights and takes the square root. It assumes independent tree draws. It is not added to the bootstrap intervals.

These exploratory observations cover one clip per speaker and at most two early positions per clip. The study did not run continuous decoding, measure inference costs, or evaluate word error rates. Codex developed this analysis from the recorded trial. Independent replication remains open.

## Recompute the verifier results from model scores

Download [whisper-trees-v1.zip](https://github.com/infinityscroll/speculative-decoding-counterexamples/releases/download/model-tree-v0.1.0/whisper-trees-v1.zip) (366,337,325 bytes). Its SHA-256 is `4aa8dd1e88d0abd34fc6037afed9012976beb7f0286ff66576b888517ffdd22c`. The archive has two float32 vectors at each history, target then draft. It also records the ordered tree, the public clip ID, preceding token IDs, extraction versions and score digests.

Run from this directory in the complete repository with Python 3.11+, NumPy, make and a C++17 compiler. The script checks the archive, downloads three hash-pinned HSD files, builds the grouped verifier in a temporary directory, regenerates all 2,080 ordered proposal trees from the scores and original seeds, then compares all five metrics for each tree and verifier. No model weights or audio are needed.

~~~sh
python3 -B replay_scores.py /path/to/whisper-trees-v1.zip
~~~

For offline use, append `--hsd /path/to/Hierarchical-Speculative-Decoding/tree-hsd` with an **unmodified** checkout of [revision 9272bce8](https://github.com/ZhouYuxuanYX/Hierarchical-Speculative-Decoding/tree/9272bce83125763a6b75b2d39ad7deec2c401bc6). The [Pythia replay](../pythia/README.md) uses a separate patched checkout. This speech test reports the largest absolute discrepancies and fails above 10⁻⁹. The reference replay matched every stored metric exactly on Apple Silicon. Random decisions near boundaries can vary with NumPy, compiler and platform arithmetic.

## Starting from audio

[choose_audio.py](choose_audio.py) verifies the original archive, selects the clips using the recorded 264 exclusions and checks each extracted file. The [target](https://huggingface.co/Systran/faster-whisper-small.en/tree/d1d751a5f8271d482d14ca55d9e2deeebbae577f) is the public small.en model. For the draft, the local conversion paired the [OpenAI tiny.en checkpoint](https://openaipublic.blob.core.windows.net/main/whisper/models/d3dd57d32accea0b295c96e26691aa14d8822fac7d9d27d5dc00b4ca2826dd03/tiny.en.pt) with the [processor and configuration files](https://huggingface.co/openai/whisper-tiny.en/tree/87c7102498dcde7456f24cfd30239ca606ed9063). The conversion helpers [checkpoint.py](checkpoint.py) and [convert.py](convert.py) use PyTorch, Transformers and CTranslate2. In a fresh directory, run `python3 /path/to/convert.py /path/to/processor /path/to/tiny.en.pt`. Supply config.json, generation_config.json, tokenizer.json, tokenizer_config.json and preprocessor_config.json from the processor revision. The reference conversion used [CTranslate2 b3c82e98](https://github.com/OpenNMT/CTranslate2/tree/b3c82e9855f491bbe26ed04cbca8facf4609dfc3), PyTorch 2.9.1, NumPy 1.26.4 and Transformers 4.57.3 in a separate environment. The helper copies the two processor files into the converted directory. The CTranslate2 arrays and tokenizer files must match [model_hashes.json](model_hashes.json) before extraction. The reference used CTranslate2 4.9.1, faster-whisper 1.2.1, PyAV 17.1.0 and tokenizers 0.22.2. Model conversions and floating-point inference can differ across platforms.

~~~sh
python3 -B choose_audio.py /path/to/test-other.tar.gz audio
python3 -B extract.py --draft /path/to/tiny.en --target /path/to/small.en --audio audio --output work
make -C ../../grouped
python3 -B compare.py --hsd /path/to/unmodified/tree-hsd --data work --out replay.jsonl
~~~

## Sources and contributions

This project is maintained by [Jitendra Prajapati](https://github.com/infinityscroll). Codex developed and ran the comparison, checked the software and prepared the analysis. The tests are local replications in this project. No independent review or upstream endorsement is claimed.

The model predictions derive from [LibriSpeech](https://www.openslr.org/12/) by Vassil Panayotov and colleagues, sourced from LibriVox recordings and distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The score archive omits audio, transcripts and model weights. Keep its attribution with the data. The HSD code retains its [Apache-2.0 license](../APACHE-2.0.txt). The [grouped verifier](../../grouped/) is part of this repository.
