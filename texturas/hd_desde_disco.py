"""Mejora con IA TODAS las texturas de Spider-Man o CTR sacadas del disco.

Las texturas son miles y muy chicas, asi que se acomodan en laminas grandes,
se pasan las laminas por Real-ESRGAN y despues se recortan.

Uso:
    python hd_desde_disco.py ctr|spiderman carpeta_disco carpeta_replacements carpeta_RealESRGAN
"""
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

SHEET = 1024
PAD = 8
SCALE = 4
# Recortes chicos (letras, iconos del marcador): la IA les inventa formas.
PIXEL_ART_SIZE = 32


def load(game, disc):
    """nombre -> imagen RGBA."""
    if game == "ctr":
        import ctr_texturas
        return ctr_texturas.extract(disc), "realesrgan-x4plus-anime"
    import spiderman_texturas
    found = spiderman_texturas.extract(disc)
    return {name: rgba for name, (_, rgba) in found.items()}, "realesrgan-x4plus"


def bleed(rgba, steps=4):
    """Rellena el color de lo transparente para que no aparezcan bordes negros."""
    rgb = rgba[..., :3].astype(np.float32)
    known = rgba[..., 3] > 0
    for _ in range(steps):
        if known.all() or not known.any():
            break
        total = np.zeros_like(rgb)
        count = np.zeros(known.shape, dtype=np.float32)
        padded_rgb = np.pad(rgb * known[..., None], ((1, 1), (1, 1), (0, 0)))
        padded_known = np.pad(known.astype(np.float32), 1)
        h, w = known.shape
        for dy, dx in ((0, 1), (2, 1), (1, 0), (1, 2)):
            total += padded_rgb[dy:dy + h, dx:dx + w]
            count += padded_known[dy:dy + h, dx:dx + w]
        fill = ~known & (count > 0)
        rgb[fill] = total[fill] / count[fill][..., None]
        known = known | fill
    return rgb.astype(np.uint8)


def scale2x(a):
    """Agranda al doble sin inventar colores ni formas (algoritmo Scale2x)."""
    h, w = a.shape[:2]
    v = a.copy().view(np.uint32).reshape(h, w)
    p = np.pad(v, 1, mode="edge")
    up, down, left, right = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    out = np.empty((h * 2, w * 2), dtype=np.uint32)
    out[0::2, 0::2] = np.where((left == up) & (left != down) & (up != right), up, v)
    out[0::2, 1::2] = np.where((up == right) & (up != left) & (right != down), right, v)
    out[1::2, 0::2] = np.where((down == left) & (down != right) & (left != up), left, v)
    out[1::2, 1::2] = np.where((right == down) & (right != up) & (down != left), down, v)
    return out.view(np.uint8).reshape(h * 2, w * 2, 4)


def is_pixel_art(a):
    return max(a.shape[:2]) <= PIXEL_ART_SIZE and bool((a[..., 3] == 0).any())


def save_group(target, group, rgba):
    first = os.path.join(target, group[0])
    Image.fromarray(rgba).save(first)
    for other in group[1:]:
        try:
            os.link(first, os.path.join(target, other))
        except OSError:
            shutil.copyfile(first, os.path.join(target, other))


def pack(images):
    """Acomoda por filas. Devuelve [(lamina, x, y)] en el orden de `images`."""
    order = sorted(range(len(images)), key=lambda i: -images[i].shape[0])
    places = [None] * len(images)
    sheet = x = y = row = 0
    for i in order:
        h, w = images[i].shape[0] + 2 * PAD, images[i].shape[1] + 2 * PAD
        if x + w > SHEET:
            x, y, row = 0, y + row, 0
        if y + h > SHEET:
            sheet, x, y, row = sheet + 1, 0, 0, 0
        places[i] = (sheet, x + PAD, y + PAD)
        x += w
        row = max(row, h)
    return places


def main():
    game, disc, target, esrgan = sys.argv[1:5]
    textures, model = load(game, disc)
    os.makedirs(target, exist_ok=True)
    pending = {n: a for n, a in textures.items()
               if not os.path.exists(os.path.join(target, n))
               and a.shape[0] + 2 * PAD <= SHEET and a.shape[1] + 2 * PAD <= SHEET}
    unique = {}
    for name, a in pending.items():
        unique.setdefault((a.shape, a.tobytes()), (a, []))[1].append(name)
    print(f"{len(textures)} texturas, faltan {len(pending)} ({len(unique)} imagenes distintas)", flush=True)
    images, names = [], []
    for a, group in unique.values():
        if is_pixel_art(a):
            save_group(target, group, scale2x(scale2x(np.ascontiguousarray(a))))
        else:
            images.append(a)
            names.append(group)
    if not images:
        return

    places = pack(images)
    total = max(p[0] for p in places) + 1
    work = tempfile.mkdtemp(prefix="hd-laminas-")
    try:
        inp, out = os.path.join(work, "in"), os.path.join(work, "out")
        os.makedirs(inp)
        os.makedirs(out)
        sheets = [np.zeros((SHEET, SHEET, 3), dtype=np.uint8) for _ in range(total)]
        for a, (s, x, y) in zip(images, places):
            tile = np.pad(bleed(a), ((PAD, PAD), (PAD, PAD), (0, 0)), mode="edge")
            sheets[s][y - PAD:y - PAD + tile.shape[0], x - PAD:x - PAD + tile.shape[1]] = tile
        for s, pixels in enumerate(sheets):
            Image.fromarray(pixels).save(os.path.join(inp, f"{s:04d}.png"))
        del sheets
        print(f"pasando {total} laminas por la placa de video...", flush=True)
        subprocess.run([os.path.join(esrgan, "realesrgan-ncnn-vulkan.exe"), "-i", inp, "-o", out,
                        "-n", model, "-s", str(SCALE), "-f", "png",
                        "-m", os.path.join(esrgan, "models")],
                       check=True, stderr=subprocess.DEVNULL)
        written = 0
        for s in range(total):
            big = np.array(Image.open(os.path.join(out, f"{s:04d}.png")).convert("RGB"))
            for a, group, (sheet, x, y) in zip(images, names, places):
                if sheet != s:
                    continue
                h, w = a.shape[:2]
                color = big[y * SCALE:(y + h) * SCALE, x * SCALE:(x + w) * SCALE]
                # PS1 tiene tres estados: invisible (0), semitransparente (128) y
                # solido (255). Se agranda cada mascara y se vuelve a recortar.
                big_size = (w * SCALE, h * SCALE)
                solid = Image.fromarray(np.where(a[..., 3] > 0, 255, 0).astype(np.uint8))
                solid = np.array(solid.resize(big_size, Image.BILINEAR)) >= 128
                semi = Image.fromarray(np.where(a[..., 3] == 128, 255, 0).astype(np.uint8))
                semi = np.array(semi.resize(big_size, Image.BILINEAR)) >= 128
                alpha = np.where(solid, np.where(semi, 128, 255), 0).astype(np.uint8)
                rgba = np.dstack([color, alpha])
                rgba[alpha == 0] = 0
                save_group(target, group, rgba)
                written += len(group)
            print(f"lamina {s + 1}/{total}", flush=True)
        print(f"listo: {written} texturas en HD")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
