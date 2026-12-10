"""Copia los fondos HD de RE3 como JPG, para que el paquete portable pese menos.

DuckStation acepta reemplazos en png, jpg y webp con el mismo nombre.

Uso: python comprimir_fondos.py carpeta_png carpeta_destino
"""
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image


def main():
    source, target = sys.argv[1], sys.argv[2]
    os.makedirs(target, exist_ok=True)
    # Solo los fondos (vram-write) son opacos. El resto, como la letra, tiene
    # transparencia que el JPG perderia: se copia tal cual.
    wanted = {}
    for n in os.listdir(source):
        if not n.lower().endswith((".png", ".webp")):
            continue
        background = n.startswith("vram-write-") and n.lower().endswith(".png")
        out = os.path.splitext(n)[0] + ".jpg" if background else n
        wanted[out] = n
    for old in os.listdir(target):
        if old not in wanted:
            os.remove(os.path.join(target, old))

    def convert(item):
        out, name = item
        path = os.path.join(target, out)
        if os.path.exists(path):
            return
        if out == name:
            shutil.copyfile(os.path.join(source, name), path)
        else:
            Image.open(os.path.join(source, name)).convert("RGB").save(path, quality=93, subsampling=0)

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(convert, wanted.items()))
    size = sum(os.path.getsize(os.path.join(target, n)) for n in wanted)
    print(f"{len(wanted)} fondos, {size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
