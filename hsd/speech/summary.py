"""Analyze the saved Whisper trial. Prints JSON and never invokes a model or verifier."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

import numpy as np

HERE = Path(__file__).resolve().parent
METHODS = ('rrsw', 'hsd', 'grouped')
METRICS = ('edges', 'tokens', 'first', 'second', 'terminal')
EOS = 50256
SEED = 173724
DRAWS = 10_000
EPS = 1e-9
OMITTED = ('3538-142836-0008', 3)


def inspect_row(row, item, index):
    offset = len(row['prefix'])
    assert row['id'] == item['id'] and row['speaker'] == item['speaker']
    assert item['sha256'] == row['audio_hash'] and len(bytes.fromhex(row['sha256'])) == 32
    assert row['seed'] == [173723, index, offset] and row['reps'] == 32
    assert tuple(row['metrics']) == METRICS and offset in (0, 3)
    assert all(0 <= t < EOS for t in row['prefix'])
    assert len(row['trees']) == 32
    children = {}
    eos_top, eos_child = [], []
    for top, bottom in row['trees']:
        assert len(top) == len(set(top)) == len(bottom) == 3
        assert all(0 <= t <= EOS for t in top)
        eos_top.append(EOS in top)
        assert offset or not eos_top[-1]
        eos_child.append(any(EOS in kids for kids in bottom))
        for t, kids in zip(top, bottom, strict=True):
            if t == EOS:
                assert kids == []
            else:
                children[t] = True
                assert len(kids) == len(set(kids)) == 3 and all(0 <= x <= EOS for x in kids)
    assert list(children) == row['children']
    # The saved order of the two child levels is paired across all methods.
    a = np.asarray([row[k] for k in METHODS], dtype=np.float64)
    assert a.shape == (3, 32, 5) and np.isfinite(a).all()
    e, t, f, s, z = np.moveaxis(a, 2, 0)
    assert np.all((s >= -EPS) & (s <= f + EPS) & (f <= 1 + EPS))
    assert np.all((z >= -EPS) & (z <= f + EPS))
    assert np.max(np.abs(e - f - s)) < EPS
    assert np.max(np.abs(t - 1 - e + z)) < EPS
    possible = np.logical_or(eos_top, eos_child)
    assert np.all(np.abs(z[:, ~possible]) < EPS)
    # First-level grouped counts are multiples of 1/32 and products 1/1024.
    assert np.array_equal(f[2] * 32, np.rint(f[2] * 32))
    assert np.array_equal(a[2] * 1024, np.rint(a[2] * 1024))
    return a, sum(eos_top), sum(eos_child)


def interval(values):
    return np.quantile(values, [0.025, 0.975], method='linear').tolist()


def by_method(arr):
    return {method: dict(zip(METRICS, v.tolist(), strict=True))
            for method, v in zip(METHODS, arr, strict=True)}


def contrast(speaker_means, boot, contexts, candidate, baseline):
    # Every contrast uses the same speaker indices for both verifiers.
    x, y = METHODS.index(candidate), METHODS.index(baseline)
    point = speaker_means.mean(axis=0)
    out = {}
    for j, name in enumerate(METRICS):
        d = speaker_means[:, x, j] - speaker_means[:, y, j]
        delta = float(point[x,j] - point[y,j])
        bdiff = boot[:,x,j] - boot[:,y,j]
        item = {'difference': delta, 'percentile_95': interval(bdiff)}
        if name in ('edges', 'tokens'):
            assert np.min(boot[:,y,j]) > 0
            loo = (np.sum(d) - d) / (len(d) - 1)
            # For fixed speakers and contexts, estimate the finite-tree Monte
            # Carlo error from paired per-tree differences. No new draws.
            mc_var = sum(sum(np.var(a[x,:,j] - a[y,:,j], ddof=1) / a.shape[1]
                             for a in sample.values()) / len(sample)**2
                         for sample in contexts) / len(d)**2
            item.update(
                relative_change=float(delta / point[y,j]),
                relative_percentile_95=interval(bdiff / boot[:,y,j]),
                speakers_higher=int(np.sum(d > EPS)),
                speakers_tied=int(np.sum(np.abs(d) <= EPS)),
                speakers_lower=int(np.sum(d < -EPS)),
                median_difference=float(np.median(d)),
                leave_one_speaker_out_range=[float(np.min(loo)), float(np.max(loo))],
                fixed_context_mc_se=float(np.sqrt(mc_var)))
        out[name] = item
    return out


def main():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    source = (HERE/'inputs.json').read_bytes()
    saved = (HERE/'rows.jsonl').read_bytes()
    data = json.loads(source)
    inputs = data['inputs']
    rows = [json.loads(line) for line in saved.splitlines()]
    assert len({r['speaker'] for r in inputs}) == len(inputs) == 33
    assert len(set(data['excluded'])) == 264
    assert all(r['id'].split('-')[0] == r['speaker'] and r['id'] not in data['excluded']
               for r in inputs)
    expected = [(item['id'], offset) for item in inputs for offset in (0,3)]
    seen = [(r['id'],len(r['prefix'])) for r in rows]
    assert seen == [pair for pair in expected if pair != OMITTED]
    record = dict(zip(seen, rows, strict=True))
    contexts, counts = [], Counter()
    for index, item in enumerate(inputs):
        sample = {}
        for offset in (0, 3):
            pair = (item['id'], offset)
            if pair == OMITTED:
                continue
            row = record[pair]
            array, top, child = inspect_row(row, item, index)
            sample[offset] = array
            counts['contexts'] += 1
            counts['trees'] += array.shape[1]
            counts['trees_with_root_eos'] += top
            counts['trees_with_child_eos'] += child
            counts['scored_nodes'] += len(row['children']) + 1
        contexts.append(sample)
    counts['grouped_selector_draws'] = 32 * (4*counts['trees'] - counts['trees_with_root_eos'])
    assert counts['trees'] == 2080 and counts['contexts'] == 65
    # Equal trees within context, equal available contexts within speaker,
    # equal speakers in the mean. The one-context speaker retains full weight.
    speaker_means = np.stack([np.mean([a.mean(axis=1) for a in sample.values()], axis=0)
                              for sample in contexts])
    assert speaker_means.shape == (33, 3, 5)
    # Independent arithmetic cross-check of the aggregation weights.
    manual = sum(a.sum(axis=1) / (len(contexts)*len(sample)*a.shape[1])
                 for sample in contexts for a in sample.values())
    assert np.max(np.abs(speaker_means.mean(axis=0) - manual)) < 1e-12
    rng = np.random.Generator(np.random.PCG64(SEED))
    indices = rng.integers(0, len(inputs), size=(DRAWS, len(inputs)), dtype=np.int64)
    boot = speaker_means[indices].mean(axis=1)
    output = {
        'sha256': {'inputs.json':sha256(source).hexdigest(),'rows.jsonl':sha256(saved).hexdigest()},
        'counts': {'speakers':len(inputs), **counts},
        'skipped': {'id':OMITTED[0], 'offset':OMITTED[1], 'reason':'end of transcript'},
        'bootstrap': {'resamples':DRAWS,'unit':'speaker','seed':SEED,'generator':'PCG64',
                      'percentiles':[2.5,97.5],'quantile_method':'linear',
                      'order':'inputs.json','tie_tolerance':EPS,
                      'index_sha256_le_i64':sha256(indices.astype('<i8').tobytes()).hexdigest()},
        'speaker_weighted_means': by_method(speaker_means.mean(axis=0)),
        'contrasts': {a+'_minus_'+b: contrast(speaker_means,boot,contexts,a,b)
                      for a,b in [('grouped','hsd'),('grouped','rrsw'),('hsd','rrsw')]},
        'by_offset': {},
        'speakers': []
    }
    for offset in (0,3):
        vals = np.stack([s[offset].mean(axis=1) for s in contexts if offset in s])
        output['by_offset'][offset] = {'n':len(vals), 'means':by_method(vals.mean(axis=0))}
    for info, sample, means in zip(inputs, contexts, speaker_means, strict=True):
        output['speakers'].append({'speaker':info['speaker'], 'id':info['id'],
                                   'offsets':list(sample), 'means':by_method(means)})
    print(json.dumps(output, indent=2, allow_nan=False))


if __name__=='__main__':
    main()
