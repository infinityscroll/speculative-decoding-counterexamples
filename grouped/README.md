# Verifying three drafts with a small probability table

A draft model proposes three **distinct** tokens in order, renormalizing after each draw. The target model assigns its own probabilities to about 50,000 tokens. Can a verifier favor the proposed tokens without changing that target distribution?

We reduce the decision to **320 groups** on five saved Whisper and Pythia inputs. In exact arithmetic the verifier still returns the full target law. On these inputs the guaranteed probability of hitting any of the three drafts comes within **0.0054 percentage points** of the best possible probability under successive sampling (SS). There are no model calls in this experiment.

| [Saved context](../verifier/REPLAY.md) | Optimum, rounded | Floor with 80 groups | Floor with 320 groups | Maximum loss, 320 groups (percentage points) |
|---|---:|---:|---:|---:|
| Whisper test-other, row 0 | 99.932833% | 99.932829% | 99.932833% | 0.00000034 |
| Whisper test-other, row 108 | 97.432858% | 97.432712% | 97.432854% | 0.00000327 |
| Pythia, row 0 | 96.236821% | 96.234963% | 96.236652% | 0.00016890 |
| Pythia, row 50 | 83.585638% | 83.512638% | 83.580276% | 0.00536220 |
| Whisper test-clean, row 128 | 98.097155% | 98.096905% | 98.097154% | 0.00000129 |

Floors round down. Upper bounds on loss round up. The count refers to groups with positive draft mass. The algorithm still reads every token. The [integer replay](fixtures.py) uses the [full SS bounds](../verifier/fixtures/manifest.json), then bounds the smaller problem separately. The [results](fixtures.json) store probabilities as integers scaled by 10¹⁵. See [how the reduction works](GROUPS.md) and the [selective replacement proof](PROOF.md).

## Try it

The rational implementation uses Python 3.10+ with no dependencies. Run in this directory with assertions enabled. Supply probabilities or nonnegative weights, **never logits**. The example uses a fixed valid order to illustrate the interface. Distributional claims require fresh proposals from the stated law and independent verifier randomness.

~~~python
from grouped import Plan

plan = Plan([5,5,5,5], [9,5,5,1], k=3, keepers=1, bins=4)
print(plan.value, plan.upper)  # bounds on optimal SS hit probability
print(plan.verify([2,0,1]))    # one output token ID
~~~

For a numerical CPU prototype, install NumPy and compile with a C++17 compiler and Make on macOS or Linux. The native function handles three drafts. Each call builds a plan shared by all supplied rows. A row gives the ordered proposals for a single decision at the same fixed target and draft distributions.

~~~sh
make clustered.so trace.so
python3 -B fixtures.py
~~~

~~~python
import numpy as np
from fast import verify

with np.load('../verifier/fixtures/heldout-0.npz', allow_pickle=False) as f:
    value, outputs = verify(f['p'], f['q'], [[3966,314,775]], keepers=64, bins=256, seed=42)
    print(value, outputs)   # numerical floor estimate and one token per row
~~~

The recorded medians for 320 groups ranged from 0.27 to 0.43 ms on an arm64 Mac. Each timing includes Python dispatch, fresh plan construction and one decision, given probabilities and the same fixed proposal triple for that context. Five warmups precede 100 trials with different verification seeds. The timings omit inference, normalization and drafting. There is no demonstrated throughput improvement. A separate exploratory run found recursive rejection cheaper per decision.

## Check the claims

~~~sh
python3 -B check.py
python3 -B audit.py
python3 -B enclose.py
python3 -B native_check.py
python3 -B fixtures.py
~~~

* [Selective replacement](checks.json) passed exact maximum-flow comparisons on 256 small cases. The [separate unsplit bounds](enclosures.json) use just the first reduction, which still orders all tokens.
* [Grouping](audit.json) enclosed the full SS optimum in 190 cases spanning 18,990 orders. The lower bound was tight in 74. On 60 cases the check traversed every random branch of the Python sampler, covering 30,232 leaves. The exact output probabilities matched every target coordinate.
* [Native integration](native-check.json) traversed 7,592,827 decision branches for 144 small cases and 18,144 proposal orders. It sums the fallback distribution analytically and separately calls the seeded sampler. The largest observed total variation discrepancy was below 7 × 10⁻¹⁶. The trace treats floating-point thresholds as probabilities. It does not enumerate the pseudorandom generator.
* [Fixture replay](fixtures.py) checks the archive hashes, encloses the grouped floor using integer arithmetic and compares it with the CPU estimate. To rebuild the full SS intervals, run `python3 -B replay_field.py` inside [verifier](../verifier/REPLAY.md).

The native code has no exactness guarantee. An early test with a dominant draft token produced a tiny offer to a zero-target token when the represented residual rounded to zero. The implementation now excludes zero-target winners and draws from the full target upon rejection if the residual is below 10⁻¹³. The exact algorithm always uses the mathematical residual. Extremely ill-conditioned weights can still cause rounding errors or an explicit error return.

This research prototype was developed by Codex as part of Jitendra Prajapati's project. Independent review, priority, performance in a serving system and adoption are open. The acknowledgment in Hu et al. concerns the original counterexample.
