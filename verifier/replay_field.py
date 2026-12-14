"""Reconstruct all six full-vocabulary rational bounds using only packaged probability fixtures."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from random import Random

import numpy as np
from certified import Plan, integerize

BASE = Path(__file__).resolve().parent / 'fixtures'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def vectors(name, info):
    path = BASE / (name + '.npz')
    require(path.name == info['filename'] and path.parent == BASE, 'unexpected fixture name')
    require(hashlib.sha256(path.read_bytes()).hexdigest() == info['sha256'], 'bad archive hash ' + name)
    with np.load(path, allow_pickle=False) as f:
        require(set(f.files) == {'p', 'q'}, 'unexpected array keys')
        p, q = f['p'], f['q']
    for x in (p, q):
        require(x.dtype == np.dtype('<f8') and x.shape == (info['size'],), 'bad vector format')
        require(np.isfinite(x).all() and (x >= 0).all() and abs(x.sum()-1) < 1e-12, 'bad probabilities')
    require(np.array_equal(p > 0, q > 0), 'unexpected support mismatch')
    require(np.count_nonzero(q) == info['support'], 'wrong number of supported tokens')
    return p, q


def replay():
    data = json.loads((BASE / 'manifest.json').read_text())
    streams = {int(k): Random(seed) for k, seed in data['seeds'].items()}
    expected = [('heldout-0',3), ('heldout-108',3), ('text-0',3), ('text-50',3),
                ('paired_speech-128',3), ('paired_speech-128',4)]
    require([(r['fixture'],r['k']) for r in data['runs']] == expected, 'wrong case sequence')
    results = []
    for case in data['runs']:
        name, k, bits = case['fixture'], case['k'], case['bits']
        info = data['fixtures'][name]
        p, q = vectors(name, info)
        plan = Plan(integerize(p), integerize(q), k, bits=bits)
        require(len(plan.q) == info['support'], 'incorrect support after planning')
        lo, gap = plan.guarantee, plan.missing
        require(lo == Fraction(case['lower']) and gap == Fraction(case['gap']),
                'rational certificate differs for '+name+' k='+str(k))
        require(0 <= gap <= Fraction(1, 1 << bits) and 0 <= lo <= lo+gap <= 1,
                'invalid bounds for '+name)
        rng = streams[k]
        proposal = plan.draw(rng)
        output = plan.verify(proposal, rng)
        require(len(set(proposal)) == k and all(q[i] > 0 for i in proposal), 'invalid ordered sample')
        require(0 <= output < len(p) and p[output] > 0, 'invalid verification result')
        matched = proposal == case['proposal'] and output == case['output']
        result = dict(fixture=name, k=k, bits=bits, support=len(plan.q),
                      lower=str(lo), gap=str(gap), upper=str(lo+gap),
                      ordered_proposal=proposal, output=output, seed_trace_matches=matched)
        print(json.dumps(result), flush=True)
        results.append(result)
    print(json.dumps(dict(exact_bounds=len(results),
                          matching_seed_traces=sum(r['seed_trace_matches'] for r in results))))
    return results


if __name__ == '__main__':
    replay()
