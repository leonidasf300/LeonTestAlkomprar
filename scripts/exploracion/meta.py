# stdin: meta JSONL; argv1: reviews jsonl (ventana); guarda meta solo de productos reseñados en jul-dic 2022 y resume
import sys, json, collections
asins = set()
for l in open(sys.argv[1], encoding='utf-8'):
    r = json.loads(l)
    if 1656633600000 <= r['timestamp'] < 1672531200000: asins.add(r['parent_asin'])
out = open(sys.argv[2], 'w', encoding='utf-8'); keep = []
for line in sys.stdin.buffer:
    m = json.loads(line)
    if m.get('parent_asin') in asins:
        out.write(line.decode('utf-8')); keep.append(m)
print('productos con meta:', len(keep), 'de', len(asins))
print('campos:', list(keep[0].keys()))
cat2 = collections.Counter(' > '.join(m['categories'][:3]) for m in keep if m.get('categories'))
print('sin categories:', sum(not m.get('categories') for m in keep))
print('top categorías (nivel 1-3):'); [print(' ', v, k) for k, v in cat2.most_common(15)]
print('main_category:', collections.Counter(m.get('main_category') for m in keep).most_common(5))
print('con precio:', sum(m.get('price') not in (None, '', 'None') for m in keep))
print('top marcas (store):', collections.Counter(m.get('store') for m in keep).most_common(10))
