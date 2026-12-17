import csv, glob, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def flat(p):
    a = np.asarray(Image.open(p).convert('RGB'), 'float32')
    h, w = (s // 64 * 64 for s in a.shape[:2])
    b = a[:h, :w].reshape(h // 64, 64, w // 64, 64, 3)
    m = b.mean((1, 3))
    f = (b.std((1, 3)).max(-1) < 1.5) & (np.ptp(m, -1) < 6) & \
        (m.min(-1) > 60)
    i, k = p.split('/')[-1].rsplit('.', 2)[:2]
    return i, k, round(float(f.mean()), 3)


if __name__ == '__main__':
    with ProcessPoolExecutor(8) as x, open('data/grey.csv', 'w') as o:
        w = csv.writer(o)
        w.writerow(('id', 'k', 'frac', 'bad'))
        for i, k, f in x.map(flat, sorted(glob.glob('data/m/*.?.jpg')),
                             chunksize=8):
            w.writerow((i, k, f, int(f > .01)))
