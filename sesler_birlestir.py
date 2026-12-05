# Parçaları ses paketlerinde birleştirir: audio/p*.bin + audio/index.json
import json, os, glob, collections
items = json.load(open('sesler_liste.json', encoding='utf-8'))
LIMIT = 12 * 1024 * 1024
groups = collections.OrderedDict()
for pk in ['w', 'lis', 'rkisa', 'e', 'rdunya', 'rsherlock', 'rturk0', 'rturk1']: groups[pk] = []
for i, (v, t, pk) in enumerate(items): groups.setdefault(pk, []).append(i)
os.makedirs('audio', exist_ok=True)
for f in glob.glob('audio/p*.bin'): os.remove(f)
index, packs, miss = {}, [], 0
for pk, lst in groups.items():
    part, buf, off = 0, None, 0
    def open_pack():
        global packs
        name = f'p_{pk}{part}.bin'; packs.append({'f': name, 'g': pk, 'b': 0}); return open('audio/' + name, 'wb')
    buf = None
    for i in lst:
        fn = f'clips/{i}.ogg'
        if not os.path.exists(fn): miss += 1; continue
        data = open(fn, 'rb').read()
        if buf is None or off + len(data) > LIMIT:
            if buf: buf.close(); part += 1
            buf = open_pack(); off = 0
        buf.write(data)
        v, t, _ = items[i]
        index[v + '|' + t] = [len(packs) - 1, off, len(data)]
        off += len(data); packs[-1]['b'] = off
    if buf: buf.close()
import hashlib
for pk_ in packs:
    data = open('audio/' + pk_['f'], 'rb').read()
    nm = pk_['f'].replace('.bin', '_' + hashlib.md5(data).hexdigest()[:8] + '.bin')
    os.rename('audio/' + pk_['f'], 'audio/' + nm); pk_['f'] = nm
json.dump({'v': 1, 'packs': packs, 'k': index}, open('audio/index.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('paket', len(packs), 'parça', len(index), 'eksik', miss, 'toplam MB', round(sum(p['b'] for p in packs) / 1048576, 1))
if len(index) < len(items) * 0.9:
    raise SystemExit('Seslerin çoğu eksik, kaydedilmiyor. Önce uret adımlarındaki hatalara bak.')
