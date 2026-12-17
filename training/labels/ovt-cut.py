import csv, os, sys
from concurrent.futures import ThreadPoolExecutor
import cut
from sheet import get, rd

E = cut.E = 'data/ovt'
cut.L, cut.A = 1, {}
os.makedirs(f'{E}/m', exist_ok=True)
I = {r['id'] for r in csv.DictReader(open(sys.argv[1]))}
fac = [f for f in csv.DictReader(open(f'{E}/cand.csv')) if f['id'] in I]
F, N = rd(f'{E}/nofl.csv'), rd(f'{E}/near.csv')
T = sorted({t for f in fac for t in cut.site(f, F, N, True)})
print(len(fac), 'sites', len(T), 'tiles', flush=True)
with ThreadPoolExecutor(48) as x: list(x.map(lambda t: get(*t), T))
new = not os.path.exists(f'{E}/chips.csv')
with ThreadPoolExecutor(16) as x, open(f'{E}/chips.csv', 'a') as o:
    w = csv.writer(o)
    if new: w.writerow(('id', 'k', 'z', 'x0', 'y0', 'w', 'h', 'mpp', 'date'))
    for r in x.map(lambda f: cut.site(f, F, N), fac): w.writerows(r)
