"""Saca del disco las texturas de Spider-Man (archivos .psx dentro de CD.WAD).

Las guarda con el nombre que DuckStation usa para reemplazarlas, asi se pueden
mejorar todas sin tener que recorrer el juego.

Uso:
    python spiderman_texturas.py carpeta_del_disco_extraido carpeta_de_salida
"""
import os
import struct
import sys

import numpy as np
import xxhash
from PIL import Image


def archive(disc):
    """Recorre el indice CD.HED y entrega (nombre, contenido) de cada archivo."""
    with open(os.path.join(disc, "CD.WAD"), "rb") as f:
        wad = f.read()
    with open(os.path.join(disc, "CD.HED"), "rb") as f:
        index = f.read()
    pos = 0
    while pos < len(index) and index[pos] not in (0, 255):
        end = index.index(0, pos)
        name = index[pos:end].decode("latin1")
        pos = (end + 4) & ~3
        offset, size = struct.unpack_from("<II", index, pos)
        pos += 8
        yield name, wad[offset:offset + size]


def u32(data, pos):
    return struct.unpack_from("<I", data, pos)[0]


def texture_tables(data):
    """Busca las tablas [cantidad][punteros...] que apuntan a cabeceras de textura."""
    size = len(data)
    for pos in range(0, size - 28, 4):
        count = u32(data, pos)
        if not 0 < count <= 4096 or pos + 4 + 4 * count > size:
            continue
        if u32(data, pos + 4) != pos + 4 + 4 * count:
            continue
        pointers = struct.unpack_from("<%dI" % count, data, pos + 4)
        if all(p + 20 <= size and u32(data, p + 4) in (16, 256) for p in pointers):
            yield pos, pointers


def palettes_before(data, table):
    """Las paletas estan justo antes: [n4][n4 x (nombre, 16)] [n8][n8 x (nombre, 256)]."""
    for n8 in range(0, 1025):
        start8 = table - 4 - n8 * 516
        if start8 < 4 or u32(data, start8) != n8:
            continue
        for n4 in range(0, 4097):
            start4 = start8 - 4 - n4 * 36
            if start4 < 0:
                break
            if u32(data, start4) != n4 or n4 + n8 == 0:
                continue
            found = {}
            for i in range(n4):
                p = start4 + 4 + i * 36
                found[(16, u32(data, p))] = data[p + 4:p + 36]
            for i in range(n8):
                p = start8 + 4 + i * 516
                found[(256, u32(data, p))] = data[p + 4:p + 516]
            yield found


def as_loaded(palette):
    """Al cargar, el juego enciende el bit alto y vuelve transparente el magenta."""
    disc = np.frombuffer(palette, dtype="<u2")
    colors = disc | 0x8000
    colors[(disc & 0x7FFF) == 0x7C1F] = 0
    return colors.tobytes()


def textures(data):
    """Entrega (colores, pixeles_indexados, ancho_subida_en_halfwords, datos, paleta)."""
    for table, pointers in texture_tables(data):
        wanted = []
        for p in pointers:
            colors, palette_name = u32(data, p + 4), u32(data, p + 8)
            wanted.append((colors, palette_name))
        palettes = next((c for c in palettes_before(data, table)
                         if all(w in c for w in wanted)), None)
        if palettes is None:
            continue
        for p, key in zip(pointers, wanted):
            colors = key[0]
            width, height = struct.unpack_from("<HH", data, p + 16)
            if not (0 < width <= 256 and 0 < height <= 256):
                continue
            if colors == 16:
                stride = ((width + 3) & ~3) // 2
            else:
                stride = (width + 1) & ~1
            raw = data[p + 20:p + 20 + stride * height]
            if len(raw) != stride * height:
                continue
            rows = np.frombuffer(raw, dtype=np.uint8).reshape(height, stride)
            if colors == 16:
                indices = np.stack([rows & 15, rows >> 4], axis=-1).reshape(height, stride * 2)
            else:
                indices = rows
            yield colors, indices, width, stride // 2, raw, as_loaded(palettes[key])


def render(indices, palette):
    """Pasa los indices a RGBA igual que las exporta DuckStation."""
    colors = np.frombuffer(palette, dtype="<u2")[indices]
    channels = [((colors >> s) & 31).astype(np.uint8) for s in (0, 5, 10)]
    rgb = [((c.astype(np.uint16) * 527 + 23) >> 6).astype(np.uint8) for c in channels]
    # Igual que DuckStation: 0 = invisible, 128 = semitransparente, 255 = solido.
    alpha = np.where(colors == 0, 0, np.where(colors & 0x8000, 128, 255)).astype(np.uint8)
    return np.stack(rgb + [alpha], axis=-1)


def replacement_name(colors, source_hash, palette, indices, upload_width, height):
    low, high = int(indices.min()), int(indices.max())
    entries = np.frombuffer(palette, dtype="<u2")[low:high + 1]
    palette_hash = xxhash.xxh3_64_intdigest(entries.tobytes())
    pixel_width = upload_width * (4 if colors == 16 else 2)
    return "texupload-STP%d-%016X-%016X-%dx%d-0-0-%dx%d-P%d-%d.png" % (
        4 if colors == 16 else 8, source_hash, palette_hash,
        upload_width, height, pixel_width, height, low, high)


def extract(disc):
    """Todas las texturas unicas: nombre -> imagen RGBA (con el ancho de subida)."""
    result = {}
    for filename, data in archive(disc):
        if not filename.lower().endswith(".psx"):
            continue
        for colors, indices, _width, upload_width, raw, palette in textures(data):
            height = indices.shape[0]
            name = replacement_name(colors, xxhash.xxh3_64_intdigest(raw), palette,
                                    indices, upload_width, height)
            if name not in result:
                result[name] = (filename, render(indices, palette))
    return result


def main():
    disc, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    found = extract(disc)
    for name, (_, rgba) in found.items():
        Image.fromarray(rgba).save(os.path.join(out, name))
    print(f"{len(found)} texturas unicas extraidas")


if __name__ == "__main__":
    main()
