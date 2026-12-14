"""Rebuild speech trees and re-evaluate three verifiers from pinned score arrays."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from urllib.request import urlopen
import zipfile

import numpy as np

import compare
from compare import EOS, HERE

SHA = '4aa8dd1e88d0abd34fc6037afed9012976beb7f0286ff66576b888517ffdd22c'
REV = '9272bce83125763a6b75b2d39ad7deec2c401bc6'
URL = f'https://raw.githubusercontent.com/ZhouYuxuanYX/Hierarchical-Speculative-Decoding/{REV}/tree-hsd/'


def draw(weights, rng):
    w = weights.copy()
    order = []
    for _ in range(3):
        cdf = np.cumsum(w)
        token = int(cdf.searchsorted(cdf[-1] * rng.random(), side='right'))
        assert w[token] > 0
        order.append(token)
        w[token] = 0
    return tuple(order)


def check_trees(file, index, offset, expected):
    meta, env, trees = compare.prepare(file)
    for name, val in meta.items():
        assert expected[name] == val, (file.name, name)
    rng = np.random.default_rng([173722, index, offset])
    for tree in trees:
        root = draw(env.pq(())[1], rng)
        assert tree[()] == root
        for token in root:
            if token != EOS:
                assert tree[token,] == draw(env.pq((token,))[1], rng)
    return len(trees)


def unpack(archive, folder, reference):
    sha = hashlib.sha256()
    with archive.open('rb') as f:
        for chunk in iter(lambda: f.read(2**20), b''):
            sha.update(chunk)
    if sha.hexdigest() != SHA:
        raise ValueError('Score archive SHA-256 mismatch')
    files = {row['id']+'-'+str(len(row['prefix']))+'.npz' for row in reference}
    with zipfile.ZipFile(archive) as z:
        assert set(z.namelist()) == files | {'run.json', 'CREDIT.txt'}
        for name in files | {'run.json'}:
            assert Path(name).name == name
            (folder / name).write_bytes(z.read(name))


def baselines(folder, source):
    folder.mkdir()
    for name, sha in compare.DIGESTS.items():
        if source:
            raw = (source / name).read_bytes()
        else:
            with urlopen(URL + name, timeout=45) as resp:
                raw = resp.read()
        if hashlib.sha256(raw).hexdigest() != sha:
            raise ValueError('HSD source mismatch: ' + name)
        (folder / name).write_bytes(raw)


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('scores', type=Path, help='whisper-trees-v1.zip from the release')
    ap.add_argument('--hsd', type=Path, help='Unmodified tree-hsd directory for offline replay')
    args = ap.parse_args()
    reference = rows(HERE / 'rows.jsonl')
    names = [i['id'] for i in json.loads((HERE/'inputs.json').read_text())['inputs']]
    assert len(reference) == 65 and len(set(names)) == 33
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        unpack(args.scores, folder, reference)
        baselines(folder/'hsd', args.hsd)
        grouped = folder / 'grouped'
        grouped.mkdir()
        for name in ('Makefile','clustered.cpp','fast.py'):
            shutil.copyfile(HERE.parents[1] / 'grouped' / name, grouped / name)
        subprocess.run(['make', 'clustered.so'], cwd=grouped, check=True)
        count = 0
        for row in reference:
            offset = len(row['prefix'])
            file = folder / (row['id']+'-'+str(offset)+'.npz')
            count += check_trees(file, names.index(row['id']), offset, row)
        assert count == 2080
        print('Matched all 2,080 ordered trees from the score arrays and seeds.', flush=True)
        dest = folder/'rows.jsonl'
        subprocess.run([sys.executable, '-B', str(HERE/'compare.py'), '--data', str(folder),
                        '--hsd', str(folder/'hsd'), '--grouped', str(grouped),
                        '--out', str(dest)], check=True)
        errors = {k:0.0 for k in compare.METHODS}
        for before, after in zip(reference, rows(dest), strict=True):
            for k in errors:
                a, b = np.array(before.pop(k)), np.array(after.pop(k))
                assert a.shape == b.shape == (32, 5)
                delta = float(np.max(np.abs(a-b)))
                assert np.isfinite(delta)
                errors[k] = max(errors[k], delta)
            assert before == after
        print('Largest absolute error per field over all rows', errors)
        if max(errors.values()) > 1e-9:
            raise RuntimeError('Recorded metrics differ. See README for platform limits.')
        print('All three verifier results reproduced.')


if __name__ == '__main__':
    main()
