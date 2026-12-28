"""Blind audit on untouched V5 holdout, ordinary eligible and declared abstention scope."""
import sys,json,hashlib
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parent/"similarity-pilot"))
from pilot import load,write
p=load(Path(sys.argv[1]));groups=defaultdict(dict)
for r in json.loads((HERE/"recommendations.json").read_text()):groups[r["seed"]][r["method"]]=r
def h(s):return hashlib.sha256(("v5-blind-ordinary:"+s).encode()).hexdigest()
def card(aid):return {k:p[aid].get(k) for k in ["id","name","description","type","department","colour","appearance","image"]}
packet=[];key=[]
for scope in ["active","archive"]:
 strata=defaultdict(list)
 for seed,g in groups.items():
    b=g["v5"]
    if b["scope"]!=scope:continue
    s="eligible" if b["seedEligible"] else "specialist-negative" if b["cohort"]=="specialist-negative" else "ordinary-abstention"
    strata[s].append(seed)
 for s,n in [("eligible",10 if scope=="active" else 6),("ordinary-abstention",2),("specialist-negative",3)]:
    # Within strata sample roots round-robin, no conditioning on ranking scores or outcomes.
    roots=defaultdict(list)
    for seed in sorted(strata[s],key=h):roots[groups[seed]["v5"]["root"]].append(seed)
    chosen=[]
    while len(chosen)<n:
      before=len(chosen)
      for root in sorted(roots):
       if roots[root] and len(chosen)<n:chosen.append(roots[root].pop(0))
      if len(chosen)==before:break
    for seed in chosen:
      g=groups[seed];methods=["v4","v5"]
      if int(h(seed),16)%2:methods.reverse()
      case=f"v5case-{len(packet)+1:02}"
      out={"case":case,"scope":scope,"seed":card(seed)}
      for label,method in zip(["A","B"],methods):out[label]=[card(r["articleId"]) for r in g[method]["recommendations"][:3]]
      packet.append(out);key.append({"case":case,"A":methods[0],"B":methods[1],"stratum":s})
write(HERE/"blind-review-packet.json",packet);write(HERE/"blind-review-key.json",key)
print(len(packet),"cases")
