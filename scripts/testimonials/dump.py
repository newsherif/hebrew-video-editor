# Print every source transcript with word indexes. Run from the project root.
import json,sys
sys.stdout.reconfigure(encoding='utf8')
fx=json.load(open('work/fix_words.json',encoding='utf8'))
ads=json.load(open('work/ads.json',encoding='utf8'))
for k in json.load(open('work/sources.json',encoding='utf8')):
    d=json.load(open(f'tr/{k}.json',encoding='utf8')); print(f'\n### {k} {d[-1]["end"]:.0f}s'); line=[]
    for i,w in enumerate(d):
        if not line: st=(i,w['start'])
        line.append(fx.get(k,{}).get(str(i),w['text']))
        gap=d[i+1]['start']-w['end'] if i+1<len(d) else 9
        if w['text'][-1] in '.,?!' or gap>.35 or len(line)>=14:
            print(f'{st[0]}-{i} [{st[1]:.1f}-{w["end"]:.1f} gap{gap:.2f}]',' '.join(line)); line=[]
