"""Pone en el README las herramientas que de verdad uso, contando en cuántos proyectos aparece cada una.

Corre en mi computador, con mi sesión de GitHub, porque mis proyectos son privados:  python taller/herramientas.py
Solo escribe nombres de herramientas de la lista de abajo. Nunca nombres de proyectos, de clientes ni textos suyos.
    --ver   muestra la cuenta y no cambia nada
"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

README = Path(__file__).resolve().parent.parent / 'README.md'
MINIMO, MAXIMO, MESES = 3, 14, 12

# nombre público: (lenguaje de GitHub, paquete de package.json, palabra en los documentos del proyecto)
LISTA = {
    'WordPress': (None, None, r'wordpress'),
    'Elementor': (None, None, r'elementor'),
    'WooCommerce': (None, None, r'woocommerce'),
    'JetEngine': (None, None, r'jetengine'),
    'Shopify': (None, r'@shopify/', r'shopify'),
    'PHP': ('PHP', None, None),
    'JavaScript': ('JavaScript', None, None),
    'TypeScript': ('TypeScript', None, None),
    'Python': ('Python', None, None),
    'React': (None, r'react$', None),
    'Next.js': (None, r'next$', None),
    'Vite': (None, r'vite$', None),
    'Tailwind CSS': (None, r'tailwindcss$', None),
    'Supabase': (None, r'@supabase/', None),
    'Vercel': (None, None, r'vercel'),
}
CONSULTA = '''query($c:String){viewer{repositories(first:25,after:$c,ownerAffiliations:OWNER,isFork:false){pageInfo{hasNextPage endCursor}
nodes{name pushedAt languages(first:12,orderBy:{field:SIZE,direction:DESC}){totalSize edges{size node{name}}}
p:object(expression:"HEAD:package.json"){...on Blob{text}} h:object(expression:"HEAD:HANDOFF.md"){...on Blob{text}}
c:object(expression:"HEAD:CLAUDE.md"){...on Blob{text}} r:object(expression:"HEAD:README.md"){...on Blob{text}}}}}}'''


def proyectos():
    cursor = None
    while True:
        orden = ['gh', 'api', 'graphql', '-f', 'query=' + CONSULTA] + (['-f', 'c=' + cursor] if cursor else [])
        r = json.loads(subprocess.run(orden, capture_output=True, encoding='utf-8', check=True).stdout)['data']['viewer']['repositories']
        yield from r['nodes']
        if not r['pageInfo']['hasNextPage']:
            return
        cursor = r['pageInfo']['endCursor']


def usadas(repo):
    total = repo['languages']['totalSize'] or 1
    lenguajes = {e['node']['name'] for e in repo['languages']['edges'] if e['size'] / total >= .05}
    try:
        p = json.loads((repo['p'] or {}).get('text') or '{}')
        paquetes = [*p.get('dependencies', {}), *p.get('devDependencies', {})]
    except (ValueError, AttributeError):
        paquetes = []
    textos = ' '.join((repo[k] or {}).get('text') or '' for k in 'hcr').lower()
    for nombre, (lenguaje, paquete, palabra) in LISTA.items():
        # una mención suelta no cuenta: el documento la tiene que nombrar al menos 3 veces
        if lenguaje in lenguajes or (paquete and any(re.match(paquete, x) for x in paquetes)) \
                or (palabra and len(re.findall(palabra, textos)) >= 3):
            yield nombre


if __name__ == '__main__':
    desde = (datetime.now(timezone.utc) - timedelta(days=30 * MESES)).isoformat()
    cuenta, n = Counter(), 0
    for repo in proyectos():
        if repo['name'] != 'soyjulianvalbuena' and (repo['pushedAt'] or '') >= desde:
            n += 1
            cuenta.update(set(usadas(repo)))
    mas_usadas = sorted((k for k in cuenta if cuenta[k] >= MINIMO), key=lambda k: -cuenta[k])[:MAXIMO]
    orden = [k for k in LISTA if k in mas_usadas]   # la cuenta decide qué entra; el orden es el de LISTA
    print(n, 'proyectos en el último año:', ', '.join(f'{k} {cuenta[k]}' for k in sorted(cuenta, key=lambda k: -cuenta[k])))
    if '--ver' not in sys.argv:
        t = README.read_text(encoding='utf-8')
        nuevo, veces = re.subn(r'(### Con qué trabajo\n\n)[^\n]+', lambda m: m[1] + ' '.join(f'`{k}`' for k in orden), t)
        if veces != 1 or not orden:
            sys.exit('No encontré la sección «Con qué trabajo» o no hubo datos: no cambié nada.')
        README.write_text(nuevo, encoding='utf-8', newline='\n')
        print('README', 'al día' if nuevo != t else 'sin cambios')
