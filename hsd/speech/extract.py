"""Generate actual Whisper distributions at every distinct proposed prefix."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from importlib.metadata import version

import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio, pad_or_trim
from faster_whisper.tokenizer import Tokenizer

HERE = Path(__file__).resolve().parent
SOT = [50257, 50362]
EOS = 50256
SUPPRESS = [-1] + list(range(EOS + 1, 51864))
TRIALS = 32


def digest(file):
    with file.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def draw(q, rng):
    """Take three sequential draws with renormalization at each step."""
    v = q.copy()
    order = []
    for _ in range(3):
        cumulative = np.cumsum(v)
        x = rng.random() * cumulative[-1]
        i = int(np.searchsorted(cumulative, x, side='right'))
        assert v[i] > 0
        v[i] = 0
        order.append(i)
    return order


def generate(model, encoding, text, ahead=1):
    out = model.model.generate(encoding, [SOT + text], beam_size=1,
        max_length=max(4,2*(len(text)+ahead)), return_logits_vocab=True,
        suppress_blank=not text, suppress_tokens=SUPPRESS)[0]
    z = np.asarray(out.logits, np.float32)[0]
    assert z.ndim == 2 and z.shape[1] == 51864
    assert list(out.sequences_ids[0][:len(text)]) == text
    assert len(z) > len(text)
    v = z[len(text)].copy()
    v[v == np.finfo(np.float32).min] = -np.inf
    assert np.isfinite(v).sum() > 50100 and max(v[EOS+1:]) == -np.inf
    assert np.isfinite(v[EOS]) == bool(text)
    return v, list(out.sequences_ids[0])


def probabilities(logits):
    z = logits.astype(np.float64)
    weights = np.exp((z - z.max()) / 0.7)
    return weights / weights.sum()


def make_context(rows, root, initial, prefix, rng, names):
    target, draft = initial
    trees = []
    memo = {}
    for _ in range(TRIALS):
        top = draw(probabilities(draft), rng)
        bottom = []
        for t in top:
            if t == EOS:
                bottom.append([])
                continue
            if t not in memo:
                memo[t] = rows(prefix + [t])
            bottom.append(draw(probabilities(memo[t][1]), rng))
        trees.append([top, bottom])
    keys = list(memo)
    values = [initial] + [memo[t] for t in keys]
    x = np.stack(values)
    assert x.dtype == np.float32
    assert np.array_equal(np.isfinite(x[:,0]),np.isfinite(x[:,1]))
    meta = dict(id=names["id"], speaker=names["speaker"], audio_hash=names["sha256"], prefix=prefix, children=keys, trees=trees,
                sha256=hashlib.sha256(x.tobytes()).hexdigest())
    np.savez(root, logits=x, meta=json.dumps(meta))
    return len(keys)


def main():
    parser = argparse.ArgumentParser()
    for key in ['target','draft','audio','output']:
        parser.add_argument('--'+key, type=Path,required=True)
    parser.add_argument('--limit', type=int, default=33)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    inputs=json.loads((HERE/'inputs.json').read_text())['inputs']
    hashes=json.loads((HERE/'model_hashes.json').read_text())
    models=[]
    for k,path in [('p',args.target),('q',args.draft)]:
        for name, sha in hashes[k].items():
            assert digest(path/name) == sha, name
        m = WhisperModel(str(path),device='cpu',cpu_threads=3,
                         compute_type='float32',local_files_only=True)
        tok = Tokenizer(m.hf_tokenizer, False)
        assert list(tok.sot_sequence)+[tok.no_timestamps]==SOT and tok.eot==EOS
        models.append(m)
    for i in range(EOS+1):
        assert models[0].hf_tokenizer.id_to_token(i) == models[1].hf_tokenizer.id_to_token(i)
    status={'versions':{k:version(k) for k in ['ctranslate2','numpy','faster-whisper','av','tokenizers']},
            'entries':[]}
    start = time.perf_counter()
    for index,item in enumerate(inputs[:args.limit]):
        path = args.audio/(item['id']+'.flac')
        assert digest(path)==item['sha256']
        feats=pad_or_trim(models[0].feature_extractor(decode_audio(str(path))),length=3000)
        pairs=[(m,m.encode(feats)) for m in models]

        def rows(pre):
            return tuple(generate(m, e, pre)[0] for m,e in pairs)

        p0, seq = generate(*pairs[0], [], ahead=4)
        initial=(p0,generate(*pairs[1],[])[0])
        for offset in (0,3):
            dest = args.output/(item['id']+'-'+str(offset)+'.npz')
            if len(seq)<offset or EOS in seq[:offset]:
                status['entries'].append(dict(id=item['id'],offset=offset,skipped='end of transcript'))
                continue
            if args.resume and dest.exists():
                with np.load(dest,allow_pickle=False) as data:
                    info=json.loads(str(data['meta']))
                    assert hashlib.sha256(data['logits'].tobytes()).hexdigest()==info['sha256']
                    assert info['id']==item['id'] and info['prefix']==seq[:offset]
                    n=len(info['children'])
            else:
                rng = np.random.default_rng([173722,index,offset])
                n=make_context(rows,dest,initial if not offset else rows(seq[:offset]),seq[:offset],rng,item)
            status['entries'].append(dict(id=item['id'],offset=offset,children=n))
            print(index,item['id'],offset,n,round(time.perf_counter()-start,1),flush=True)
            (args.output/'run.json').write_text(json.dumps(status,indent=2)+'\n')
    (args.output/'run.json').write_text(json.dumps(status,indent=2)+'\n')


if __name__ == '__main__':
    main()
