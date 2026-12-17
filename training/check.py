import os
import numpy as np
from mosaic import O, rows, sites, chips, mask

ha = {i: float(s['hectares']) for i, s in sites.items()}
bad = []
for (i, k), c in chips.items():
    f = [f'{O}/m/{i}.{k}{e}' for e in ('.jpg', '.png', '.others.png')]
    if not all(map(os.path.exists, f)): bad.append(('missing', i, k)); continue
    m = mask(i, k)
    if not m.any(): bad.append(('empty', i, k))
    r = m.sum() * float(c['mpp']) ** 2 / 1e4 / ha[i]
    if abs(r - 1) > .05: bad.append(('area', i, k, round(r, 3)))
for p in rows('points'):
    c, y, x = chips[p['id'], int(p['k'])], int(p['y']), int(p['x'])
    if not (512 <= y <= int(c['h']) - 512 and 512 <= x <= int(c['w']) - 512):
        bad.append(('crop', p['id'], p['k'], y, x))
sp = {s['split'] for s in sites.values()}
v = {i for i, s in sites.items() if s['split'] == 'val'}
t = {i for i, s in sites.items() if s['split'] == 'train'}
print(len(chips), 'levels', len(sites), 'sites', sp, 'overlap', len(v & t))
print(len(bad), 'problems')
for b in bad[:40]: print(*b)
