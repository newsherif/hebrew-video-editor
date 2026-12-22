# Every caption on screen against sents.txt. Usage: python check_captions.py 01   (must print 0 mismatches before review)
import sys, re, os, html
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
NN = sys.argv[1].zfill(2) if sys.argv[1].isdigit() else sys.argv[1]
L = [" ".join(l.split()) for l in open(f"{ROOT}work/{NN}/sents.txt", encoding="utf8") if l.strip()]
bad = 0
for i, l in enumerate(L, 1):
    t = " ".join(html.unescape(x) for x in re.findall(r'class="cw c\d+"[^>]*>([^<]*)<', open(f"{ROOT}project/{NN}/compositions/s{i:02d}.html", encoding="utf8").read()))
    if t != l: bad += 1; print(f"{i}: screen '{t}' | sents '{l}'")
print(f"{len(L)} lines, {bad} mismatches"); sys.exit(bool(bad))
