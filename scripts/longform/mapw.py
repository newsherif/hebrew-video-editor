# words of every source (t<n>.json from tr.py) -> words_out.json on the edited timeline; prints lines (save as out_lines.txt)
import json,sys,os
sys.stdout.reconfigure(encoding="utf-8")
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"; W = P[:-1] + "-work/"
edl=json.load(open(W+"edl.json"))
T={n:json.load(open(W+f"t{n}.json",encoding="utf8")) for n in {x["src"] for x in edl}}
out=[]
for x in edl:
    for w in T[x["src"]]:
        m=(w["start"]+w["end"])/2
        if x["s"]<=m<x["e"]:
            out.append({"w":w["text"],"t":round(x["t"]+max(0,w["start"]-x["s"]),2),"e":round(x["t"]+min(x["e"],w["end"])-x["s"],2)})
json.dump(out,open(W+"words_out.json","w",encoding="utf8"),ensure_ascii=False)
# lines of ~12 words
line=[];st=0
for w in out:
    if not line: st=w["t"]
    line.append(w["w"])
    if len(line)>=12 or w["w"][-1:] in ".?":
        print(f"{st:7.2f} {' '.join(line)}");line=[]
if line: print(f"{st:7.2f} {' '.join(line)}")
