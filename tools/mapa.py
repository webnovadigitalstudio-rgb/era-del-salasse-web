"""Dibuixa el mapa de "la carta és un mapa" (src/mapa.svg) amb dades d'OpenStreetMap.

tools/dades-mapa.json  pobles, pantà de Sant Antoni i Noguera Pallaresa (Nominatim, © OpenStreetMap)
PINS                   topònims de la carta trobats a l'OpenStreetMap (a confirmar amb la casa)
Ús: python tools/mapa.py
"""
import json, math
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
D = json.loads((ARREL / 'tools' / 'dades-mapa.json').read_text(encoding='utf-8'))

LON0, LON1, LAT0, LAT1 = 0.845, 1.165, 42.135, 42.292
W = 1000
KX = math.cos(math.radians((LAT0 + LAT1) / 2))
H = round(W * (LAT1 - LAT0) / ((LON1 - LON0) * KX))


def xy(lon, lat):
    return (round((lon - LON0) / (LON1 - LON0) * W, 1), round((LAT1 - lat) / (LAT1 - LAT0) * H, 1))


def dins(lon, lat, marge=0.02):
    return LON0 - marge <= lon <= LON1 + marge and LAT0 - marge <= lat <= LAT1 + marge


# pantà
pol = D['Pantà de Sant Antoni']['coordinates'][0]
panta = 'M' + ' L'.join('%s,%s' % xy(x, y) for x, y in pol) + ' Z'
# riu (només el tros que surt al mapa)
riu_pts = [xy(x, y) for x, y in D['Noguera Pallaresa']['coordinates'] if dins(x, y)]
riu = 'M' + ' L'.join('%s,%s' % p for p in riu_pts)

POBLES = [
    ('Salàs de Pallars', 42.2120193, 0.9320870, 'casa'),
    ('Tremp', 42.1669782, 0.8950137, 'gran'),
    ('Talarn', 42.1860349, 0.8995312, ''),
    ('la Pobla de Segur', 42.2473665, 0.9672725, 'gran'),
    ('Claverol', 42.2447632, 0.9864697, ''),
    ('Sant Joan de Vinyafrescal', 42.2282636, 0.9596722, ''),
]
# (pizza o plat, topònim, lat, lon, on)
PINS = [
    ('Escadolles', 'Escadolles', 42.2217786, 0.9418008, 'Salàs de Pallars'),
    ('Barranc de les Bruixes', 'Barranc de les Bruixes', 42.2110657, 0.9127754, 'Salàs de Pallars'),
    ('Fontelles', 'Fontelles', 42.2685012, 0.9479750, 'la Pobla de Segur'),
    ('del Bastús', 'Tros de Bastús', 42.2194200, 0.9911931, 'Conca de Dalt'),
    ('Boumort', 'Cap de Boumort', 42.2350188, 1.1346560, 'serra de Boumort'),
    ('Feixancs', 'los Feixancs', 42.2633679, 0.9157693, 'Toralla'),
    ('els Serrats', 'Serrats', 42.2043827, 0.9834863, 'Aramunt'),
    ('Seixells', 'los Seixells', 42.1824016, 0.8802336, 'Talarn'),
    ('Seixos', 'Seixos', 42.1545463, 0.8894906, 'Talarn'),
]

o = []
o.append(f'<svg class="mapa-svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="mapa-titol" xmlns="http://www.w3.org/2000/svg">')
o.append('<title id="mapa-titol">[[Mapa del Pallars Jussà amb els llocs que donen nom a les pizzes||Mapa del Pallars Jussà con los lugares que dan nombre a las pizzas]]</title>')
o.append('<defs><pattern id="ones" width="14" height="8" patternUnits="userSpaceOnUse"><path d="M0 4 q3.5 -3 7 0 t7 0" fill="none" stroke="currentColor" stroke-width=".8" opacity=".35"/></pattern></defs>')
# serralades decoratives (Boumort i Montsec), dibuixades a mà
muntanyes = []
for lon, lat, mida in [(1.10, 42.245, 34), (1.125, 42.238, 42), (1.148, 42.243, 30), (1.08, 42.252, 26),
                       (1.06, 42.268, 22), (0.875, 42.272, 24), (0.895, 42.283, 20), (1.03, 42.18, 22),
                       (1.05, 42.17, 28), (1.075, 42.162, 22)]:
    x, y = xy(lon, lat)
    muntanyes.append(f'<path d="M{x - mida},{y} L{x},{y - mida * 0.9} L{x + mida},{y}" />')
o.append('<g class="m-muntanyes">' + ''.join(muntanyes) + '</g>')
o.append(f'<path class="m-panta" d="{panta}"/>')
o.append(f'<path class="m-panta-ones" d="{panta}" fill="url(#ones)"/>')
o.append(f'<path class="m-riu" d="{riu}" pathLength="1"/>')
x, y = xy(0.952, 42.2075)
o.append(f'<text class="m-aigua" x="{x}" y="{y}" transform="rotate(-62 {x} {y})">[[Pantà de Sant Antoni||Pantano de Sant Antoni]]</text>')
x, y = xy(0.9705, 42.272)
o.append(f'<text class="m-aigua" x="{x}" y="{y}" transform="rotate(-70 {x} {y})">Noguera Pallaresa</text>')
x, y = xy(1.118, 42.228)
o.append(f'<text class="m-serra" x="{x}" y="{y}">[[Serra de Boumort||Sierra de Boumort]]</text>')

for nom, lat, lon, tipus in POBLES:
    x, y = xy(lon, lat)
    if tipus == 'casa':
        o.append(f'<g class="m-casa" transform="translate({x} {y})"><circle r="16" class="m-casa-ona"/><circle r="7"/>'
                 f'<text x="-10" y="34" text-anchor="end">L\'Era del Salasse</text></g>')
    else:
        r = 4.5 if tipus == 'gran' else 3
        anc = 'end' if nom in ('Tremp', 'Talarn') else 'start'
        dx = -9 if anc == 'end' else 9
        o.append(f'<g class="m-poble{" gran" if tipus else ""}"><circle cx="{x}" cy="{y}" r="{r}"/>'
                 f'<text x="{x + dx}" y="{y + 4}" text-anchor="{anc}">{nom}</text></g>')

for i, (pizza, topo, lat, lon, on) in enumerate(PINS):
    x, y = xy(lon, lat)
    o.append(f'<g class="m-pin" data-pin="{i}" transform="translate({x} {y})" tabindex="0" role="button" '
             f'aria-label="{pizza}: {topo}, {on}"><circle class="m-pin-halo" r="15"/>'
             f'<path class="m-pin-cos" d="M0,0 C-7,-9 -9,-13 -9,-17 a9,9 0 1 1 18,0 c0,4 -2,8 -9,17z"/>'
             f'<circle class="m-pin-ull" cy="-17" r="3.2"/></g>')
o.append('</svg>')
(ARREL / 'src' / 'mapa.svg').write_text('\n'.join(o), encoding='utf-8')
print('src/mapa.svg', W, H)
