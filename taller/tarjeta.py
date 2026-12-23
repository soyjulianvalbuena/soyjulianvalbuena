"""Dibuja la tarjeta de actividad del perfil. Solo usa Python: sin servicios de terceros ni librerías.

Lee el calendario público de contribuciones, se queda con los últimos tres meses y escribe arte/actividad-claro.svg y arte/actividad-oscuro.svg.
Lo corre GitHub cada día (.github/workflows/actualizar.yml). A mano: python taller/tarjeta.py
"""
import calendar
import json
import os
import subprocess
import urllib.request
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LETRAS = json.loads((RAIZ / 'taller' / 'letras.json').read_text(encoding='utf-8'))
USUARIO = 'soyjulianvalbuena'
TEMAS = {
    'claro': dict(fondo='#FBF8F5', borde='#E7E0D8', tinta='#1C1917', suave='#69635D', oro='#B08D46', riel='#E8D9BC'),
    'oscuro': dict(fondo='#1C1917', borde='#3A342E', tinta='#FBF8F5', suave='#A8A29A', oro='#C5A059', riel='#453924'),
}
MESES = 'ene feb mar abr may jun jul ago sep oct nov dic'.split()


def texto(t, x, y, cuerpo, color, fuente='sans', ancla='inicio', lugares=None):
    """Escribe con trazos, para que se vea igual en cualquier equipo."""
    f, k = LETRAS[fuente], cuerpo / 1000
    ancho = lugares[-1] if lugares else sum(f[c][0] for c in t)
    x -= {'inicio': 0, 'medio': ancho * k / 2, 'fin': ancho * k}[ancla]
    partes, corre = [], 0
    for i, c in enumerate(t):
        avance, trazo = f[c]
        if trazo:
            partes.append(f'<path transform="translate({lugares[i] if lugares else corre:.0f} 0)" d="{trazo}"/>')
        corre += avance
    return f'<g fill="{color}" transform="translate({x:.1f} {y}) scale({k:.4f} {-k:.4f})">{"".join(partes)}</g>'


def dias():
    consulta = '{user(login:"%s"){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}' % USUARIO
    clave = os.environ.get('GITHUB_TOKEN') or subprocess.run(['gh', 'auth', 'token'], capture_output=True, text=True, check=True).stdout.strip()
    pedido = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': consulta}).encode(),
                                    {'Authorization': f'Bearer {clave}', 'User-Agent': 'perfil'})
    with urllib.request.urlopen(pedido, timeout=30) as r:
        datos = json.load(r)
    calendario = datos['data']['user']['contributionsCollection']['contributionCalendar']
    lista = [(d['date'], d['contributionCount']) for s in calendario['weeks'] for d in s['contributionDays']]
    hoy = date.fromisoformat(lista[-1][0])
    a, m = (hoy.year, hoy.month - 3) if hoy.month > 3 else (hoy.year - 1, hoy.month + 9)
    desde = date(a, m, min(hoy.day, calendar.monthrange(a, m)[1])).isoformat()
    return [d for d in lista if d[0] > desde]


def rachas(lista):
    """Racha actual y la más larga. Un día de hoy todavía en cero no rompe la racha."""
    larga = corre = 0
    for _, n in lista:
        corre = corre + 1 if n else 0
        larga = max(larga, corre)
    if lista and not lista[-1][1]:
        corre = 0
        for _, n in reversed(lista[:-1]):
            if not n:
                break
            corre += 1
    return corre, larga


def miles(n):
    return f'{n:,}'.replace(',', '.')


def dibujar(lista, tema):
    c = TEMAS[tema]
    total = sum(n for _, n in lista)
    actual, larga = rachas(lista)
    activos = sum(1 for _, n in lista if n)
    ancho, alto = 840, 392
    o = [f'<rect x="1" y="1" width="{ancho-2}" height="{alto-2}" rx="16" fill="{c["fondo"]}" stroke="{c["borde"]}" stroke-width="2"/>']
    cifras = [(miles(total), 'contribuciones', 'en tres meses'), (str(activos), 'días' if activos != 1 else 'día', 'de trabajo'),
              (str(larga), 'días' if larga != 1 else 'día', 'racha más larga'), (str(actual), 'días' if actual != 1 else 'día', 'racha de hoy')]
    for x, (n, a, b) in zip((40, 296, 472, 672), cifras):
        o += [texto(n, x, 104, 80, c['tinta'], 'serif'), texto(a, x, 140, 20, c['tinta']), texto(b, x, 166, 20, c['suave'])]
    tope, base, paso = max(n for _, n in lista) or 1, 328, 760 / len(lista)
    for i, (dia, n) in enumerate(lista):
        x = 40 + i * paso
        h = max(4, 128 * (n / tope) ** .5)
        o.append(f'<rect x="{x:.1f}" y="{base-h:.1f}" width="{paso-3:.1f}" height="{h:.1f}" rx="2" fill="{c["oro"] if n else c["riel"]}"/>')
        if dia.endswith('-01') and i < len(lista) - 4:
            o.append(texto(MESES[int(dia[5:7]) - 1], x, 362, 20, c['suave']))
    leyenda = f'Actividad de Julián Valbuena en GitHub: {miles(total)} contribuciones en los últimos tres meses, {activos} días de trabajo, racha más larga de {larga} días y racha de hoy de {actual}.'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}" role="img" aria-label="{leyenda}">'
            f'<title>{leyenda}</title>{"".join(o)}</svg>\n')


if __name__ == '__main__':
    lista = dias()
    for tema in TEMAS:
        (RAIZ / 'arte' / f'actividad-{tema}.svg').write_text(dibujar(lista, tema), encoding='utf-8', newline='\n')
    print(lista[0][0], 'a', lista[-1][0], sum(n for _, n in lista), 'contribuciones')
