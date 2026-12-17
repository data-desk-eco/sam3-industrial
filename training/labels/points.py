import csv, os
import numpy as np
from PIL import Image
from sheet import E, gpx, rd

Image.MAX_IMAGE_PIXELS = None
F = rd(os.environ.get('PO', f'{E}/points-ok.csv'))
V = os.environ.get('V', '')
with open(f'{E}/points{V}.csv', 'w') as o:
    w = csv.writer(o)
    w.writerow(('id', 'k', 'detection', 'y', 'x', 'exterior', 'fits',
                'source'))
    for c in csv.DictReader(open(f'{E}/chips{V}.csv')):
        i, z, x0, y0 = c['id'], int(c['z']), int(c['x0']), int(c['y0'])
        m = np.asarray(Image.open(f"{E}/m/{i}.{c['k']}.png"))
        ys, xs = np.nonzero(m)
        for r in F[i]:
            x, y = (int(v - u) for v, u in
                    zip(gpx(float(r['lon']), float(r['lat']), z), (x0, y0)))
            f = len(ys) and ys.min() >= y - 512 and ys.max() < y + 512 and \
                xs.min() >= x - 512 and xs.max() < x + 512
            w.writerow((i, c['k'], r['detection'], y, x, int(not m[y, x]),
                        int(bool(f)), r['source']))
