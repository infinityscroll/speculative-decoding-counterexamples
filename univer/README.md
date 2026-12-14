# An exact sibling verifier in the UniVer reproduction's small tree

Can a verifier accept more proposed tokens while preserving the target distribution? On the [susan-zhu/univer reproduction's synthetic fixture](https://github.com/susan-zhu/univer/blob/098d79572000b86010fe2a7b81494873641fe130/EAGLE-main/eagle/evaluation/tiny_verification_fixture.py#L95-L163), an exact one-step selector increases the expected number of accepted edges from **3.859 to 4.773 out of five** when we redraw sibling tokens from the fixture's fixed distributions. This is a CPU reference test with ten token IDs. Inference speed and real model behavior remain unmeasured.

The [project README](https://github.com/susan-zhu/univer/blob/098d79572000b86010fe2a7b81494873641fe130/ReadMe.md#L9-L13) describes the limitation of sequentially allocating probability to siblings. We compare the [RRSw branch](https://github.com/susan-zhu/univer/blob/098d79572000b86010fe2a7b81494873641fe130/EAGLE-main/eagle/model/utils.py#L1434-L1498) with a [joint selector](https://github.com/infinityscroll/speculative-decoding-counterexamples/tree/275a3bddfe2cf6afef37c1ecb4b107429a9ed585/verifier) on the **same ordered proposals**. RRSw preserves the target law here. This comparison does not cover the UniVer method, greedy drafting or traversal verification.

## Reproduce

Run in this directory using Python 3.10 or later, with assertions enabled. No GPU, weights, account or model downloads are needed.

```sh
python -B fetch.py
python -B check.py
```

The first command downloads four pinned Python files and two notices from raw.githubusercontent.com into `sources/`. The second command runs offline using only the Python standard library and those files. It verifies every hash, recomputes [exact.json](exact.json) from [fixture.json](fixture.json), and checks the recorded [paired counts](paired.json). A hash mismatch stops execution. Read [NOTICE.md](NOTICE.md) and inspect the pinned sources before running them. The loader verifies the bytes and executes selected code in the current process. This requires trusting the pinned code.

If you already have checkouts of both pinned revisions, the following also works without a network connection.

```sh
python -B fetch.py --offline --univer /path/to/univer --verifier /path/to/speculative-decoding-counterexamples
python -B check.py
```

With CPU PyTorch installed, exercise the actual functions, including the upstream `evaluate_posterior3` metadata branch. The first two commands below are useful as an integration smoke test and as a full reproduction, respectively.

```sh
python -B smoke.py --draws 64
python -B check.py --torch
python -B smoke.py --fixture
python -B smoke.py --draws 4096
python -B replay.py
```

The last three commands print the fixture distributions, paired simulation and exact analysis as JSON. The recorded run used Python 3.12.9 and PyTorch 2.15.0 on an arm64 CPU, one PyTorch thread. Seed 0 builds the fixture. Seeds 17001, 17002 and 17003 control RRSw, the joint verifier and fresh proposals. PyTorch versions or CPU backends can produce different random draws or floating-point values. The full check flags a change in the generated distributions and reports whether the paired simulation reproduces exactly. The standard-library replay always uses the stored inputs. The simulation tolerances in `check.py` are smoke checks only.

## Results

| Quantity | RRSw | Joint selector under successive sampling |
|---|---:|---:|
| Root acceptance | 88.8374% | 97.4114% |
| One-step acceptance, equal weight for 31 parents | 90.7224% | 96.9563% |
| Expected accepted edges, resampled tree | 3.859028 | 4.773117 |
| Probability of reaching depth five | 64.6422% | 92.0032% |
| Empirical accepted edges, 4,096 paired trees | 3.863281 | 4.781982 |

On the original fixture's single fixed tree, both branches reached depth five with the seeded choices. We then held all node distributions fixed and generated 4,096 fresh trees with paired proposals and separate verifier randomness. The joint selector went deeper 1,407 times, tied 2,430 times, and stopped earlier 259 times. In `paired.json`, rows index RRSw depth and columns index joint selector depth, starting at zero. A depth counts accepted proposal edges only. The final target draw adds no edge.

The joint selector increases the one-step acceptance probability at all 31 parents. It can change which child gets visited. For example, the root's first child is selected with probability 86.02% under RRSw and 80.55% under the joint selector. One-step optimality does not establish optimality of the entire tree.

## Why the proposal law matters

The upstream fixture samples two siblings *without replacement*. Under ideal successive sampling (SS), the ordered pair `i,j` has mass `q[i] q[j] / (1 - q[i])` for distinct tokens. Add the two orders to obtain an unordered pair's mass. A different sampler, conditional Poisson sampling (CPS) with product weights, instead gives the unordered pair mass `2 q[i] q[j] / (1 - sum(q²))`.

The one-step optima for SS and CPS differ at 23 of the 31 parents. The largest gap is at node 13, where SS gives 89.7283% and CPS gives 91.1949%. CPS is a counterfactual diagnostic. It would give an incorrect reference bound here. We found no use of a CPS bound in upstream RRSw.

The replay takes the binary floating-point inputs as exact fractions and normalizes each row. For each parent it integrates over all 90 ordered pairs, both rejection steps and the residual output law. It checks that both algorithms reproduce every component of the target marginal. For each proposal law it enumerates all 1,024 subsets A to compute

```text
maximum hit probability = 1 - max_A [Pr(both proposals in A) - p(A)].
```

It independently compares the value with a flow network from proposal pairs to their member tokens with capacities given by the target probabilities. The joint selector hits the SS bound. The analysis concerns ideal draws from these normalized rows. Floating-point sampling and softmax in the integration run need not implement those probabilities bit for bit.

For full-tree expectations, let a and b be the probabilities of accepting the first and second child at a node, integrated over fresh sibling proposals and verifier choices. A leaf has expected depth zero. An internal node has expected depth `a (1 + E[left]) + b (1 + E[right])`. The replay also propagates the entire depth distribution and checks its mean. This uses the fixture's static node-specific laws and independent proposal generation at each parent. Real autoregressive logits depend on the token history.

## Try the optional branch

```python
import random
from bridge import BinaryVerifier, fixture, unpack, up

data = fixture()
reference = BinaryVerifier(data)
baseline = up.evaluate_posterior3(*unpack(data))
row, depth, next_probs = reference.evaluate(data, random.Random(17002))
```

`BinaryVerifier` accepts the compact CPU fixture with two ordered, distinct siblings, positive proposal weights and at most 16 token IDs. It precomputes plans for the expanded nodes, rejects greedy inputs, and requires rebuilding if the parent distributions or topology change. The adapter preserves the upstream return convention for sampling the next token. On a miss the selector has already drawn the output token, so the adapter returns a one-hot distribution. At a leaf it returns the upstream target distribution. The one-hot representation is unsuitable for callers that require unsampled residual probabilities for scoring or further processing.

`smoke.py` checks the returned row, depth, probability vector, exclusion of rejected tokens, and rejection of a stale plan and a greedy fixture. The loader uses the upstream function definitions verbatim while skipping unrelated imports and entry points. This exercises the small fixture's branch only. The exact arithmetic and enumeration are intended for checking other implementations. There is no production-scale vocabulary or latency benchmark in this demo.

See [NOTICE.md](NOTICE.md) for credits, AI assistance and licensing.
