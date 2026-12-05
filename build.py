"""Genera index.html (català) i es/index.html (castellà) a partir de src/pagina.html.

Marques de la plantilla:
  [[text en català||texto en castellano]]   (pot ocupar diverses línies)
  {{R}}          prefix de ruta cap a l'arrel ('' a la pàgina CA, '../' a la ES)
  {{LANG}}       'ca' o 'es'
  {{ALT}}        enllaç a l'altra llengua
  {{IMG:nom}}    src + srcset + width/height de assets/img/nom-<amplada>.webp
  {{I:nom}}      icona de Phosphor (assets/icons/nom.svg) com a <svg><use>
  {{SPRITE}}     on s'insereixen les icones fetes servir (un sol cop)
  {{MAPA}}       el mapa de src/mapa.svg (el genera tools/mapa.py)
  {{V}}          número de versió per evitar la memòria cau del CSS i el JS
  {{URL}}        adreça pública de l'arrel (per a og:image, hreflang i JSON-LD);
                 canvieu URL quan la web tingui domini propi
Ús: python build.py   (des de la carpeta de la web)
No feu servir dos claudàtors seguits dins la pàgina: xoquen amb les marques d'idioma.
"""
import re
from pathlib import Path
from PIL import Image

ARREL = Path(__file__).resolve().parent
src = (ARREL / 'src' / 'pagina.html').read_text(encoding='utf-8')
src = src.replace('{{MAPA}}', (ARREL / 'src' / 'mapa.svg').read_text(encoding='utf-8'))
PAR = re.compile(r'\[\[(.*?)\|\|(.*?)\]\]', re.S)
IMG = re.compile(r'\{\{IMG:([a-z0-9\-]+)\}\}')
ICO = re.compile(r'\{\{I:([a-z0-9\-]+)\}\}')
DIR_IMG = ARREL / 'assets' / 'img'
DIR_ICO = ARREL / 'assets' / 'icons'
URL = 'https://webnovadigitalstudio-rgb.github.io/era-del-salasse-web/'
V = str(int(__import__('time').time()))


def variants(nom):
    fitxers = sorted(DIR_IMG.glob(f'{nom}-*.webp'), key=lambda p: int(p.stem.rsplit('-', 1)[1]))
    if not fitxers:
        raise SystemExit(f'Falta la imatge {nom}')
    return [(p.name, *Image.open(p).size) for p in fitxers]


def img_attrs(nom, r):
    v = variants(nom)
    petit, gran = v[0], v[-1]
    srcset = ', '.join(f'{r}assets/img/{n} {w}w' for n, w, _ in v)
    return f'src="{r}assets/img/{petit[0]}" srcset="{srcset}" width="{gran[1]}" height="{gran[2]}"'


def sprite(noms):
    simbols = []
    for nom in sorted(noms):
        svg = (DIR_ICO / f'{nom}.svg').read_text(encoding='utf-8')
        cos = re.search(r'<svg[^>]*>(.*)</svg>', svg, re.S).group(1)
        simbols.append(f'<symbol id="i-{nom}" viewBox="0 0 256 256">{cos}</symbol>')
    return '<svg xmlns="http://www.w3.org/2000/svg" style="display:none">' + ''.join(simbols) + '</svg>'


icones = set(ICO.findall(src))
for nom in icones:
    if not (DIR_ICO / f'{nom}.svg').exists():
        raise SystemExit(f'Falta la icona {nom}')

for lang, desti, r, alt in (('ca', ARREL / 'index.html', '', 'es/'), ('es', ARREL / 'es' / 'index.html', '../', '../')):
    html = PAR.sub(lambda m: m.group(1) if lang == 'ca' else m.group(2), src)
    html = IMG.sub(lambda m: img_attrs(m.group(1), r), html)
    html = ICO.sub(lambda m: f'<svg class="ic" aria-hidden="true"><use href="#i-{m.group(1)}"/></svg>', html)
    html = html.replace('{{SPRITE}}', sprite(icones))
    html = html.replace('{{URL}}', URL).replace('{{R}}', r).replace('{{LANG}}', lang).replace('{{ALT}}', alt).replace('{{V}}', V)
    if '[[' in html or '||]]' in html or '{{' in html:
        raise SystemExit(f'Marca sense tancar a la versió {lang}')
    if '—' in html or '–' in html:
        raise SystemExit(f'Hi ha un guió llarg a la versió {lang}')
    desti.parent.mkdir(exist_ok=True)
    desti.write_text(html, encoding='utf-8', newline='\n')
    print('ok', desti.relative_to(ARREL))
