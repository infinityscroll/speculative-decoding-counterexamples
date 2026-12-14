"""Read pinned bytes before loading only the required definitions."""

import ast
import itertools
from collections import defaultdict, deque
from fractions import Fraction as F
from types import SimpleNamespace

from fetch import source

if not __debug__:
    raise RuntimeError("Run without -O. The exact reference requires assertions.")


def definitions(filename, names, env):
    tree = ast.parse(source(filename))
    tree.body = [
        n
        for n in tree.body
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names
    ]
    if {n.name for n in tree.body} != set(names):
        raise RuntimeError("missing pinned definition")
    # The complete source bytes were checked against a fixed SHA-256 before parsing.
    exec(compile(tree, filename, "exec"), env)  # noqa: S102
    return SimpleNamespace(**{name: env[name] for name in names})


def verifier():
    env = {"__name__": "reference"}
    # This MIT-licensed file defines helpers, constants and a Plan. No command-line entry point.
    exec(compile(source("exact.py"), "exact.py", "exec"), env)  # noqa: S102
    env.update(
        {"F": F, "itertools": itertools, "defaultdict": defaultdict, "deque": deque}
    )
    definitions("verify_exact.py", ["flow", "test"], env)
    return SimpleNamespace(
        **{name: env[name] for name in ("norm", "Plan", "flat", "flow", "test")}
    )


def upstream():
    import torch

    env = {"__name__": "fixture", "torch": torch, "Dict": dict, "List": list}
    fixture = definitions(
        "tiny_verification_fixture.py",
        [
            "IdentityLogitsProcessor",
            "_full_binary_topology",
            "_random_distribution",
            "build_fixture",
        ],
        env,
    )
    methods = definitions(
        "utils.py",
        [
            "evaluate_posterior3",
            "_metadata_tree_layout",
            "_metadata_parent_probabilities",
            "_metadata_node_target_distribution",
            "_evaluate_posterior3_metadata",
            "_normalize_probability_distribution",
        ],
        env,
    )
    return fixture.build_fixture, methods
