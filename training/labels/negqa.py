import csv, random, sys
from PIL import Image, ImageDraw

O = 'data/neg'
L = list(csv.DictReader(open(f'{O}/class.csv')))
L = random.Random(int((sys.argv[1:] or [0])[0])).sample(L, 48)
S = Image.new('RGB', (8 * 320, 6 * 320))
D = ImageDraw.Draw(S)
for q, r in enumerate(L):
    x, y = q % 8 * 320, q // 8 * 320
    S.paste(Image.open(f"{O}/m/{r['id']}.0.jpg").crop((128, 128, 1152, 1152))
            .resize((320, 320)), (x, y))
    D.rectangle((x, y, x + 319, y + 14), (0, 0, 0))
    D.text((x + 2, y + 1), f"{r['id']} {r['class']} {r['split']}", 'yellow')
    D.ellipse((x + 156, y + 156, x + 164, y + 164), outline='red')
S.save(sys.argv[2] if sys.argv[2:] else f'{O}/qa.jpg', quality=88)
