import csv, json
import duckdb, shapely

csv.field_size_limit(1 << 30)
R = duckdb.sql("select tags, wkt from 'data/oh.parquet'").fetchall()
G = shapely.from_wkt([w for _, w in R])
T = shapely.STRtree(G)
for f in csv.DictReader(open('data/unsplit-wkt.csv')):
    p = f"data/osm/{f['id']}.json"
    d = json.load(open(p))
    d['elements'] = [e for e in d['elements'] if 'oh' not in e]
    for i in T.query(shapely.from_wkt(f['wkt']).envelope):
        for q in shapely.get_parts(G[i]):
            c = q.exterior.coords if q.geom_type == 'Polygon' else q.coords
            d['elements'].append({'oh': 1, 'tags': dict(R[i][0]), 'geometry':
                                  [{'lon': x, 'lat': y} for x, y in c]})
    json.dump(d, open(p, 'w'))
