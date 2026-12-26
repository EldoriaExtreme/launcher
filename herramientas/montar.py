"""Une las partes de una publicación y comprueba que todo está firmado por Eldoria antes de publicarla.

Uso: python3 herramientas/montar.py PARTES SALIDA [--anterior canal.json]
"""
import argparse
import json
import re
from pathlib import Path

from canal import archivos, exigir, huella, leer, sustituye

RAIZ = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('partes', type=Path)
    ap.add_argument('salida', type=Path)
    ap.add_argument('--anterior', type=Path)
    a = ap.parse_args()
    lista = json.loads((a.partes / 'partes.json').read_text('utf-8'))
    ensayo = lista['borrador'] or lista.get('minutos', 0) > 0
    exigir(re.fullmatch(r'v[0-9.]+-[0-9.]+' + (r'|ensayo-[0-9.]+' if ensayo else ''), lista['etiqueta']), 'Etiqueta no válida.')
    exigir(0 <= lista.get('minutos', 0) <= 15, 'Un ensayo se ve 15 minutos como mucho.')
    a.salida.mkdir(parents=True)
    for f in lista['archivos']:
        exigir(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]*', f['nombre']), 'Nombre no válido.')
        destino = a.salida / f['nombre']
        with open(destino, 'xb') as salida:
            for parte in f['partes']:
                exigir(re.fullmatch(r'[0-9a-f]{16}-[0-9]{3}', parte), 'Parte no válida.')
                salida.write((a.partes / parte).read_bytes())
        exigir(destino.stat().st_size == f['size'] and huella(destino) == f['sha256'], 'No coincide ' + f['nombre'])
    clave = (RAIZ / 'clave-publica.xml').read_text('utf-8-sig')
    nuevo = leer(a.salida / 'canal.json', clave)
    archivos(a.salida, nuevo[0])
    if a.anterior and a.anterior.is_file():
        sustituye(nuevo, leer(a.anterior, clave))
    print(f"{lista['etiqueta']}: {len(lista['archivos'])} archivos unidos y firmados")


if __name__ == '__main__':
    main()
