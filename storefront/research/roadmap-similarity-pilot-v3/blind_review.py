"""Freeze blinded post-holdout V1/V3 review including abstentions and unchanged top items."""
import json,sys,hashlib
from pathlib import Path
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"similarity-pilot"))
from pilot import load,write
here=Path(__file__).parent
p=load(Path(sys.argv[1]))
groups=defaultdict(dict)
for row in json.loads((here/"recommendations.json").read_text()):
    groups[row["seed"]][row["method"]]=row
def h(s):return hashlib.sha256(("v3-blind-holdout:"+s).encode()).hexdigest()
def card(aid): return {k:p[aid].get(k) for k in ["id","name","description","type","department","colour","appearance","image"]}
packet=[];key=[]
for scope in ["active","archive"]:
    strata=defaultdict(list)
    for seed,g in groups.items():
        a,b=g["hybrid"],g["v3"]
        if a["scope"]!=scope:continue
        ar,br=a["recommendations"],b["recommendations"]
        if ar and not br: stratum="v3-abstains"
        elif not ar and br: stratum="v1-abstains"
        elif ar and br and ar[0]["family"]!=br[0]["family"]:stratum="different"
        elif ar and br:stratum="same"
        else:stratum="both-empty"
        strata[stratum].append(seed)
    for stratum in ["v3-abstains","different","same","v1-abstains","both-empty"]:
        seeds=sorted(strata[stratum],key=h)
        # Up to 4 per principal stratum, diversifying roots first; extras rare cases included.
        seen=set(); chosen=[]
        for seed in seeds:
            root=groups[seed]["v3"]["root"]
            if root not in seen: chosen.append(seed);seen.add(root)
        chosen+=( [s for s in seeds if s not in chosen] )
        for seed in chosen[:4 if stratum in {"v3-abstains","different","same"} else 2]:
            g=groups[seed]; methods=["hybrid","v3"]
            if int(h(seed),16)%2:methods.reverse()
            case=f"v3case-{len(packet)+1:02}"
            out={"case":case,"scope":scope,"seed":card(seed)}
            for label,method in zip(["A","B"],methods):
                out[label]=[card(r["articleId"]) for r in g[method]["recommendations"][:3]]
            packet.append(out);key.append({"case":case,"A":methods[0],"B":methods[1],"stratum":stratum})
write(here/"blind-review-packet.json",packet);write(here/"blind-review-key.json",key)
print(len(packet),"cases; unresolved",sum(not x["A"] or not x["B"] for x in packet))
