"""Rebuild the small conditional laws from local, pinned model files. No network."""
import argparse
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
import json
import os

for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k] = '1'
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'

import numpy as np
import torch
from tokenizers import Tokenizer
from transformers import GPTNeoXForCausalLM

HERE = Path(__file__).resolve().parent
SOURCE = json.loads((HERE/'source.json').read_text())
V = 5
T = 0.7


def checked_models(root):
    models, tokenizers = {}, []
    for key,size in [('q','14m'),('p','31m')]:
        folder = root/size
        for name,digest in SOURCE['models'][key]['sha256'].items():
            if sha256((folder/name).read_bytes()).hexdigest()!=digest:
                raise ValueError(f'Hash mismatch on {folder/name}')
        tokenizers.append(Tokenizer.from_file(str(folder/'tokenizer.json')))
        models[key] = GPTNeoXForCausalLM.from_pretrained(
            str(folder), local_files_only=True, dtype=torch.float32,
            attn_implementation='eager').eval()
    return models, tokenizers


def select(page,tokenizers):
    rows = json.loads(page.read_bytes())['rows']
    assert [r['row_idx'] for r in rows]==list(range(300,400))
    selected = []
    for row in rows[20:]:
        assert not row['truncated_cells']
        text = row['row']['text']
        a,b = [t.encode(text,add_special_tokens=False).ids for t in tokenizers]
        assert a==b
        if len(a)>=33:
            selected.append((row['row_idx'],sha256(text.encode()).hexdigest(),a[:32]))
    assert len(selected)==43
    return selected


def predict(model,ids):
    # Each prefix has one model call, no KV reuse and no batch padding.
    z = model(torch.tensor([ids]),use_cache=False,logits_to_keep=1).logits[0,-1].numpy()
    assert z.shape==(50304,) and np.isfinite(z).all()
    z = z.astype(np.float64)
    w = np.exp((z-z.max())/T)
    return w/w.sum()


def score(models,history,path,out):
    original = {name:predict(m,history) for name,m in models.items()}
    rank_score = (original['p']+original['q'])[:SOURCE['models']['q']['tokenizer_vocab']]
    chosen = np.argsort(-rank_score,kind='stable')[:V]
    node = dict(path=path,ids=chosen.tolist())
    for name,row in original.items():
        kept = row[chosen]
        assert min(kept)>0
        node[name]=(kept/kept.sum()).tolist()
        node[name+'_kept']=float(kept.sum())
    out.append(node)
    if len(path)<2:
        for rank,token in enumerate(node['ids']):
            score(models,history+[token],path+[rank],out)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('models',type=Path,help='Directory with 14m/ and 31m/ subdirectories')
    parser.add_argument('page',type=Path,help='WikiText-2 raw test rows 300–399 as HF rows JSON')
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    torch.set_num_threads(1)
    models,tok = checked_models(args.models)
    selected = select(args.page,tok)
    result=dict(packages={n:version(n) for n in ('numpy','torch','transformers','safetensors','tokenizers')},
                page_sha256=sha256(args.page.read_bytes()).hexdigest(),temperature=T,
                support=V,rows=[])
    with torch.inference_mode():
        for row,digest,context in selected:
            nodes=[]
            score(models,context,[],nodes)
            assert len(nodes)==1+V+V*V
            result['rows'].append(dict(row=row,source_sha256=digest,nodes=nodes))
            print(row,'scored',len(nodes),flush=True)
    args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')


if __name__=='__main__':
    main()
