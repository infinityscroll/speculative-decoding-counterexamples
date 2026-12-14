"""Research CPU implementation. Supply full probabilities, never logits."""
import ctypes as C
from pathlib import Path
from secrets import randbits
import numpy as np
api=C.CDLL(str(Path(__file__).with_name('clustered.so').resolve())).clustered
i,p=C.c_int,C.c_void_p
api.argtypes=[i,p,p,i,i,p,i,C.c_uint64,p,p]
api.restype=i
def verify(target,draft,orders,keepers=16,bins=64,seed=None):
    a,b=(np.ascontiguousarray(t,dtype=np.float64) for t in (target,draft))
    if a.ndim!=1 or a.shape!=b.shape or a.size>2**27:raise ValueError('expected two matching probability vectors')
    orders=np.asarray(orders)
    if orders.ndim!=2 or orders.shape[1]!=3 or orders.shape[0]>2**26:raise ValueError('expected [N,3] orders')
    if orders.size and (orders.dtype.kind not in 'iu' or orders.min()<0 or orders.max()>=a.size):raise ValueError('invalid token indices')
    if not 0<=keepers<=1024 or not 1<=bins<=4096:raise ValueError('invalid sizes')
    d=np.ascontiguousarray(orders,dtype=np.int32)
    result=np.empty(len(d),dtype=np.int32)
    mass=np.empty(2)
    if seed is None:seed=randbits(64)
    status=api(a.size,a.ctypes.data,b.ctypes.data,keepers,bins,d.ctypes.data,len(d),int(seed),mass.ctypes.data,result.ctypes.data)
    if status:raise ValueError('invalid laws or unstable numeric computation, code '+str(status))
    return float(mass[0]), result
