"""Test several additional tree shapes and fresh seeds on the same upstream CPU harness."""
from pathlib import Path
import sys, json
if len(sys.argv) != 2:
    raise SystemExit('Usage: python stress.py /path/to/patched/HSD')
sys.path.insert(0, str(Path(sys.argv[1]).resolve()/'tree-hsd'))
import verify_sampled_tree_wor as h
from verify_ss_exact import ss_tree

def check(v,w,e,depth,seed,alpha,mix):
    env=h.Env(v,seed,alpha,alpha,0.0,mix)
    target=h.target_joint(env,(),depth+1)
    row=dict(v=v,w=w,e=e,depth=depth,seed=seed,alpha=alpha,mix=mix)
    for tag,fn in [('rrsw',h.rrsw_tree),('hsd',h.hsd_tree_wor),('ss',ss_tree)]:
        step=h.step_law(env,(),depth,w,e,fn)
        law=h.horizon(env,(),depth+1,depth,w,e,fn,True,{})
        error=h.tv(law,target)
        assert min(step.values())>=0 and abs(sum(step.values())-1)<1e-9
        assert error<1e-9,(row,tag,error)
        row[tag]=float(h.mean_len(step))
        row[tag+'_tv']=float(error)
    return row

def main():
    for shape in [(3,2,1,2),(4,2,1,2),(4,3,1,2),(3,2,1,3)]:
        for alpha,mix in [(0.5,0.0),(1.0,0.6),(0.3,0.5)]:
            for seed in range(40,48):
                print(json.dumps(check(*shape,seed,alpha,mix)),flush=True)
if __name__=='__main__':main()
