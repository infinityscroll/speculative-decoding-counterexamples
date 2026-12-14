"""Reconstruct the reference selection from the original public test-other archive."""
from pathlib import Path
import argparse
import hashlib
import json
import tarfile

def key(clip):
    return hashlib.sha256(('speech-trees-v1/' + clip).encode()).digest()

def main():
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    manifest = json.loads(Path(__file__).with_name('inputs.json').read_text())
    with args.archive.open('rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == manifest['archive_sha256']
    excluded = set(manifest['excluded'])
    seen = set()
    best = {}
    with tarfile.open(args.archive, 'r|gz') as archive:
        for member in archive:
            path = Path(member.name)
            if not member.isfile() or path.suffix != '.flac':
                continue
            name = path.stem
            if name in excluded:
                seen.add(name)
                continue
            speaker = name.split('-')[0]
            if speaker not in best or key(name) < key(best[speaker][0]):
                best[speaker] = (name, archive.extractfile(member).read())
    assert seen == excluded and len(seen) == 264
    assert set(best) == {row['speaker'] for row in manifest['inputs']}
    args.output.mkdir(parents=True, exist_ok=True)
    for row in manifest['inputs']:
        name, raw = best[row['speaker']]
        assert name == row['id'] and hashlib.sha256(raw).hexdigest() == row['sha256']
        dest = args.output / (name+'.flac')
        if not dest.exists():
            with dest.open('xb') as f:
                f.write(raw)
        assert dest.read_bytes() == raw
    print('Matched all 33 selections, speaker IDs and audio hashes.')

if __name__ == '__main__':
    main()
