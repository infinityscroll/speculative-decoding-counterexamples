"""Replay the published HSD comparison against pinned public source, without modifying a checkout."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
REV = "9272bce83125763a6b75b2d39ad7deec2c401bc6"
URL = f"https://raw.githubusercontent.com/ZhouYuxuanYX/Hierarchical-Speculative-Decoding/{REV}/tree-hsd/"
DIGESTS = {
    "README.md": "639c16980873c988e67c4a9cdd24ce5924de91b861319b39ff63d58c6b22ffb9",
    "verify_alg3_exact.py": "ca6d348e1592ca17495e17fe0b85b183aafe5f7f838ee41fef2bc2286090c9a2",
    "verify_hsd_exact.py": "b976a2f3ede8ff2d4c241da6f58cd084fb1609057a8fcaf55c822b751dacfc91",
    "verify_sampled_tree_wor.py": "6f676412e60792a0f0265ae7a1c3a3870e8ddccd8657a8273eaf84a21cb5e51c"
}


def run(directory, *args):
    return subprocess.check_output([sys.executable, '-B', *args], cwd=directory, text=True)


def main():
    if not __debug__:
        raise RuntimeError("Run without Python optimization")
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--checkout", type=Path, help="Use the unmodified pinned checkout offline")
    cmd.add_argument("--full", action="store_true", help="Also run paired samples and all 96 extra cases")
    opt = cmd.parse_args()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp) / 'tree-hsd'
        folder.mkdir()
        for name, digest in DIGESTS.items():
            if opt.checkout is None:
                with urlopen(URL + name, timeout=45) as src:
                    data = src.read()
            else:
                data = (opt.checkout / 'tree-hsd' / name).read_bytes()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f'Upstream hash mismatch for {name}')
            (folder / name).write_bytes(data)
        subprocess.run(['git', 'apply', str(BASE / 'hsd-extension.patch')], cwd=tmp, check=True)
        draws = 1024 if opt.full else 0
        observed = json.loads(run(folder, "test_ss_exact.py", "--draws", str(draws)))
        expected = json.loads((BASE / 'paired.json').read_text())
        assert len(observed['cases']) == 24
        for a, b in zip(observed['cases'], expected['cases'], strict=True):
            for key in ['V', 'alpha', 'mix', 'seed']:
                assert a[key] == b[key]
            for key in ['ss', 'hsd', 'rrsw']:
                assert abs(a[key]['tokens'] - b[key]['tokens']) < 1e-9
        print(json.dumps(observed['summary'], indent=2), flush=True)
        if opt.full:
            same = all(a['joint_counts'] == b['joint_counts'] for a, b in
                       zip(observed['cases'], expected['cases'], strict=True))
            print("Identical paired histograms:", same, flush=True)
            lines = run(folder, BASE / 'stress.py', tmp).splitlines()
            more = list(map(json.loads, lines))
            saved = list(map(json.loads, (BASE / 'stress.jsonl').read_text().splitlines()))
            assert len(more) == 96
            for a, b in zip(more, saved, strict=True):
                for key in ('v', 'w', 'e', 'depth', 'seed', 'alpha', 'mix'):
                    assert a[key] == b[key]
                for tag in ['ss', 'hsd', 'rrsw']:
                    assert abs(a[tag] - b[tag]) < 1e-9
            print("Additional cases:", len(more))
            print("Higher SS mean:", sum(r['ss'] > r['hsd'] for r in more))
            for name in ('ss', 'hsd', 'rrsw'):
                print(name, mean(r[name] for r in more))


if __name__ == '__main__':
    main()
