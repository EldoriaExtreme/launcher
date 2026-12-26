"""Comprobaciones de una publicación del canal. Las usan qa/publicacion.py y el robot del repositorio público."""
import base64
import hashlib
import json
import re
import sys


def exigir(ok, texto):
    if not ok:
        sys.exit(texto)


def huella(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def leer(canal, clave):
    """Comprueba la firma RSA con SHA-256 igual que el launcher. Devuelve el boletín, su catálogo y la huella del catálogo."""
    sobre = json.loads(canal.read_text('utf-8'))
    cuerpo, firma = base64.b64decode(sobre['content']), base64.b64decode(sobre['signature'])
    n, e = (int.from_bytes(base64.b64decode(re.search(f'<{k}>(.+?)</{k}>', clave)[1]), 'big') for k in ('Modulus', 'Exponent'))
    k = (n.bit_length() + 7) // 8
    resumen = bytes.fromhex('3031300d060960864801650304020105000420') + hashlib.sha256(cuerpo).digest()
    esperado = b'\x00\x01' + b'\xff' * (k - len(resumen) - 3) + b'\x00' + resumen
    exigir(k >= 384 and len(firma) == k and pow(int.from_bytes(firma, 'big'), e, n).to_bytes(k, 'big') == esperado, f'{canal.name}: la firma no es de esta clave.')
    boletin = json.loads(cuerpo)
    datos = base64.b64decode(boletin['edition'])
    return boletin, json.loads(datos.decode('utf-8-sig')), hashlib.sha256(datos).hexdigest()


def archivos(carpeta, boletin):
    """Archivos que el launcher pedirá junto a canal.json, ya comprobados."""
    exigir(boletin.get('launcher'), 'El canal no lleva el launcher.')
    r = {}
    for x in (boletin['launcher']['file'], boletin.get('bundle')):
        if x:
            p = carpeta / x['path']
            exigir(p.is_file() and p.stat().st_size == x['size'] and huella(p) == x['sha256'], 'Falta o no coincide ' + x['path'])
            r[x['path']] = p
    return r


def version(texto):
    return tuple(int(x) for x in texto.split('.'))


def sustituye(nuevo, anterior):
    """El launcher rechaza un canal que retrocede. Aquí se detecta antes de publicarlo. Recibe dos resultados de leer()."""
    (b, cat, ident), (pb, pcat, pident) = nuevo, anterior
    exigir(cat['release'] > pcat['release'] or ident == pident, 'La edición publicada es más nueva o tiene la misma revisión con otro contenido.')
    if pb.get('launcher'):
        v, w = version(b['launcher']['version']), version(pb['launcher']['version'])
        exigir(v > w or v == w and b['launcher']['file']['sha256'] == pb['launcher']['file']['sha256'], 'El launcher publicado es más nuevo o es otra compilación de la misma versión.')
    exigir(ident != pident or not pb.get('bundle') or pb['bundle'] == b.get('bundle'), 'Los recursos de esta edición ya se publicaron con otro contenido.')
    exigir(b['news']['revision'] >= pb['news']['revision'], 'La crónica publicada es más nueva.')
