"""Integration test of both branches with identical proposal sequences."""

import argparse
import json
import random
from collections import Counter

import torch

from bridge import BinaryVerifier, build_fixture, fixture, resample, unpack, up, weights


def check_triplet(data, result):
    row, depth, probs = result
    row = int(row)
    assert 0 <= row < 32 and 0 <= depth <= 5 and probs.shape == (10,)
    assert bool(torch.all(probs >= 0)) and abs(probs.sum().item() - 1) < 2e-6
    info = data["tree_info"]
    assert int(data["retrieve_indices"][row, depth]) < 63
    if depth != 5:
        node = int(data["retrieve_indices"][row, depth])
        for child in info["children_lists"][node]:
            assert probs[int(info["node_token_ids"][child])] < 1e-6
    return depth


def run(n):
    torch.manual_seed(17001)
    torch.set_num_threads(1)
    data = fixture()
    verifier = BinaryVerifier(data)
    try:
        BinaryVerifier(build_fixture("greedy"))
    except ValueError:
        pass
    else:
        raise AssertionError("Greedy inputs must be rejected.")
    changed = fixture()
    changed["logits"][0, 0] += 1
    try:
        verifier.evaluate(changed, random.Random(31))
    except ValueError as error:
        assert "laws or topology changed" in str(error)
    else:
        raise AssertionError("Stale plans must be rejected.")
    _, p, q = weights(data)
    fixed = {"p": p.tolist(), "q": q.tolist()}
    rng = random.Random(17002)
    gen = torch.Generator().manual_seed(17003)

    def compare():
        a = check_triplet(data, up.evaluate_posterior3(*unpack(data)))
        b = check_triplet(data, verifier.evaluate(data, rng))
        return a, b

    original = list(compare())
    hist = Counter()
    for _ in range(n):
        resample(data, gen)
        hist[compare()] += 1
    return fixed, {
        "torch": str(torch.__version__),
        "unmodified_fixture_depths": original,
        "trees": n,
        "mean_accepted_edges": [
            sum(k[i] * v for k, v in hist.items()) / n for i in (0, 1)
        ],
        "depth_joint_counts": [[hist[i, j] for j in range(6)] for i in range(6)],
    }


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--draws", type=int, default=64)
    args.add_argument(
        "--fixture", action="store_true", help="Print the input distributions instead"
    )
    opt = args.parse_args()
    if opt.draws < 1:
        args.error("draws must be positive")
    arrays, results = run(opt.draws)
    print(json.dumps(arrays if opt.fixture else results, indent=2))
