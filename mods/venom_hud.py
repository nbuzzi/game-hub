"""Miniatura y radar de Venom: cambia dos imagenes de bits.psx.

La miniatura usa la cara del propio modelo de Venom. El radar es una pieza gris
que el juego tine al dibujarla, asi que se le carga el azul para que se vea con
los colores de Venom.
"""
import struct

import numpy as np
from PIL import Image, ImageDraw

import spiderman_texturas as st

PORTRAIT, COMPASS = 18, 33
TRANSPARENT = 0x7C1F


def locate(data):
    """Para cada textura de un .psx: (ancho, alto, colores, pos_pixeles, pos_paleta)."""
    found = []
    for table, pointers in st.texture_tables(data):
        wanted = [(st.u32(data, p + 4), st.u32(data, p + 8)) for p in pointers]
        positions = None
        for n8 in range(0, 1025):
            start8 = table - 4 - n8 * 516
            if start8 < 4 or st.u32(data, start8) != n8:
                continue
            for n4 in range(0, 4097):
                start4 = start8 - 4 - n4 * 36
                if start4 < 0:
                    break
                if st.u32(data, start4) != n4 or n4 + n8 == 0:
                    continue
                where = {(16, st.u32(data, start4 + 4 + i * 36)): start4 + 8 + i * 36 for i in range(n4)}
                where.update({(256, st.u32(data, start8 + 4 + i * 516)): start8 + 8 + i * 516 for i in range(n8)})
                if all(w in where for w in wanted):
                    positions = where
                    break
            if positions:
                break
        if not positions:
            continue
        for p, key in zip(pointers, wanted):
            width, height = struct.unpack_from("<HH", data, p + 16)
            found.append((width, height, key[0], p + 20, positions[key]))
    return found


def read(data, entry):
    width, height, colors, pixels, palette = entry
    stride = ((width + 3) & ~3) // 2 if colors == 16 else (width + 1) & ~1
    raw = np.frombuffer(data, dtype=np.uint8, count=stride * height, offset=pixels).reshape(height, stride)
    if colors == 16:
        raw = np.stack([raw & 15, raw >> 4], axis=-1).reshape(height, stride * 2)
    values = np.frombuffer(data, dtype="<u2", count=colors, offset=palette)
    rgb = np.stack([((values >> s) & 31) * 255 // 31 for s in (0, 5, 10)], axis=-1).astype(np.uint8)
    alpha = np.where((values & 0x7FFF) == TRANSPARENT, 0, 255).astype(np.uint8)
    rgba = np.concatenate([rgb, alpha[:, None]], axis=-1)
    return Image.fromarray(rgba[raw[:, :width]])


def write(data, entry, image):
    """Guarda una imagen RGBA en el lugar de una textura, con paleta nueva."""
    width, height, colors, pixels, palette = entry
    rgba = np.array(image.convert("RGBA"))
    solid = rgba[..., 3] >= 128
    flat = Image.fromarray(rgba[..., :3]).quantize(colors - 1, method=Image.MEDIANCUT, dither=Image.NONE)
    table = np.array(flat.getpalette()[:(colors - 1) * 3], dtype=np.int32).reshape(-1, 3)
    indices = np.where(solid, np.array(flat, dtype=np.int32) + 1, 0)

    values = np.full(colors, TRANSPARENT, dtype=np.uint16)
    five = (table * 31 + 127) // 255
    packed = five[:, 0] | (five[:, 1] << 5) | (five[:, 2] << 10)
    packed[packed == TRANSPARENT] ^= 1
    values[1:1 + len(packed)] = packed.astype(np.uint16)
    data[palette:palette + colors * 2] = values.astype("<u2").tobytes()

    stride = ((width + 3) & ~3) // 2 if colors == 16 else (width + 1) & ~1
    per_row = stride * 2 if colors == 16 else stride
    full = np.zeros((height, per_row), dtype=np.uint8)
    full[:, :width] = indices
    if colors == 16:
        full = full[:, 0::2] | (full[:, 1::2] << 4)
    data[pixels:pixels + stride * height] = full.tobytes()


def venom_face(venom_model):
    entry = locate(venom_model)[0]
    return read(venom_model, entry).convert("RGB")


def patch(bits, venom_model):
    """Devuelve bits.psx con la miniatura y el radar de Venom."""
    data = bytearray(bits)
    entries = locate(bits)

    portrait = read(bits, entries[PORTRAIT])
    width, height = portrait.size
    face = venom_face(venom_model)
    side = min(face.size)
    left = (face.width - side) // 2
    face = face.crop((left, 0, left + side, side))
    # El hueco redondo del marco, donde estaba la cabeza de Spidey.
    box = (int(width * 0.14), int(height * 0.10), int(width * 0.76), int(height * 0.80))
    face = face.resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS)
    mask = Image.new("L", face.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, face.width - 1, face.height - 1), fill=255)
    new = portrait.copy()
    new.paste(face, box[:2], mask)
    alpha = np.maximum(np.array(portrait)[..., 3], np.array(new)[..., 3])
    new.putalpha(Image.fromarray(alpha))
    write(data, entries[PORTRAIT], new)

    compass = np.array(read(bits, entries[COMPASS])).astype(np.float32)
    light = compass[..., :3].mean(axis=-1)
    tinted = compass.copy()
    tinted[..., 0] = light * 0.20
    tinted[..., 1] = light * 0.55
    tinted[..., 2] = np.minimum(light * 1.9 + 30, 255)
    write(data, entries[COMPASS], Image.fromarray(tinted.astype(np.uint8)))
    return bytes(data)
