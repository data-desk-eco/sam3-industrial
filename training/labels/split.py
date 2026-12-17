import csv, json, os
import numpy as np, shapely
from pyproj import Transformer

E = 'data'
W = {'motorway': 12, 'trunk': 12, 'primary': 10, 'secondary': 9,
     'tertiary': 8, 'unclassified': 6, 'residential': 6, 'rail': 6,
     'canal': 10, 'river': 10, 'drain': 4}
csv.field_size_limit(1 << 30)


def tf(a, b):
    t = Transformer.from_crs(a, b, always_xy=True).transform
    return lambda g: shapely.transform(g, lambda p: np.column_stack(
        t(*p.T)))


def ok(p):
    return p.area >= 3e4 and p.area / p.length > 15


def split(f):
    g = shapely.from_wkt(f['wkt'])
    c = g.centroid
    crs = f'EPSG:{32601 + 100 * (c.y < 0) + int((c.x + 180) // 6)}'
    fw, bw = tf(4326, crs), tf(crs, 4326)
    G = shapely.make_valid(fw(g))
    B = G.boundary
    els = json.load(open(f"{E}/osm/{f['id']}.json"))['elements']
    cut, sub = [], []
    for e in els:
        if 'geometry' not in e: continue
        t = e.get('tags', {})
        xy = [(q['lon'], q['lat']) for q in e['geometry']]
        if len(xy) < 2: continue
        line = fw(shapely.LineString(xy))
        h = t.get('highway', '').replace('_link', '')
        k = h if h in W else t.get('railway') if t.get('railway') == 'rail' \
            else t.get('waterway') if t.get('waterway') in W else None
        if k:
            for s in shapely.get_parts(line.intersection(G)):
                if s.geom_type == 'LineString' and s.length > 50 and all(
                        B.distance(shapely.Point(p)) < 20
                        for p in (s.coords[0], s.coords[-1])):
                    cut.append(s.buffer(W[k] if '_link' not in
                                        t.get('highway', '') else 6))
        elif xy[0] == xy[-1] and len(xy) > 3 and (
                t.get('landuse') == 'industrial' or t.get('man_made') ==
                'works' or 'industrial' in t or t.get('barrier') in
                ('fence', 'wall')):
            p = shapely.make_valid(shapely.Polygon(line.coords))
            i = p.intersection(G)
            if i.area >= 3e4 and i.area >= .9 * p.area and \
                    i.area < .95 * G.area:
                sub.append(i)
    pieces, how = [], None
    if len(sub) >= 2:
        sub = sorted(sub, key=lambda p: -p.area)
        keep = []
        for p in sub:
            if all(p.intersection(q).area < .2 * p.area for q in keep):
                keep.append(p)
        if len(keep) >= 2 and sum(p.area for p in keep) >= .7 * G.area:
            pieces, how = keep, 'osm-polygons'
    if not pieces and cut:
        pieces = [p for p in shapely.get_parts(
            G.difference(shapely.union_all(cut))) if ok(p)]
        how = 'dividers'
    pieces = [p for p in pieces if ok(p)]
    if len(pieces) < 2: return f, []
    return f, [(f"{f['id']}_s{n}", how, bw(p), round(p.area / 1e4, 1))
               for n, p in enumerate(sorted(pieces, key=lambda p: -p.area),
                                     1)]


if __name__ == '__main__':
    N = {}
    for r in csv.DictReader(open(f'{E}/near.csv')):
        N.setdefault(r['id'], []).append(r['wkt'])
    F = [f for f in csv.DictReader(open(f'{E}/multi.csv'))
         if os.path.exists(f"{E}/osm/{f['id']}.json")]
    with open(f'{E}/pieces.csv', 'w') as o, open(f'{E}/unsplit.csv', 'w') \
            as u, open(f'{E}/near-split.csv', 'w') as n:
        w, v, x = csv.writer(o), csv.writer(u), csv.writer(n)
        x.writerow(('id', 'wkt'))
        w.writerow(('id', 'archive_id', 'kind', 'tier', 'hectares', 'lat',
                    'lon', 'pr', 'wkt', 'parent', 'how', 'pwkt'))
        v.writerow(('id', 'kind', 'hectares'))
        for f, P in map(split, F):
            if not P: v.writerow((f['id'], f['kind'], f['hectares']))
            for i, how, p, ha in P:
                c = p.centroid
                x.writerows((i, q[2].wkt) for q in P if q[0] != i)
                x.writerows((i, q) for q in N.get(f['id'], []))
                w.writerow((i, f['archive_id'], f['kind'], 'split', ha,
                            round(c.y, 6), round(c.x, 6), '', p.wkt, f['id'],
                            how, f['wkt']))
