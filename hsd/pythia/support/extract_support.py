"""Follow-up extraction with draft-only top five and all valid target IDs."""
from pathlib import Path
from hashlib import sha256
from importlib.metadata import version
import argparse
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from extract import checked_models, select, predict, SOURCE, T, V, torch, np


def score(models,history,path,out):
    n=SOURCE['models']['q']['tokenizer_vocab']
    draft=predict(models['q'],history)[:n]
    chosen=np.argsort(-draft,kind='stable')[:V]
    target=predict(models['p'],history)[:n]
    target=target/target.sum()
    q=draft[chosen]
    p=target[chosen]
    tail=target.copy()
    tail[chosen]=0
    assert min(p)>0 and min(q)>0 and tail.sum()>0
    node=dict(path=path,ids=chosen.tolist(),q=(q/q.sum()).tolist()+[0.0],
              p=p.tolist()+[float(tail.sum())],q_kept=float(q.sum()/draft.sum()),
              p_kept=float(p.sum()))
    out.append(node)
    if len(path)<2:
        for rank,token in enumerate(node['ids']):
            score(models,history+[token],path+[rank],out)


def main():
    if not __debug__:raise RuntimeError('Enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('models',type=Path)
    parser.add_argument('page',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    torch.set_num_threads(1)
    models,tok=checked_models(args.models)
    rows=select(args.page,tok)
    frozen=json.loads((HERE.parent/'scores.json').read_text())['rows']
    result=dict(packages={n:version(n) for n in ('numpy','torch','transformers','safetensors','tokenizers')},
                page_sha256=sha256(args.page.read_bytes()).hexdigest(),temperature=T,
                support=V,rows=[])
    with torch.inference_mode():
        for (row,digest,context),old in zip(rows,frozen,strict=True):
            assert row==old['row'] and digest==old['source_sha256']
            nodes=[]
            score(models,context,[],nodes)
            assert len(nodes)==31
            result['rows'].append(dict(row=row,source_sha256=digest,nodes=nodes))
    args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')


if __name__=='__main__':
    main()
