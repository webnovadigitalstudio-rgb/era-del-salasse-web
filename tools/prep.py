"""Prepara les imatges de la web a partir de les fonts originals (_fonts/, fora del repo).

_fonts/ig     portades dels posts d'Instagram @leradelsalasse (/p/<codi>/media/?size=l)
_fonts/gmaps  foto de portada de la fitxa de Google Maps (la terrassa amb les llumetes)
_fonts/carta  la carta publicada a Instagram (abril 2025), només per consultar-la

Ús: python tools/prep.py   (des de l'arrel del projecte)
Genera assets/img/<nom>-<amplada>.webp
"""
from pathlib import Path
from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
F = ARREL / '_fonts'
OUT = ARREL / 'assets' / 'img'
OUT.mkdir(parents=True, exist_ok=True)

# nom: (font, retall en fraccions (x0, y0, x1, y1) o None, amplades)
IMATGES = {
    'barra':      (F / 'ig' / 'DekOQvoMOIg.jpg', None, (1080, 640)),
    'terrassa':   (F / 'gmaps' / 'g0.jpg', None, (1185, 700)),
    'ou-com-balla': (F / 'ig' / 'Dd_841ysW3G.jpg', None, (1080, 640)),
    'amanida':    (F / 'ig' / 'De2RUE9MKHb.jpg', None, (1080, 640)),
    'tiramisu':   (F / 'ig' / 'DeRlf9oMSxF.jpg', None, (1080, 640)),
    'barranc':    (F / 'ig' / 'DfIApa3M7C-.jpg', None, (1080, 640)),
    'nadal':      (F / 'ig' / 'DgiD0iAheAa.jpg', None, (1080, 640)),
    'pa-tomaquet': (F / 'ig' / 'DgP4EoMNo4-.jpg', (0.075, 0.445, 0.925, 0.935), (900, 560)),
}

for nom, (font, retall, amplades) in IMATGES.items():
    im = Image.open(font).convert('RGB')
    if retall:
        w, h = im.size
        im = im.crop((int(retall[0] * w), int(retall[1] * h), int(retall[2] * w), int(retall[3] * h)))
    for a in amplades:
        a = min(a, im.width)
        r = im.resize((a, round(im.height * a / im.width)), Image.LANCZOS)
        desti = OUT / f'{nom}-{a}.webp'
        r.save(desti, 'WEBP', quality=80, method=6)
        print(desti.name, r.size)

# imatge per compartir (og:image), 1200x630, de la terrassa
im = Image.open(F / 'gmaps' / 'g0.jpg').convert('RGB')
w, h = im.size
cw = min(w, round(h * 1200 / 630))
x0 = (w - cw) // 2
og = im.crop((x0, 0, x0 + cw, round(cw * 630 / 1200))).resize((1200, 630), Image.LANCZOS)
og.save(OUT / 'og.jpg', 'JPEG', quality=84, optimize=True, progressive=True)
print('og.jpg', og.size)
