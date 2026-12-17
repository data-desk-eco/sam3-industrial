import csv, functools, os, sys
import duckdb, numpy as np, torch
from scipy import ndimage
from mosaic import (O, rows, yes, sites, chips, levels, jpg, mask, px, at,
                    cut, fits)
sys.path.insert(0, 'engine')
import model

out = sys.argv[1]
V = sorted(i for i, s in sites.items() if s['split'] == 'val')
Q, U = {}, {}
for r in rows('points'):
    if r['id'] in V:
        Q.setdefault(q := (r['id'], r['detection']), {})[int(r['k'])] = (
            int(r['y']), int(r['x'])), yes(r['exterior'])
        U[q] = r.get('source', 'flare')
for i in (i for i in V if sites[i]['kind'] != 'none'):
    U[i, ''] = 'synthetic'
    j = len(px(i)[0]) // 2
    Q[i, ''] = {k: (tuple(at(i, px(i)[0][j], px(i)[1][j], k)), 0)
                for k in levels(i)}


@functools.cache
def chip(q, k):
    (y, x), _ = Q[q][k]
    return cut(jpg(q[0], k), y, x),


@functools.cache
def others(i, k):
    l = ndimage.label(mask(i, k, '.others'))[0]
    return l, np.bincount(l.ravel())


new = not os.path.exists(out)
h = open(out, 'a')
w = csv.writer(h)
new and w.writerow(('ckpt', 'id', 'detection', 'source', 'region', 'hectares',
            'exterior', 'k', 'score', 'iou', 'neighbours', 'joined', 'edge',
            'fit', 'area'))
M = model.load().cuda().eval()
for f in sys.argv[2:]:
    f == 'stock' or M.load_state_dict(torch.load(f, 'cpu'), strict=False)
    for q in sorted(Q):
        i, s = q[0], sites[q[0]]
        k, m, p, _ = model.zoom(M, lambda k: k in Q[q] and chip(q, k) or None)
        (y, x), e = Q[q][k]
        t, (l, n) = cut(mask(i, k), y, x) > 0, others(i, k)
        a = (m & t).sum()
        l, b = cut(l, y, x), n >= 400
        b[0] = 0
        c = np.bincount(l[m], minlength=len(n))
        w.writerow((os.path.basename(f), i, q[1], U[q], s['region'],
                    s['hectares'], e, k, round(float(p), 4),
                    round(a / (m.sum() + mask(i, k).sum() - a), 4)
                    if px(i)[0].size else '',
                    int(b[np.unique(l)].any()), int((b & (c > n / 2)).any()),
                    int(np.r_[m[0], m[-1], m[:, 0], m[:, -1]].mean() >= .02),
                    next((k for k in sorted(Q[q]) if px(i)[0].size and fits(
                        i, k, *Q[q][k][0])), 3),
                    round(m.sum() * float(chips[i, k]['mpp']) ** 2 / 1e4, 2)))
h.close()
duckdb.sql(open('training/val.sql').read().replace('VAL', out[:-4]))
for f in ('choice', 'gates'): print(open(f'{out[:-4]}-{f}.csv').read())
