import sys, json, collections
win = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8')]
win = [r for r in win if 1656633600000 <= r['timestamp'] < 1672531200000]
meta = {}
with open(sys.argv[2], 'rb') as f:
    for line in f:
        try: m = json.loads(line)
        except Exception: continue  # última línea truncada
        meta[m['parent_asin']] = m
cov = [r for r in win if r['parent_asin'] in meta]
print('meta leída:', len(meta), '| reseñas jul-dic 2022:', len(win), '| con meta:', len(cov), f'({100*len(cov)/len(win):.1f}%)')
print('por mes con meta:', dict(sorted(collections.Counter(__import__("datetime").datetime.fromtimestamp(r["timestamp"]/1000, __import__("datetime").timezone.utc).strftime("%m") for r in cov).items())))
c2 = collections.Counter(' > '.join(meta[r['parent_asin']].get('categories', [])[1:3]) or '(sin categoría)' for r in cov)
print('top categorías (niveles 2-3) por nº de reseñas:'); [print(f'  {v:5d} {k}') for k, v in c2.most_common(25)]
print('top marcas:', collections.Counter(meta[r['parent_asin']].get('store') for r in cov).most_common(12))
