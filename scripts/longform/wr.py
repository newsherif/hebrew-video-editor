import json,sys
sys.stdout.reconfigure(encoding="utf-8")
w=json.load(open(sys.argv[1],encoding="utf8"))
for a,b in [tuple(map(float,r.split(":"))) for r in sys.argv[2:]]:
    print(f"--- {a}-{b}")
    print(" ".join(f'{x["text"]}[{x["start"]:.2f}-{x["end"]:.2f}]' for x in w if a<=x["start"]<=b))
