import csv, functools, os
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
O = os.environ.get('DATA', 'data')
D = [O, *filter(None, [os.environ.get('NEGS')])]
rd = lambda d, f: list(csv.DictReader(open(f'{d}/{f}.csv')))
rows = lambda f: [r for d in D if d == O or os.path.exists(f'{d}/{f}.csv')
                  for r in rd(d, f)]
home = {r['id']: d for d in D for r in rd(d, 'sites')}
yes = lambda v: int(v.lower() in ('1', 'true'))
sites = {r['id']: r for r in rows('sites')}
chips = {(r['id'], int(r['k'])): r for r in rows('chips')}
levels = lambda i: [k for k in range(3) if (i, k) in chips]
jpg = lambda i, k: np.asarray(Image.open(f'{home[i]}/m/{i}.{k}.jpg').convert(
    'RGB'))


@functools.cache
def mask(i, k, o=''):
    m = np.asarray(Image.open(f'{home[i]}/m/{i}.{k}{o}.png'))
    assert m.max() <= 1 and m.ndim == 2, (i, k, o)
    return m


@functools.cache
def px(i, k=0):
    return np.nonzero(mask(i, k))


@functools.cache
def box(i, k):
    y, x = px(i, k)
    return y.min(), y.max(), x.min(), x.max()


def fits(i, k, y, x):
    a, b, c, d = box(i, k)
    return a >= y - 512 and b < y + 512 and c >= x - 512 and d < x + 512


def at(i, y, x, k):
    a, b = chips[i, 0], chips[i, k]
    f = 2 ** (int(a['z']) - int(b['z']))
    return (int((int(a[f'{v}0']) + w + .5) / f) - int(b[f'{v}0'])
            for v, w in (('y', y), ('x', x)))


def upto(L, f):
    return L[:next((j + 1 for j, q in enumerate(L) if f(q)), len(L))]


def cut(a, y, x, h=512):
    o = np.zeros((2 * h, 2 * h) + a.shape[2:], a.dtype)
    s = a[max(y - h, 0):y + h, max(x - h, 0):x + h]
    v, u = max(h - y, 0), max(h - x, 0)
    o[v:v + len(s), u:u + s.shape[1]] = s
    return o
