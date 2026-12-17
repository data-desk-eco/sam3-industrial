import io, math
from concurrent.futures import ThreadPoolExecutor
import requests
from PIL import Image

N, M = 1024, 2.4
URL = ('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/'
       'MapServer/tile/{}/{}/{}')
S, T = requests.Session(), 16
S.mount('https://', requests.adapters.HTTPAdapter(pool_maxsize=T))


def gpx(lon, lat, z):
    return ((lon + 180) / 360 * 256 * 2 ** z, (1 - math.asinh(math.tan(
        math.radians(lat))) / math.pi) / 2 * 256 * 2 ** z)


def tiles(lat, lon, dz):
    z = round(math.log2(156543.03 * math.cos(math.radians(lat)) / M)) + dz
    cx, cy = gpx(lon, lat, z)
    x0, y0 = round(cx) - N // 2, round(cy) - N // 2
    return z, x0, y0, [(tx, ty) for tx in range(x0 // 256, (x0 + N) // 256 + 1)
                       for ty in range(y0 // 256, (y0 + N) // 256 + 1)]


def esri(z, x, y):
    for _ in range(4):
        try:
            r = S.get(URL.format(z, y, x), timeout=30)
            if r.ok and r.content: return r.content
        except requests.RequestException: pass


def image(get, z, x, y):
    b = get(z, x, y)
    if b is None: raise OSError(f'no tile {z}/{y}/{x}')
    im = Image.open(io.BytesIO(b)).convert('RGB')
    if z > 10 and grey(im):
        a, c = x % 2 * 128, y % 2 * 128
        im = image(get, z - 1, x // 2, y // 2).crop((a, c, a + 128, c + 128))
        im = im.resize((256, 256), Image.LANCZOS)
    return im


def grey(im):
    c = im.getcolors(5537)
    return bool(c) and max(c)[0] > 6e4


def chip(lat, lon, dz, get=esri):
    z, x0, y0, ts = tiles(lat, lon, dz)
    im = Image.new('RGB', (N + 512, N + 512))
    with ThreadPoolExecutor(T) as e:
        for (tx, ty), t in zip(ts, e.map(lambda t: image(get, z, *t), ts)):
            im.paste(t, ((tx - x0 // 256) * 256, (ty - y0 // 256) * 256))
    a, b, k = x0 % 256, y0 % 256, 256 * 2 ** z
    inv = lambda x, y: ((x + x0) / k * 360 - 180, math.degrees(math.atan(
        math.sinh(math.pi * (1 - 2 * (y + y0) / k)))))
    return im.crop((a, b, a + N, b + N)), inv
