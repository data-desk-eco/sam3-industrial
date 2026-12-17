import io, os, re, sys, time
import requests

U = 'https://api.heigit.org/ohsome-api/v2/extraction/features.parquet'


def key():
    r = os.environ.pop('RAW', '').strip()
    kv = dict(re.findall(r'^\s*(?:export\s+)?(\w+)\s*=\s*"?([^"\n]*)"?', r,
                         re.M))
    return next((v for k, v in kv.items() if re.search('KEY|TOKEN', k, re.I)),
                next(iter(kv.values()), r))


K = key()


def get(aoi, flt, out):
    for i in range(5):
        for h in (K, 'Bearer ' + K):
            r = requests.post(U, json={'filter': flt, 'aoi': aoi,
                                       'time': 'latest', 'clip': False},
                              headers={'authorization': h,
                                       'User-Agent': 'block-splitter/0.1'},
                              timeout=300)
            if r.ok:
                open(out, 'wb').write(r.content)
                return r.status_code, len(r.content)
            if r.status_code not in (401, 403): break
        if r.status_code in (401, 403): return r.status_code, 0
        time.sleep(5 * 2 ** i)
    return r.status_code, 0


if __name__ == '__main__':
    import csv, shapely
    from concurrent.futures import ThreadPoolExecutor
    csv.field_size_limit(1 << 30)
    O = 'data/oh'
    os.makedirs(O, exist_ok=True)
    F = [shapely.from_wkt(f['wkt']).envelope.buffer(.0005).envelope
         for f in csv.DictReader(open(sys.argv[1]))]
    flt = ('(barrier in (fence, wall) and type:way) or ((landuse=industrial'
           ' or man_made=works or industrial=*) and geometry:polygon)')
    B = [(i, shapely.MultiPolygon(F[i:i + 20]).wkt)
         for i in range(0, len(F), 20)]
    with ThreadPoolExecutor(3) as x:
        for r in x.map(lambda b: get(b[1], flt, f'{O}/{b[0]:04d}.parquet'),
                       B):
            print(*r, flush=True)
