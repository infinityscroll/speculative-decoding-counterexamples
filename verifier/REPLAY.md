# Replay six full-vocabulary bounds

Run the following from this directory with Python 3.10 or later and NumPy. Keep the companion modules `certified.py`, `cubic.py`, `grid.py`, `exact.py` and `rounding.py` together with `replay_field.py` and the `fixtures` directory.

```sh
python3 -B replay_field.py
```

The script verifies archive hashes, dimensions and support. It converts the exact bit patterns of the saved binary64 weights to proportional integers and rebuilds each plan. It requires the rational lower bound and remainder to match the original records exactly, and checks the remainder against the requested precision. Each output line gives the lower bound, upper bound and gap as exact fractions. Only Python and NumPy are needed. No model download, network access, compiled extension, or inference step is required for this replay.

The reference run on CPython 3.14.6 and NumPy 2.3.3 ended with `{"exact_bounds": 6, "matching_seed_traces": 6}`. The seeded traces exercise one proposal and decision per case. They are diagnostics and can depend on the runtime's pseudorandom implementation. The bounds are checked independently of those outcomes.

| Context | Draws | Support | Bits | Lower bound, rounded | Gap, rounded |
|---|---:|---:|---:|---:|---:|
| LibriSpeech test-other 1688-142285-0075, step 0 | 3 | 50,171 | 32 | 0.9993283339 | 9.87 × 10⁻¹¹ |
| LibriSpeech test-other 5442-32873-0013, step 0 | 3 | 50,171 | 32 | 0.9743285784 | 7.88 × 10⁻¹¹ |
| WikiText-2 raw test row 3 | 3 | 50,304 | 32 | 0.9623682111 | 6.73 × 10⁻¹¹ |
| WikiText-2 raw test row 121 | 3 | 50,304 | 32 | 0.8358563823 | 7.23 × 10⁻¹¹ |
| LibriSpeech test-clean 4992-41797-0004, step 2 | 3 | 50,173 | 32 | 0.9809715530 | 6.89 × 10⁻¹¹ |
| Same test-clean position | 4 | 50,173 | 18 | 0.9991507247 | 1.03 × 10⁻⁶ |

## Scope

These are five saved contexts, with one reused at a different draft count. Each archive contains only target and draft probability vectors in original token order. The real-valued temperature-0.7 softmax was evaluated numerically from CPU float32 scores using CPython 3.13.7 and NumPy 2.5.5 with binary64 arithmetic. The exact bounds refer to the distributions obtained by normalizing the saved binary64 weights. They do not enclose any discrepancy between model runtimes or the rounding error of the earlier softmax. The speech masks are retained as zeros. All outputs of the text model head are retained.

The [manifest](fixtures/manifest.json) gives zero-based positions, dataset and model identifiers, hash digests, extraction details, the original rational results and the seeded proposal traces. The test-clean position was selected retrospectively after a large discrepancy was found between two sampling laws. This small collection demonstrates replay of individual cases. It establishes no population rate, inference speed, or independent adoption.

## Source credit and sharing boundaries

* [LibriSpeech, OpenSLR 12](https://www.openslr.org/12/) was prepared by Vassil Panayotov and colleagues using LibriVox audiobook recordings. The corpus is listed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The derived values come from [Whisper](https://github.com/openai/whisper) tiny.en and [faster-whisper small.en](https://huggingface.co/Systran/faster-whisper-small.en), scored on matching audio and greedy target prefixes.
* [WikiText-2 by Stephen Merity and colleagues](https://huggingface.co/datasets/Salesforce/wikitext/blob/b08601e04326c79dfdd32d625aee71d232d685c3/README.md) draws on Wikipedia contributors' work. The pinned card lists [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) in its metadata and [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) in its prose. The [Pythia-14M](https://huggingface.co/EleutherAI/pythia-14m) and [Pythia-31M](https://huggingface.co/EleutherAI/pythia-31m) scores use a shared 32-token context.

The fixtures omit source audio, article text, prompt sequences, model weights and raw logits. Retain this provenance alongside the arrays. No separate determination of license coverage for model output arrays has been made, and this note does not relicense them or the source datasets.
