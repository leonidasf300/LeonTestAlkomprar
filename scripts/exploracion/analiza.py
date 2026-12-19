import sys, json, collections, statistics as st
h = json.load(open(sys.argv[1] + '.hist.json'))
pm = h['por_mes']
print('Rango:', min(pm), '->', max(pm), '| total', h['total'])
print('Por año:', dict(collections.Counter({k[:4]: 0 for k in pm}) + collections.Counter({y: sum(v for k, v in pm.items() if k[:4] == y) for y in {k[:4] for k in pm}})))
print('2022-2023 por mes:', {k: v for k, v in pm.items() if k >= '2022-01'})
rows = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8')]
w = [r for r in rows if r['timestamp'] >= 1656633600000 and r['timestamp'] < 1672531200000]  # jul-dic 2022 UTC
print('\nJul-Dic 2022:', len(w))
print('Rating:', dict(sorted(collections.Counter(int(r['rating']) for r in w).items())))
L = [len(r['text']) for r in w]
print('Largo texto: mediana', st.median(L), 'p90', sorted(L)[int(.9*len(L))])
print('verified %:', round(100*sum(r['verified_purchase'] for r in w)/len(w), 1), '| helpful_vote>0 %:', round(100*sum(r['helpful_vote'] > 0 for r in w)/len(w), 1))
print('productos distintos:', len({r['parent_asin'] for r in w}))
kw = {'delivery/shipping': ('deliver', 'shipping', 'arrived', 'package'), 'black friday/deal': ('black friday', 'prime day', 'deal', 'discount', 'sale price', 'coupon'), 'return/refund': ('return', 'refund'), 'customer service': ('customer service', 'support'), 'amazon': ('amazon',)}
for k, ws in kw.items():
    print(f'menciona {k}:', sum(any(x in (r["title"] + " " + r["text"]).lower() for x in ws) for r in w))
print('\nEjemplos:')
for r in w[:3]: print('-', int(r['rating']), '|', r['title'][:60], '|', r['text'][:160].replace('\n', ' '))
print('campos:', list(rows[0].keys()))
