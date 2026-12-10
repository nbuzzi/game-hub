"""Pone en HD las capas de primer plano de TODOS los escenarios de Resident Evil 3.

En cada bloque de 64 KB de un archivo .BSS viene el fondo y, a continuacion, la
textura comprimida con los recortes que se dibujan por delante de Jill. Se
descomprime, se le pone el nombre que DuckStation le daria y se arma la version
HD copiando cada pedacito desde el fondo HD (ver re3_capas.py).

Antes hay que tener los fondos HD (re3_fondos.py + mejorar-texturas.ps1).

Uso:
    python re3_capas_disco.py carpeta_del_disco_extraido carpeta_replacements
"""
import os
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import xxhash
from PIL import Image

import re3_fondos
from re3_capas import BLOCK, MAX_ERROR, SCALE, blocks_of, search, windows

# Comienzo comprimido de una textura TIM de 8 bits: tramo literal "10 00 00 00 09".
TIM_START = re.compile(rb"[\x85-\xff]\x10\x00\x00\x00\x09", re.DOTALL)


def unpack(data, pos):
    """Descomprime una TIM. Cada byte indica un tramo literal o una copia."""
    out = bytearray()
    need = None
    while need is None or len(out) < need:
        token = data[pos]
        pos += 1
        if token & 0x80:
            count = token & 0x7F
            out += data[pos:pos + count]
            pos += count
        else:
            count = (token >> 3) + 2
            distance = ((token & 7) << 8 | data[pos]) + 4
            pos += 1
            if distance > len(out):
                raise ValueError("copia fuera de rango")
            for _ in range(count):
                out.append(out[-distance])
        if need is None and len(out) >= 12:
            clut = struct.unpack_from("<I", out, 8)[0]
            if clut > 4096:
                raise ValueError("paleta imposible")
            if len(out) >= 8 + clut + 12:
                _, _, _, width, height = struct.unpack_from("<I4H", out, 8 + clut)
                if not (0 < width <= 512 and 0 < height <= 512):
                    raise ValueError("tamano imposible")
                need = 8 + clut + 12 + width * height * 2
    return bytes(out[:need])


def parse(tim):
    """TIM de 8 bits -> (nombre de reemplazo sin extension, imagen RGBA)."""
    clut = struct.unpack_from("<I", tim, 8)[0]
    palette = np.frombuffer(tim[20:20 + 512], dtype="<u2")
    _, _, _, width, height = struct.unpack_from("<I4H", tim, 8 + clut)
    raw = tim[8 + clut + 12:]
    indices = np.frombuffer(raw, dtype=np.uint8).reshape(height, width * 2)
    low, high = int(indices.min()), int(indices.max())
    name = "texupload-P8-%016X-%016X-%dx%d-0-0-%dx%d-P%d-%d" % (
        xxhash.xxh3_64_intdigest(raw), xxhash.xxh3_64_intdigest(palette[low:high + 1].tobytes()),
        width, height, width * 2, height, low, high)
    colors = palette[indices]
    channels = [(((colors >> s) & 31).astype(np.uint16) * 527 + 23) >> 6 for s in (0, 5, 10)]
    alpha = np.where(colors == 0, 0, 255)
    return name, np.stack(channels + [alpha], axis=-1).astype(np.uint8)


def process(job):
    """Un bloque del disco -> (resultado, pedacitos encontrados, pedacitos)."""
    frame, target = job
    start = TIM_START.search(frame)
    if not start:
        return "sin capas", 0, 0
    try:
        name, atlas = parse(unpack(frame, start.start()))
        pixels = re3_fondos.decode(frame)
    except (ValueError, IndexError, struct.error):
        return "no se pudo leer", 0, 0
    out = os.path.join(target, name + ".webp")
    if os.path.exists(out) or os.path.exists(os.path.join(target, name + ".png")):
        return "ya estaba", 0, 0
    hd_path = os.path.join(target, re3_fondos.dump_name(pixels))
    if not os.path.exists(hd_path):
        return "falta el fondo HD", 0, 0
    background = np.array(re3_fondos.to_image(pixels), dtype=np.int16)
    hd = np.array(Image.open(hd_path).convert("RGB").resize((320 * SCALE, 240 * SCALE)))
    packed = windows(background)
    big = np.repeat(np.repeat(atlas, SCALE, axis=0), SCALE, axis=1).copy()
    blocks = blocks_of(atlas)
    found = 0
    size = BLOCK * SCALE
    for y, x, color, mask in blocks:
        by, bx, error = search(packed, color, mask)
        if error > MAX_ERROR:
            continue
        found += 1
        area = big[y * SCALE:y * SCALE + size, x * SCALE:x * SCALE + size]
        source = hd[by * SCALE:by * SCALE + size, bx * SCALE:bx * SCALE + size]
        visible = area[..., 3] > 0
        area[..., :3][visible] = source[visible]
    if not found:
        return "ningun pedacito coincide", 0, len(blocks)
    # Sin perdida: comprimida con perdida aparecian rayas rojas en los bordes.
    Image.fromarray(big).save(out, lossless=True, exact=True, method=4)
    return "hecha", found, len(blocks)


def main():
    disc, target = sys.argv[1:3]
    jobs = [(frame, target) for _, _, frame in re3_fondos.frames(disc)]
    print(f"{len(jobs)} escenarios", flush=True)
    totals, found, blocks = {}, 0, 0
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 2)) as pool:
        for i, (result, f, b) in enumerate(pool.map(process, jobs, chunksize=4), 1):
            totals[result] = totals.get(result, 0) + 1
            found += f
            blocks += b
            if i % 100 == 0:
                print(f"{i}/{len(jobs)}", flush=True)
    print(totals)
    if blocks:
        print(f"pedacitos tomados del fondo HD: {found} de {blocks} ({100 * found / blocks:.1f}%)")


if __name__ == "__main__":
    main()
