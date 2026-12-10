"""Lee imagenes de disco de PS1 (.bin MODE2/2352) y extrae sus archivos.

Uso:
    python psxdisc.py listar  juego.bin
    python psxdisc.py extraer juego.bin carpeta_destino
"""
import os
import struct
import sys

SECTOR = 2352
DATA_OFFSET = 24
DATA_SIZE = 2048


def read_sector(f, lba):
    f.seek(lba * SECTOR + DATA_OFFSET)
    return f.read(DATA_SIZE)


def read_extent(f, lba, size):
    chunks = []
    for i in range((size + DATA_SIZE - 1) // DATA_SIZE):
        chunks.append(read_sector(f, lba + i))
    return b"".join(chunks)[:size]


def walk(f, lba, size, prefix=""):
    data = read_extent(f, lba, size)
    pos = 0
    while pos < len(data):
        length = data[pos]
        if length == 0:  # los registros no cruzan sectores
            pos = (pos // DATA_SIZE + 1) * DATA_SIZE
            continue
        rec = data[pos:pos + length]
        pos += length
        child_lba, = struct.unpack_from("<I", rec, 2)
        child_size, = struct.unpack_from("<I", rec, 10)
        flags = rec[25]
        name = rec[33:33 + rec[32]]
        if name in (b"\x00", b"\x01"):
            continue
        name = name.decode("ascii", "replace").split(";")[0]
        path = prefix + name
        if flags & 2:
            yield from walk(f, child_lba, child_size, path + "/")
        else:
            yield path, child_lba, child_size


def files(f):
    pvd = read_sector(f, 16)
    if pvd[1:6] != b"CD001":
        raise SystemExit("No parece una imagen de disco de PS1")
    root_lba, = struct.unpack_from("<I", pvd, 158)
    root_size, = struct.unpack_from("<I", pvd, 166)
    yield from walk(f, root_lba, root_size)


def main():
    command, image = sys.argv[1], sys.argv[2]
    with open(image, "rb") as f:
        entries = list(files(f))
        if command == "listar":
            for path, _, size in entries:
                print(f"{size:>10}  {path}")
            return
        out = os.path.abspath(sys.argv[3])
        for path, lba, size in entries:
            target = os.path.abspath(os.path.join(out, path))
            if not target.startswith(out + os.sep):
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as g:
                g.write(read_extent(f, lba, size))
        print(f"{len(entries)} archivos extraidos en {out}")


if __name__ == "__main__":
    main()
