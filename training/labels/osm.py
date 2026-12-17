import csv, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import requests, shapely

O = 'data/osm'
U = ['https://maps.mail.ru/osm/tools/overpass/api/interpreter',
     'https://overpass-api.de/api/interpreter']
Q = """[out:json][timeout:90];(
way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|\
residential)(_link)?$"]({b});
way["railway"="rail"]({b});
way["waterway"~"^(canal|river|drain)$"]({b});
way["natural"="water"]({b});
way["landuse"="industrial"]({b});
way["man_made"="works"]({b});
way["industrial"]({b});
way["barrier"~"^(fence|wall)$"]({b}););out geom;"""
H = {'User-Agent': 'block-splitter/0.1'}
csv.field_size_limit(1 << 30)


def get(f):
    p = f"{O}/{f['id']}.json"
    if os.path.exists(p): return 1
    a, b, c, d = shapely.from_wkt(f['wkt']).bounds
    q = Q.format(b=f'{b - .0005},{a - .0005},{d + .0005},{c + .0005}')
    for i in range(6):
        try:
            r = requests.post(U[(i + hash(p)) % 2], data={'data': q}, headers=H,
                              timeout=120)
            if r.ok and r.content.startswith(b'{'):
                open(p + '.part', 'wb').write(r.content)
                os.replace(p + '.part', p)
                return 1
        except requests.RequestException: pass
        time.sleep(5 * 2 ** i)
    print('fail', f['id'], flush=True)
    return 0


os.makedirs(O, exist_ok=True)
F = sorted(csv.DictReader(open(sys.argv[1])), key=lambda f: (
    float(f['hectares']) < 200, f['kind'] not in ('lng_terminal',
    'refinery'), -float(f['hectares'])))
with ThreadPoolExecutor(4) as x:
    print(sum(x.map(get, F)), 'of', len(F), flush=True)
