"""Converteix els fotogrames de Blender (blender/vol.py) en la seqüència WebP del hero.

Ús: python tools/seq.py <carpeta amb f_0001.png ... f_0150.png> [<fotograma final en alta>]
Genera:
  assets/seq/d/0001.webp ... 0150.webp   escriptori, 1280 px
  assets/seq/m/0001.webp ... 0075.webp   mòbil, un de cada dos, 960 px
  assets/seq/poster.webp                 el primer fotograma (fons mentre carrega)
  assets/img/og.jpg                      1200x630 per compartir, del fotograma final
"""
import sys
from pathlib import Path
from PIL import Image

ARREL = Path(__file__).resolve().parent.parent
ORIG = Path(sys.argv[1])
FINAL = Path(sys.argv[2]) if len(sys.argv) > 2 else None
D = ARREL / 'assets' / 'seq' / 'd'
M = ARREL / 'assets' / 'seq' / 'm'
D.mkdir(parents=True, exist_ok=True)
M.mkdir(parents=True, exist_ok=True)

fitxers = sorted(ORIG.glob('f_*.png'))
assert len(fitxers) == 150, f'calen 150 fotogrames, n\'hi ha {len(fitxers)}'
mida_d = mida_m = 0
for i, f in enumerate(fitxers):
    im = Image.open(f).convert('RGB')
    if im.width != 1280:
        im = im.resize((1280, round(im.height * 1280 / im.width)), Image.LANCZOS)
    desti = D / f'{i + 1:04d}.webp'
    im.save(desti, 'WEBP', quality=72, method=6)
    mida_d += desti.stat().st_size
    if i % 2 == 0:
        m = im.resize((960, round(im.height * 960 / im.width)), Image.LANCZOS)
        dm = M / f'{i // 2 + 1:04d}.webp'
        m.save(dm, 'WEBP', quality=68, method=6)
        mida_m += dm.stat().st_size
    if i == 0:
        im.save(ARREL / 'assets' / 'seq' / 'poster.webp', 'WEBP', quality=70, method=6)

final = Image.open(FINAL if FINAL else fitxers[-1]).convert('RGB')
w, h = final.size
alt = round(w * 630 / 1200)
og = final.crop((0, max(0, (h - alt) // 2), w, max(0, (h - alt) // 2) + alt)).resize((1200, 630), Image.LANCZOS)
og.save(ARREL / 'assets' / 'img' / 'og.jpg', 'JPEG', quality=84, optimize=True, progressive=True)
print(f'escriptori {mida_d / 1e6:.1f} MB, mòbil {mida_m / 1e6:.1f} MB')
