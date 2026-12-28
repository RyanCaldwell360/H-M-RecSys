"""Generate a blinded independent-review packet. No judgments are simulated."""
import json,random,hashlib,sys
from pathlib import Path
from pilot import load
path=Path(__file__).parent
index=Path(sys.argv[1])
p=load(index)
rows=json.loads((path/"recommendations.json").read_text())
groups={}
for row in rows: groups.setdefault(row["seed"],{})[row["method"]]=row
def key(x):return hashlib.sha256(("hm-sim-blind-1:"+x).encode()).hexdigest()
def card(aid):
    x=p[aid]
    return {k:x.get(k) for k in ["id","name","description","type","department","colour","appearance","image"]}
packet=[]; answer=[]
for scope in ["active","archive"]:
    eligible=[]
    for seed,g in groups.items():
        h,b=g["hybrid"],g["category_popularity"]
        if h["scope"]!=scope or not h["recommendations"] or not b["recommendations"]: continue
        if h["recommendations"][0]["family"]==b["recommendations"][0]["family"]:continue
        eligible.append(seed)
    used=set()
    for seed in sorted(eligible,key=key):
        g=groups[seed]; root=g["hybrid"]["root"]
        if root in used:continue
        used.add(root)
        methods=["hybrid","category_popularity"]
        if int(key(seed),16)%2:methods.reverse()
        case=f"case-{len(packet)+1:02}"
        packet.append({"case":case,"scope":scope,"seed":card(seed),"A":card(g[methods[0]]["recommendations"][0]["articleId"]),"B":card(g[methods[1]]["recommendations"][0]["articleId"])})
        answer.append({"case":case,"A":methods[0],"B":methods[1]})
        if len(used)==12:break
(path/"blind-review-packet.json").write_text(json.dumps(packet,indent=2)+"\n")
(path/"blind-review-key.json").write_text(json.dumps(answer,indent=2)+"\n")
# Stratified descriptive paired bootstrap; seeds are balanced, not traffic observations.
rng=random.Random(3152026);stats={}
for scope in ["active","archive","overall"]:
    gs=[g for g in groups.values() if scope=="overall" or g["hybrid"]["scope"]==scope]
    stats[scope]={}
    for metric in ["heldoutBoth","strong"]:
        vals=[(g["hybrid"]["proxyCounts"][metric]-g["category_popularity"]["proxyCounts"][metric])/12 for g in gs]
        sims=sorted(sum(rng.choices(vals,k=len(vals)))/len(vals) for _ in range(10000))
        stats[scope][metric]={"meanDelta":sum(vals)/len(vals),"seedResampling95Interval":[sims[250],sims[9749]],"n":len(vals)}
(path/"paired-proxy-deltas.json").write_text(json.dumps(stats,indent=2)+"\n")
print(len(packet),"blinded comparisons",json.dumps(stats,indent=2))
