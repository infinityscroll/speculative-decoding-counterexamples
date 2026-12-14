"""Two nearby but incorrect clock tests on an independently evaluated four-token example."""
from fractions import Fraction as F
from itertools import permutations
from pathlib import Path
import json
q=(1,2,1,1)
B={0,1}
def mass(t):
    i,j=t
    return F(q[i],5)*F(q[j],5-q[i])
good=list(permutations([0,1,2],2))
eligible=sum(map(mass,good))
first=sum(mass(t) for t in good if next(r for r in t if r in B)==0)
assert eligible==F(17,30) and first==F(1,5)
# Only (0,1) can switch. The outside and remaining earlier-block token have equal weight.
# T3 - T2 is Exp(2), T2 - T1 is Exp(4), and T1 is Exp(5).
def flat0(toggle):return (first-mass((0,1))*F(2,3)*toggle)/eligible
correct=F(1,2)*(1-F(4,4+2))
drop_outside=1-F(4,4+2)
absolute=F(1,2)*(1-F(4,4+2)*F(5,5+2))
assert flat0(correct)==F(1,3)
assert flat0(drop_outside)==F(16,51)
assert flat0(absolute)==F(115,357)
data=dict(success=str(eligible),first=str(first/eligible),correct=str(flat0(correct)),omit_next_outside=str(flat0(drop_outside)),scale_absolute_clock=str(flat0(absolute)))
print(data)
Path(__file__).with_name('negative.json').write_text(json.dumps(data,indent=2)+'\n')
