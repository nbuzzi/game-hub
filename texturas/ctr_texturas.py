"""Saca del disco las texturas de Crash Team Racing (BIGFILE.BIG).

Cada nivel tiene bloques de imagen que se copian enteros a la memoria de video,
y datos que dicen que recorte y que paleta usa cada textura. Con eso se arma el
nombre que DuckStation usa para reemplazarla.

Uso:
    python ctr_texturas.py carpeta_del_disco_extraido carpeta_de_salida
"""
import os
import struct
import sys

import numpy as np
import xxhash
from PIL import Image

TIM_MAGIC = b"\x10\x00\x00\x00\x02\x00\x00\x00"


def archive(disc):
    with open(os.path.join(disc, "BIGFILE.BIG"), "rb") as f:
        big = f.read()
    count = struct.unpack_from("<I", big, 4)[0]
    for i in range(count):
        sector, size = struct.unpack_from("<II", big, 8 + i * 8)
        yield big[sector * 2048:sector * 2048 + size]


def image_blocks(data):
    """Bloques (x, y, ancho, alto, pixeles) en formato TIM de 16 bits."""
    blocks = []
    pos = data.find(TIM_MAGIC)
    while pos >= 0:
        length, x, y, w, h = struct.unpack_from("<IHHHH", data, pos + 8)
        if (length == 12 + w * h * 2 and 0 < w <= 1024 - x and 0 < h <= 512 - y
                and pos + 8 + length <= len(data)):
            blocks.append((x, y, w, h, data[pos + 20:pos + 20 + w * h * 2]))
        pos = data.find(TIM_MAGIC, pos + 4)
    return blocks


class Vram:
    def __init__(self):
        self.pixels = np.zeros((512, 1024), dtype=np.uint16)
        self.loaded = np.zeros((512, 1024), dtype=bool)
        self.uploads = []

    def load(self, blocks):
        for x, y, w, h, raw in blocks:
            self.pixels[y:y + h, x:x + w] = np.frombuffer(raw, dtype="<u2").reshape(h, w)
            self.loaded[y:y + h, x:x + w] = True
            self.uploads = [u for u in self.uploads if not _overlaps(u, (x, y, w, h))]
            self.uploads.append((x, y, w, h, xxhash.xxh3_64_intdigest(raw)))

    def copy(self):
        other = Vram()
        other.pixels, other.loaded = self.pixels.copy(), self.loaded.copy()
        other.uploads = list(self.uploads)
        return other


def _overlaps(upload, rect):
    ux, uy, uw, uh = upload[:4]
    x, y, w, h = rect
    return x < ux + uw and ux < x + w and y < uy + uh and uy < y + h


def layouts(data):
    """Busca registros de textura: u0 v0 clut u1 v1 tpage u2 v2 u3 v3."""
    usable = len(data) & ~3
    if usable < 12:
        return []
    b = np.frombuffer(data[:usable], dtype=np.uint8)
    starts = np.arange(0, usable - 11, 4)
    rec = b[starts[:, None] + np.arange(12)].astype(np.int32)
    u = rec[:, [0, 4, 8, 10]]
    v = rec[:, [1, 5, 9, 11]]
    clut = rec[:, 2] | (rec[:, 3] << 8)
    tpage = rec[:, 6] | (rec[:, 7] << 8)
    umin, umax = u.min(1), u.max(1)
    vmin, vmax = v.min(1), v.max(1)
    mode = (tpage >> 7) & 3
    ok = (clut < 0x8000) & (tpage < 0x200) & (mode < 2) & (umax - umin >= 3) & (vmax - vmin >= 3)
    # Los vertices tienen que caer cerca de las esquinas de un rectangulo.
    ok &= (np.minimum(u - umin[:, None], umax[:, None] - u) <= 1).all(1)
    ok &= (np.minimum(v - vmin[:, None], vmax[:, None] - v) <= 1).all(1)
    table = np.stack([umin, vmin, umax, vmax, clut, tpage], axis=1)[ok]
    return np.unique(table, axis=0).tolist()


def textures(vram, records):
    """Entrega (modo, subida, recorte_en_pixeles, indices, paleta)."""
    for umin, vmin, umax, vmax, clut, tpage in records:
        mode = (tpage >> 7) & 3
        per_word = 4 if mode == 0 else 2
        colors = 16 if mode == 0 else 256
        page_x, page_y = (tpage & 15) * 64, ((tpage >> 4) & 1) * 256
        clut_x, clut_y = (clut & 63) * 16, clut >> 6
        if clut_y >= 512 or clut_x + colors > 1024 or not vram.loaded[clut_y, clut_x:clut_x + colors].all():
            continue
        left, top = page_x + umin // per_word, page_y + vmin
        right, bottom = page_x + umax // per_word, page_y + vmax
        for upload in vram.uploads:
            ux, uy, uw, uh = upload[:4]
            if ux <= left and right < ux + uw and uy <= top and bottom < uy + uh:
                break
        else:
            continue
        words = vram.pixels[top:bottom + 1, left:right + 1]
        if mode == 0:
            split = np.stack([(words >> s) & 15 for s in (0, 4, 8, 12)], axis=-1)
        else:
            split = np.stack([words & 255, words >> 8], axis=-1)
        row = split.reshape(words.shape[0], -1)
        skip = umin % per_word
        indices = row[:, skip:skip + umax - umin + 1]
        offset = ((page_x - ux) * per_word + umin, page_y - uy + vmin)
        yield mode, upload, offset, indices, vram.pixels[clut_y, clut_x:clut_x + colors]


def render(indices, palette):
    colors = palette[indices]
    channels = [((colors >> s) & 31).astype(np.uint16) for s in (0, 5, 10)]
    rgb = [((c * 527 + 23) >> 6).astype(np.uint8) for c in channels]
    # Igual que DuckStation: 0 = invisible, 128 = semitransparente, 255 = solido.
    alpha = np.where(colors == 0, 0, np.where(colors & 0x8000, 128, 255)).astype(np.uint8)
    return np.stack(rgb + [alpha], axis=-1)


def replacement_name(mode, upload, offset, indices, palette):
    low, high = int(indices.min()), int(indices.max())
    palette_hash = xxhash.xxh3_64_intdigest(palette[low:high + 1].astype("<u2").tobytes())
    height, width = indices.shape
    return "texupload-STP%d-%016X-%016X-%dx%d-%d-%d-%dx%d-P%d-%d.png" % (
        4 if mode == 0 else 8, upload[4], palette_hash, upload[2], upload[3],
        offset[0], offset[1], width, height, low, high)


def extract(disc):
    entries = list(archive(disc))
    blocks = [image_blocks(e) for e in entries]
    # Lo que queda siempre en memoria de video: paletas y graficos compartidos.
    common = Vram()
    for found in blocks:
        if found and all(w * h <= 512 * 64 for _, _, w, h, _ in found):
            common.load(found)
    result = {}
    current = common
    for data, found in zip(entries, blocks):
        if found:
            current = common.copy()
            current.load(found)
            continue
        for mode, upload, offset, indices, palette in textures(current, layouts(data)):
            name = replacement_name(mode, upload, offset, indices, palette)
            if name not in result:
                result[name] = render(indices, palette)
    return result


def main():
    disc, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    found = extract(disc)
    for name, rgba in found.items():
        Image.fromarray(rgba).save(os.path.join(out, name))
    print(f"{len(found)} texturas unicas extraidas")


if __name__ == "__main__":
    main()
