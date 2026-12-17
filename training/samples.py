import csv, os
import numpy as np
from mosaic import (O, rows, yes, sites, chips, levels, mask, px, fits, at,
                    upto, cut)

g = np.random.default_rng(int(os.environ.get('SEED', 0)))
T = [i for i, s in sites.items() if s['split'] == 'train']
tr, ng = (sorted(i for i in T if (sites[i]['kind'] == 'none') == b)
          for b in (0, 1))
P = {}
for r in rows('points'):
    if r['id'] in tr:
        P.setdefault(r['id'], {}).setdefault(r['detection'], []).append(r)
F, pick = sorted(P), lambda L, p=None: L[g.choice(len(L), p=p)]
cl = lambda L: np.array([sum(float(sites[i]['hectares']) >= t
                               for t in (50, 200)) for i in L])


def wt(L, lo):
    c = cl(L)
    n = np.bincount(c, minlength=3)
    return (np.maximum(n / n.sum(), lo) * (n > 0) / np.maximum(n, 1))[c] * [
        1 + (int(sites[i]['neighbours']) > 0) for i in L]


def lv(L, f):
    a = upto(L, f)
    b = L[len(a):]
    return pick(b if b and g.random() < wide else a)


E = lambda k, d: float(os.environ.get(k, d))
wide, u, v = E('WIDE', 0), wt(tr, .2), wt(F, E('BIG', .1))
w = csv.writer(open(f'{O}/samples.csv', 'w'))
w.writerow(('id', 'k', 'y', 'x', 'flip', 'rot', 'kind', 'exterior',
            'neighbours'))
real, none = E('REAL', .5), E('NONE', 0)
for _ in range(int(os.environ['SAMPLES'])):
    if none and g.random() < none:
        i, k, e, t = pick(ng), 0, 0, 'none'
        y, x = (int(chips[i, 0][c]) // 2 + g.integers(-128, 129)
                for c in 'hw')
    elif g.random() < real:
        i = pick(F, v / v.sum())
        L = sorted(P[i][pick(sorted(P[i]))], key=lambda r: int(r['k']))
        r = lv(L, lambda r: yes(r['fits']))
        k, y, x, e, t = (*map(int, (r['k'], r['y'], r['x'])),
                         yes(r['exterior']), r.get('source', 'flare'))
    else:
        i = pick(tr, u / u.sum())
        j = g.integers(len(px(i)[0]))
        y, x = px(i)[0][j], px(i)[1][j]
        k, y, x = lv([(k, *at(i, y, x, k)) for k in levels(i)],
                     lambda q: fits(i, *q))
        e, t = 0, 'synthetic'
    w.writerow((i, k, y, x, g.integers(2), g.integers(4), t, e,
                int(cut(mask(i, k, '.others'), y, x).any())))
