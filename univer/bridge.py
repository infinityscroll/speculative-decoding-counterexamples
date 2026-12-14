"""Optional reference branch for the compact binary fixture. CPU and tiny vocabularies only."""

import torch

from load_pinned import upstream, verifier

build_fixture, up = upstream()
exact = verifier()


def unpack(data):
    return (
        data["logits"],
        data["candidates"],
        data["logits_processor"],
        data["tree_info"],
        data["retrieve_indices"],
    )


def fixture():
    return build_fixture("without_replacement", seed=0)


def weights(data):
    logits, candidates, processor, info, indices = unpack(data)
    if info["sampling_method"] != "without_replacement":
        raise ValueError("RRSw proposals in sampling order are required.")
    if logits.device.type != "cpu" or logits.ndim != 2 or logits.shape[1] > 16:
        raise ValueError("Use the standalone CPU fixture with a tiny vocabulary.")
    layout = up._metadata_tree_layout(info, indices, candidates, logits.device)
    p, q = up._metadata_parent_probabilities(
        logits, candidates, processor, info, layout, logits.device
    )
    if not bool(torch.all(q > 0)) or not all(
        len(layout["children_lists"][v]) == 2 for v in layout["expanded_list"]
    ):
        raise ValueError(
            "Expected positive proposals and two siblings per expanded parent."
        )
    return layout, p, q


class BinaryVerifier:
    """Precompute exact plans once for a fixed synthetic tree with static logits."""

    def __init__(self, data):
        layout, p, q = weights(data)
        self.plans = {
            v: exact.Plan(p[i].tolist(), q[i].tolist(), 2)
            for i, v in enumerate(layout["expanded_list"])
        }
        self.p, self.q = p.clone(), q.clone()
        self.children = [list(pair) for pair in layout["children_lists"]]
        self.nodes = list(layout["expanded_list"])

    def evaluate(self, data, rng):
        logits, _candidates, processor, _, _ = unpack(data)
        layout, p, q = weights(data)
        if not (
            torch.equal(self.p, p)
            and torch.equal(self.q, q)
            and self.children == layout["children_lists"]
            and self.nodes == layout["expanded_list"]
        ):
            raise ValueError("The node laws or topology changed. Rebuild the plan.")
        v = 0
        while v in self.plans:
            children = self.children[v]
            ids = [int(layout["node_token_ids"][c]) for c in children]
            if any(token < 0 or token >= self.plans[v].n for token in ids):
                raise ValueError("Draft token outside vocabulary.")
            output = self.plans[v].select(ids, rng)
            if output not in ids:
                # The verifier already sampled the next target token on a miss.
                residual = torch.zeros_like(self.p[0])
                residual[output] = 1
                break
            v = children[ids.index(output)]
        else:
            residual = up._metadata_node_target_distribution(
                v, logits, processor, layout
            )
        return (
            torch.tensor(layout["node_rows_list"][v]),
            layout["node_depths_list"][v],
            residual,
        )


def resample(data, generator):
    """Replace only sibling identities and dependent metadata. Keep all node laws fixed."""
    info = data["tree_info"]
    q = info["draft_distributions"]
    pair = torch.multinomial(q, 2, replacement=False, generator=generator)
    where = info["child_index_matrix"]
    ids = info["node_token_ids"]
    ids[where] = pair
    info["node_token_ids_list"] = ids.tolist()
    info["node_draft_probabilities"][0, where] = q.gather(1, pair)
    rates = q.gather(1, pair)
    rates[:, 1] /= 1 - rates[:, 0]
    info["node_residual_probabilities"][0, where] = rates
    data["candidates"] = ids[data["retrieve_indices"]]
