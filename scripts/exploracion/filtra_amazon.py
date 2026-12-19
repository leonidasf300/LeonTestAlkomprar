# Lee JSONL de reseñas por stdin: histograma mensual de todo + guarda reseñas desde 2022-01-01
import sys, json, collections, datetime as dt
out = open(sys.argv[1], 'w', encoding='utf-8')
hist = collections.Counter(); n = kept = bad = 0
for line in sys.stdin.buffer:
    n += 1
    try: r = json.loads(line)
    except Exception: bad += 1; continue
    ts = r.get('timestamp', 0) / 1000
    m = dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime('%Y-%m')
    hist[m] += 1
    if m >= '2022-01':
        out.write(line.decode('utf-8')); kept += 1
out.close()
json.dump({'total': n, 'kept_2022plus': kept, 'bad': bad, 'por_mes': dict(sorted(hist.items()))},
          open(sys.argv[1] + '.hist.json', 'w'), indent=0)
print('total', n, 'kept', kept, 'bad', bad)
