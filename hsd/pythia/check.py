"""Validate both Pythia fixtures and exact length predictions offline."""
import hashlib
import json
from fractions import Fraction
from itertools import product
from math import fsum
from pathlib import Path
from statistics import mean

from exact_lengths import brackets, length_laws
from support.lengths import lengths

ROOT = Path(__file__).resolve().parent
METHODS = ('rrsw', 'hsd', 'ss')
PATHS = {path for depth in (0, 1, 2) for path in product(range(5), repeat=depth)}
TOL = 1e-10


def read(path, digest=None):
    raw = path.read_bytes()
    if digest:
        assert hashlib.sha256(raw).hexdigest() == digest, path
    return json.loads(raw)


def check_node(node, outside):
    p, q = node['p'], node['q']
    assert len(p) == len(q) == 5 + int(outside)
    assert min(p) > 0 and min(q[:5]) > 0
    assert all(abs(fsum(v) - 1) < 1e-14 for v in (p, q))
    assert len(node['ids']) == len(set(node['ids'])) == 5
    assert all(0 <= x < 50277 for x in node['ids'])
    assert 0 < node['p_kept'] <= 1 and 0 < node['q_kept'] <= 1
    if outside:
        assert q[-1] == 0 and abs(fsum(p[:5]) - node['p_kept']) < 1e-14
        scores = q[:5]
    else:
        scores = [x * node['p_kept'] + y * node['q_kept'] for x, y in zip(p, q)]
    assert all(a + 1e-14 >= b for a, b in zip(scores, scores[1:]))


def check_fixture(folder, outside, digest, page):
    scores = read(folder/'scores.json', digest)
    recorded = read(folder/'result.json')
    bounds = read(folder/'exact.json')
    assert (bounds if outside else recorded)['scores_sha256'] == digest
    assert bounds['scale'] == 10**15
    summary = recorded['summary']
    rows = scores['rows']
    assert scores['temperature'] == 0.7 and scores['support'] == 5
    assert scores['page_sha256'] == page
    assert len(rows) == summary['rows'] == 43
    assert summary['trees'] == len(rows) * 20**3 and summary['node_checks'] == 6*len(rows)
    assert len({r['row'] for r in rows}) == 43
    if outside:
        assert len(bounds['cases']) == len(rows)
    values = {m: [] for m in METHODS}
    max_error = Fraction(0)
    max_prob_error = Fraction(0)
    for i, (row, result) in enumerate(zip(rows, recorded['cases'], strict=True)):
        assert row['row'] == result['row'] and 320 <= row['row'] < 400
        assert len(row['nodes']) == len(PATHS)
        assert {tuple(n['path']) for n in row['nodes']} == PATHS
        assert row['nodes'][0]['path'] == []
        for node in row['nodes']:
            check_node(node, outside)
        laws = (lengths if outside else length_laws)(row)
        for name in METHODS:
            dist = laws[name]
            observed = result[name]
            assert min(dist) >= 0 and sum(dist) == 1
            assert 0 <= observed['tv'] < TOL
            if outside:
                assert row['row'] == bounds['cases'][i]['row']
                assert [brackets(p) for p in dist] == bounds['cases'][i][name]
            expected = sum(j*p for j, p in enumerate(dist, 1))
            values[name].append(expected)
            for p, seen in zip(dist, observed['length_probs'], strict=True):
                max_prob_error = max(max_prob_error, abs(p - Fraction(seen)))
            max_error = max(max_error, max_prob_error, abs(expected - Fraction(observed['tokens'])))
    assert max_error < TOL
    if outside:
        assert float(max_prob_error) == recorded['max_length_probability_error']
    else:
        assert brackets(max_error) == bounds['largest_discrepancy']
    means = {k: mean(v) for k, v in values.items()}
    for name, x in means.items():
        assert brackets(x) == bounds['mean_tokens'][name]
        assert abs(float(x) - summary[name]['mean_tokens']) < TOL
        assert max(r[name]['tv'] for r in recorded['cases']) == summary[name]['max_tv']
    for k in ('p_kept', 'q_kept'):
        assert abs(mean(r['nodes'][0][k] for r in rows) - summary[k]['root_mean']) < TOL
        assert abs(mean(n[k] for r in rows for n in r['nodes']) - summary[k]['all_mean']) < TOL
    diffs = [s-h for s, h in zip(values['ss'], values['hsd'])]
    rel = means['ss']/means['hsd'] - 1
    cmp = summary['ss_minus_hsd']
    for k, x in [('min', min(diffs)), ('max', max(diffs)), ('relative', rel)]:
        assert brackets(x) == bounds[k+'_gain']
        assert abs(float(x) - cmp[k if k != 'relative' else 'relative_gain']) < TOL
    assert abs(float(mean(diffs)) - cmp['mean']) < TOL
    wins, ties, losses = sum(x > 0 for x in diffs), diffs.count(0), sum(x < 0 for x in diffs)
    for k, count in [('wins', wins), ('ties', ties), ('losses', losses)]:
        assert bounds[k] == count == cmp[k]
    label = 'Draft-only' if outside else 'Shared'
    print(f"{label}: {len(rows)} rows, SS {float(means['ss']):.6f}, "
          f"HSD {float(means['hsd']):.6f}, gain {float(rel):.4%}, "
          f"wins/ties/losses {wins}/{ties}/{losses}.")
    return [(r['row'], r['source_sha256']) for r in rows]


def main():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled.')
    page = read(ROOT/'source.json', 'ee6aeafdc2591b19203d23e4a5fd47d90d138a83cf9ea880ed498455972900c8')['page']['sha256']
    a = check_fixture(ROOT/'support', True, 'a3e6b75fba50b7f4493ba13517e3b2ad4758028f69f4d2aaaf92020c796cd6e6', page)
    b = check_fixture(ROOT, False, '89e0dbc520a194bfe60ea84409b881dbfd9fb5f63475d4206b44d09e257d0df6', page)
    assert a == b
    print('Both fixtures passed. The same source rows were used in both comparisons.')


if __name__ == '__main__':
    main()
