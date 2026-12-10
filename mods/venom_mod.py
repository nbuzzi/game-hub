"""Mod "jugar como Venom" para Spider-Man (PS1).

Pone el cuerpo y las texturas de Venom sobre el esqueleto de Spidey (ver
venom_body.py) y cambia la miniatura del marcador (venom_hud.py). Escribe todo en
una COPIA del disco; el original no se toca.

Uso:
    python venom_mod.py disco_original.bin carpeta_destino
"""
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "texturas"))
import psxdisc  # noqa: E402
import spiderman_texturas  # noqa: E402
import venom_body  # noqa: E402
import venom_hud  # noqa: E402

PLAYER, DONOR = "spidey.psx", "venom.psx"


def read_index(hed):
    """nombre -> (posicion_del_tamano_en_el_indice, offset_en_wad, tamano)."""
    entries, pos = {}, 0
    while pos < len(hed) and hed[pos] not in (0, 255):
        end = hed.index(0, pos)
        name = hed[pos:end].decode("latin1").lower()
        pos = (end + 4) & ~3
        offset, size = struct.unpack_from("<II", hed, pos)
        entries[name] = (pos + 4, offset, size)
        pos += 8
    return entries


def relocate_textures(original, result, moved_from, delta):
    """La tabla de texturas usa posiciones absolutas: hay que correrlas tambien."""
    tables = list(spiderman_texturas.texture_tables(original))
    if not tables:
        raise SystemExit("No encontre la tabla de texturas del modelo")
    for table, pointers in tables:
        if table < moved_from:
            continue
        for i, pointer in enumerate(pointers):
            struct.pack_into("<I", result, table + delta + 4 + i * 4, pointer + delta)


def build_model(player, donor):
    model, dropped, delta = venom_body.build(player, donor)
    result = bytearray(model)
    relocate_textures(donor, result, venom_body.Model(donor).texture_start, delta)
    return bytes(result), dropped


def write_file_bytes(image, file_lba, offset, payload):
    """Escribe dentro de un archivo del disco (sectores de 2352 bytes)."""
    done = 0
    while done < len(payload):
        sector, inside = divmod(offset + done, psxdisc.DATA_SIZE)
        chunk = payload[done:done + psxdisc.DATA_SIZE - inside]
        image.seek((file_lba + sector) * psxdisc.SECTOR + psxdisc.DATA_OFFSET + inside)
        image.write(chunk)
        done += len(chunk)


def main():
    original, target = sys.argv[1], sys.argv[2]

    with open(original, "rb") as f:
        found = {path.upper(): (lba, size) for path, lba, size in psxdisc.files(f)}
        wad_lba, wad_size = found["CD.WAD"]
        hed_lba, hed_size = found["CD.HED"]
        hed = psxdisc.read_extent(f, hed_lba, hed_size)
        index = read_index(hed)

        def load(name):
            _, offset, size = index[name]
            return psxdisc.read_extent(f, wad_lba + offset // psxdisc.DATA_SIZE, size)

        player, donor = load(PLAYER), load(DONOR)
        hud = venom_hud.patch(load("bits.psx"), donor)

    model, dropped = build_model(player, donor)
    size_at, offset, room = index[PLAYER]
    if len(model) > room:
        raise SystemExit(f"El modelo nuevo ({len(model)}) no entra en el lugar del original ({room})")

    os.makedirs(target, exist_ok=True)
    image_path = os.path.join(target, "Spider-Man - Venom.bin")
    if not os.path.exists(image_path):
        shutil.copyfile(original, image_path)
    with open(image_path, "r+b") as image:
        write_file_bytes(image, wad_lba, offset, model + b"\x00" * (room - len(model)))
        write_file_bytes(image, hed_lba, size_at, struct.pack("<I", len(model)))
        write_file_bytes(image, wad_lba, index["bits.psx"][1], hud)

    source_cue = os.path.splitext(original)[0] + ".cue"
    with open(source_cue, encoding="utf-8", errors="replace") as f:
        cue = f.read().replace(os.path.basename(original), os.path.basename(image_path))
    with open(os.path.join(target, "Spider-Man - Venom.cue"), "w", encoding="utf-8") as f:
        f.write(cue)
    print(f"modelo de Venom: {len(model)} bytes (lugar {room}), animaciones reemplazadas {dropped} -> {image_path}")


if __name__ == "__main__":
    main()
