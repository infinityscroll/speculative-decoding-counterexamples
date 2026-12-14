"""Verify source pins, exact results and the saved paired smoke run offline."""

import argparse
import json

from fetch import BASE, SOURCES, checked, source
from replay import analyze


def read(name):
    return json.loads((BASE / name).read_text())


def validate(table, expected):
    n = table["trees"]
    assert n == 4096
    hist = table["depth_joint_counts"]
    assert len(hist) == 6
    assert all(len(row) == 6 and min(row) >= 0 for row in hist)
    assert sum(map(sum, hist)) == n
    for i, name in enumerate(["rrsw", "ss"]):
        marginal = list(map(sum, hist if i == 0 else zip(*hist, strict=True)))
        observed = sum(j * m for j, m in enumerate(marginal)) / n
        assert observed == table["mean_accepted_edges"][i]
        # Smoke tolerances only. Correctness follows from exact enumeration.
        theory = expected["tree"][name]
        assert abs(observed - theory["mean"]) < 0.12
        assert all(
            abs(m / n - p) < 0.04
            for m, p in zip(marginal, theory["depth_probabilities"], strict=True)
        )
    wins = sum(sum(row[i + 1 :]) for i, row in enumerate(hist))
    ties = sum(row[i] for i, row in enumerate(hist))
    losses = n - wins - ties
    print(f"Paired trees: {wins} deeper, {ties} equal, {losses} shallower")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--torch", action="store_true", help="Regenerate PyTorch results on this CPU"
    )
    args = parser.parse_args()
    for name in SOURCES:
        raw = source(name).encode()
        try:
            checked(name, raw + b"x")
        except ValueError:
            continue
        raise AssertionError("Hash mismatch was not detected")
    expected = analyze()
    assert expected == read("exact.json")
    print("Exact one-step and depth results reproduced")
    validate(read("paired.json"), expected)
    if args.torch:
        from smoke import run

        arrays, observed = run(4096)
        if arrays != read("fixture.json"):
            raise AssertionError(
                "Generated distributions differ. Check PyTorch version and CPU backend."
            )
        validate(observed, expected)
        print(
            "Paired simulation identical to saved result:",
            observed == read("paired.json"),
        )


if __name__ == "__main__":
    main()
