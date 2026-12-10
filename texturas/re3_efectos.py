"""Mejora con IA el fuego, las explosiones y los modelos de Resident Evil 3.

Trabaja sobre lo que DuckStation exporta con DumpTextures activado. Respeta la
transparencia de PS1, que es lo que necesitan los efectos.

Las capas de primer plano (mosaicos de recortes) y las letras se dejan como
estan: agrandarlas deja una cuadricula o deforma el texto.

Uso:
    python re3_efectos.py carpeta_dumps carpeta_replacements carpeta_RealESRGAN
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageFilter

from hd_desde_disco import PAD, SCALE, bleed

# Comienzo del nombre (formato y hash de la textura en memoria de video).
WANTED = [
    "texupload-STP4-B202877E1BC184C3",  # llamas
    "texupload-STP4-564BA4ED51F23272",  # explosiones, humo, chispas y sangre
    "texupload-P8-9A7F1BD18C679A77",    # zombis
    "texupload-P8-9354AD66DA50B783",    # puerta
]


def smooth_mask(mask, size):
    """Agranda una mascara redondeando los escalones del borde."""
    big = Image.fromarray(np.where(mask, 255, 0).astype(np.uint8)).resize(size, Image.BILINEAR)
    return np.array(big.filter(ImageFilter.GaussianBlur(SCALE * 0.6))) >= 128


def main():
    dumps, target, esrgan = sys.argv[1:4]
    os.makedirs(target, exist_ok=True)
    names = sorted(os.path.basename(f) for w in WANTED
                   for f in glob.glob(os.path.join(dumps, w + "-*.png")))
    names = [n for n in names if not os.path.exists(os.path.join(target, n))]
    if not names:
        print("nada nuevo")
        return
    work = tempfile.mkdtemp(prefix="hd-re3-")
    try:
        inp, out = os.path.join(work, "in"), os.path.join(work, "out")
        os.makedirs(inp)
        os.makedirs(out)
        originals = {}
        for name in names:
            a = np.array(Image.open(os.path.join(dumps, name)).convert("RGBA"))
            originals[name] = a
            padded = np.pad(bleed(a), ((PAD, PAD), (PAD, PAD), (0, 0)), mode="edge")
            Image.fromarray(padded).save(os.path.join(inp, name))
        subprocess.run([os.path.join(esrgan, "realesrgan-ncnn-vulkan.exe"), "-i", inp, "-o", out,
                        "-n", "realesrgan-x4plus", "-s", str(SCALE), "-f", "png",
                        "-m", os.path.join(esrgan, "models")],
                       check=True, stderr=subprocess.DEVNULL)
        for name, a in originals.items():
            h, w = a.shape[:2]
            big = np.array(Image.open(os.path.join(out, name)).convert("RGB"))
            color = big[PAD * SCALE:(PAD + h) * SCALE, PAD * SCALE:(PAD + w) * SCALE]
            size = (w * SCALE, h * SCALE)
            # Invisible (0), semitransparente (un valor intermedio, DuckStation
            # exporta 143) o solido (255). Se conserva el valor exportado.
            partial = (a[..., 3] > 0) & (a[..., 3] < 255)
            semi_value = int(np.median(a[..., 3][partial])) if partial.any() else 255
            solid = smooth_mask(a[..., 3] > 0, size)
            semi = smooth_mask(partial, size)
            alpha = np.where(solid, np.where(semi, semi_value, 255), 0).astype(np.uint8)
            rgba = np.dstack([color, alpha])
            rgba[alpha == 0] = 0
            Image.fromarray(rgba).save(os.path.join(target, name))
        print(f"listo: {len(originals)} texturas en HD")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
