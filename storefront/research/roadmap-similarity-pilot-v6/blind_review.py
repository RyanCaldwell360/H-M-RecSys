"""Fresh independent V5/V6 audit packet: score positive ordinary and thermal shelves, plus abstentions."""
import sys,json,hashlib
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parent/"similarity-pilot"))
from pilot import load,write
p=load(Path(sys.argv[1]));groups=defaultdict(dict)
for row in json.loads((HERE/"recommendations.json").read_text()):groups[row["seed"]][row["method"]]=row
def h(s):return hashlib.sha256(("v6-blind-stress:"+s).encode()).hexdigest()
def card(aid):return {k:p[aid].get(k) for k in ["id","name","description","type","department","colour","appearance","image"]}
packet=[];key=[]
for scope in ["active","archive"]:
 strata=defaultdict(list)
 for seed,g in groups.items():
    a,b=g["v5"],g["v6"]
    if b["scope"]!=scope:continue
    if b["cohort"]=="ordinary-apparel":s="ordinary-eligible" if a["seedEligible"] or b["seedEligible"] else "ordinary-abstention"
    elif b["cohort"]=="thermal-weather-stress":s="thermal-eligible" if a["seedEligible"] or b["seedEligible"] else "thermal-abstention"
    else:s=b["cohort"]
    strata[s].append(seed)
 for s,n in [("ordinary-eligible",8 if scope=="active" else 6),("thermal-eligible",999),("thermal-abstention",1),("size-function-stress",1),("specialist-negative",1)]:
    roots=defaultdict(list)
    for seed in sorted(strata[s],key=h):roots[groups[seed]["v6"]["root"]].append(seed)
    chosen=[]
    while len(chosen)<n:
      before=len(chosen)
      for root in sorted(roots):
       if roots[root] and len(chosen)<n:chosen.append(roots[root].pop(0))
      if before==len(chosen):break
    for seed in chosen:
      g=groups[seed];ms=["v5","v6"]
      if int(h(seed),16)%2:ms.reverse()
      case=f"v6case-{len(packet)+1:02}";out={"case":case,"scope":scope,"seed":card(seed)}
      for label,method in zip(["A","B"],ms):out[label]=[card(r["articleId"]) for r in g[method]["recommendations"][:3]]
      packet.append(out);key.append({"case":case,"A":ms[0],"B":ms[1],"stratum":s})
write(HERE/"blind-review-packet.json",packet);write(HERE/"blind-review-key.json",key)
print(len(packet),"cases")
