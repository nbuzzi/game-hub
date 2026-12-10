"""Pone en HD las capas de primer plano de Resident Evil 3.

Esas capas (barandillas, lonas, columnas que tapan a Jill) son pedacitos del
mismo fondo, acomodados en un mosaico. En vez de agrandarlos con IA, que deja
una cuadricula, se busca cada pedacito en el fondo original y se copia ese
mismo lugar del fondo HD. Lo que no se encuentra queda igual que antes.

Uso:
    python re3_capas.py carpeta_dumps carpeta_replacements
"""
import glob
import os
import sys

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image

BLOCK = 8
SCALE = 4
# Diferencia media por canal (0-255) para aceptar que es el mismo lugar.
MAX_ERROR = 10.0
# Una imagen es un mosaico de capas si se encuentra al menos esta parte.
MIN_FOUND = 0.6


def load_backgrounds(dumps, target):
    """[(nombre, fondo original 320x240)] de los que tienen version HD."""
    found = []
    for path in glob.glob(os.path.join(dumps, "vram-write-*.png")):
        name = os.path.basename(path)
        if not os.path.exists(os.path.join(target, name)):
            continue
        im = Image.open(path)
        if im.size == (320, 240):
            found.append((name, np.array(im.convert("RGB"), dtype=np.int16)))
    return found


def blocks_of(atlas):
    """Pedacitos totalmente opacos o parciales: [(y, x, color, mascara)]."""
    h, w = atlas.shape[:2]
    out = []
    for y in range(0, h - BLOCK + 1, BLOCK):
        for x in range(0, w - BLOCK + 1, BLOCK):
            tile = atlas[y:y + BLOCK, x:x + BLOCK]
            mask = tile[..., 3] > 0
            if mask.sum() >= BLOCK * BLOCK // 4:
                out.append((y, x, tile[..., :3].astype(np.int16), mask))
    return out


def textured(block):
    _, _, color, mask = block
    return float(color[mask].std(axis=0).sum())


def search(background_windows, color, mask):
    """Mejor posicion (y, x) y su error medio.

    Primero descarta los lugares donde dos pixeles de muestra no coinciden, y
    solo en los que quedan compara el pedacito completo.
    """
    points = np.argwhere(mask)
    candidates = None
    for p, q in (points[len(points) // 3], points[2 * len(points) // 3]):
        close = np.abs(background_windows[:, :, :, p, q] - color[p, q]).sum(axis=2) <= 3 * MAX_ERROR
        candidates = close if candidates is None else candidates & close
    ys, xs = np.nonzero(candidates)
    if len(ys) == 0:
        return 0, 0, 255.0
    diff = np.abs(background_windows[ys, xs] - color.transpose(2, 0, 1)[None])
    error = (diff.sum(axis=1) * mask[None]).sum(axis=(1, 2)) / (mask.sum() * 3)
    i = int(np.argmin(error))
    return int(ys[i]), int(xs[i]), float(error[i])


def windows(background):
    # forma: (alto-7, ancho-7, 3, 8, 8)
    return sliding_window_view(background, (BLOCK, BLOCK), axis=(0, 1))


def find_background(blocks, backgrounds):
    """El fondo donde mejor aparecen los pedacitos con mas detalle."""
    samples = sorted(blocks, key=textured, reverse=True)
    samples = samples[::max(1, len(samples) // 12)][:6]
    # Primer descarte barato: el color central de la muestra tiene que existir.
    scores = []
    for name, background in backgrounds:
        packed = windows(background)
        total = 0.0
        for _, _, color, mask in samples:
            total += min(search(packed, color, mask)[2], 3 * MAX_ERROR)
        scores.append((total, name, background))
    scores.sort(key=lambda s: s[0])
    best = None
    for _, name, background in scores[:8]:
        packed = windows(background)
        errors = [search(packed, c, m)[2] for _, _, c, m in samples]
        hits = sum(e <= MAX_ERROR for e in errors)
        key = (-hits, float(np.median(errors)))
        if best is None or key < best[0]:
            best = (key, name, background, hits / len(samples))
    return best[1], best[2], best[3]


def rebuild(atlas, backgrounds, target):
    blocks = blocks_of(atlas)
    if len(blocks) < 8:
        return None
    name, background, ratio = find_background(blocks, backgrounds)
    if ratio < 0.5:
        return None
    hd = Image.open(os.path.join(target, name)).convert("RGB").resize((320 * SCALE, 240 * SCALE))
    hd = np.array(hd)
    packed = windows(background)
    big = np.repeat(np.repeat(atlas, SCALE, axis=0), SCALE, axis=1).copy()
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
    if found / len(blocks) < MIN_FOUND:
        return None
    return big, name, found, len(blocks)


def main():
    dumps, target = sys.argv[1:3]
    backgrounds = load_backgrounds(dumps, target)
    print(f"{len(backgrounds)} fondos disponibles", flush=True)
    done = 0
    for path in sorted(glob.glob(os.path.join(dumps, "texupload-P8-*.png"))):
        out = os.path.join(target, os.path.basename(path))
        if os.path.exists(out):
            continue
        atlas = np.array(Image.open(path).convert("RGBA"))
        result = rebuild(atlas, backgrounds, target)
        if result is None:
            continue
        big, name, found, total = result
        Image.fromarray(big).save(out)
        done += 1
        print(f"{os.path.basename(path)[10:36]}: {found}/{total} pedacitos del fondo {name[11:27]}", flush=True)
    print(f"listo: {done} capas en HD")


if __name__ == "__main__":
    main()
