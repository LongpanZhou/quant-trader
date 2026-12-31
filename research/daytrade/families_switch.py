"""Round 5 exploration, 2016-2023 only: every cell of families.py as a session switch around a held QQQ position."""
import itertools
import numpy as np, multi, families as F
from engine import load_panel, DEV
from overlay import stats
D=F.Data(DEV[1]); N=len(D.dates); go=np.arange(N)>=253; half=D.dates<"2020"
q=np.r_[0,np.diff([b[3,-1] for b in D.q])/D.prev[1:]]
p=load_panel(DEV[1]); ns=multi.noise_sides(p,p.sym("QQQ"))
noise=np.array([multi.day_return(D.q[d],ns.get(d,np.zeros(390))[:D.n[d]],1) for d in range(N)])
on=np.array([D.open[d]/D.prev[d]-1 if d else 0 for d in range(N)])
def line(n,r,x=None):
    s=stats(r[go]);a=stats(r[go&half])['sharpe'];b=stats(r[go&~half])['sharpe'];w=s['cagr']>S['cagr'] and s['sharpe']>S['sharpe'] and s['max_dd']<=S['max_dd']
    print(f"{n:34s} {s['cagr']:6.1%} {s['sharpe']:5.2f} {s['max_dd']:5.1%} | {a:5.2f} {b:5.2f}"+(f" | corr noise {np.corrcoef(x[go],noise[go])[0,1]:5.2f}" if x is not None else '')+(' BEATS' if w else ''))
S=stats(q[go]); line('QQQ',q); 
flat=np.array([multi.day_return(D.q[d],-np.ones(D.n[d]),1) for d in range(N)]); line('QQQ, flat in session',q+flat)
line('QQQ+noise',q+noise)
for fam,(rule,grid) in F.GRID.items():
    print()
    for a in itertools.product(*grid):
        W=[rule(D,d,*a) if d>=100 else np.full(D.n[d],.5) for d in range(N)]
        # extra position relative to the held QQQ: +1 when the rule is in, -1 (sold for the session) when it is out
        x=np.array([multi.day_return(D.q[d],2*w-1,1) for d,w in enumerate(W)])
        y=np.array([multi.day_return(D.q[d],w,1) for d,w in enumerate(W)])
        line(f"{fam}{a} 0x/2x",q+x,x); line(f"{fam}{a} 1x/2x",q+y)
