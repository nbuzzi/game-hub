"""Saca del disco TODOS los fondos de Resident Evil 3 (archivos .BSS).

Decodifica cada fondo igual que el chip de video de la PS1 (MDEC), tal como lo
emula DuckStation, y lo guarda con el nombre que DuckStation le daria al
exportarlo. Asi se pueden mejorar sin tener que recorrer el juego.

Uso:
    python re3_fondos.py carpeta_del_disco_extraido carpeta_de_salida
"""
import glob
import os
import sys

import numpy as np
import xxhash
from PIL import Image

WIDTH, HEIGHT = 320, 240
CHUNK = 65536

# Tabla de cuantizacion estandar de PS1, en orden zigzag.
QUANT = np.array([
    2, 16, 16, 19, 16, 19, 22, 22, 22, 22, 22, 22, 26, 24, 26, 27,
    27, 27, 26, 26, 26, 26, 27, 27, 27, 29, 29, 29, 34, 34, 34, 29,
    29, 29, 27, 27, 29, 29, 32, 32, 34, 34, 37, 38, 37, 35, 35, 34,
    35, 38, 38, 40, 40, 40, 48, 48, 46, 46, 56, 56, 58, 69, 69, 83], dtype=np.int64)

_SCALE_WORDS = """
5A82 5A82 5A82 5A82 5A82 5A82 5A82 5A82
7D8A 6A6D 471C 18F8 E707 B8E3 9592 8275
7641 30FB CF04 89BE 89BE CF04 30FB 7641
6A6D E707 8275 B8E3 471C 7D8A 18F8 9592
5A82 A57D A57D 5A82 5A82 A57D A57D 5A82
471C 8275 18F8 6A6D 9592 E707 7D8A B8E3
30FB 89BE 7641 CF04 CF04 7641 89BE 30FB
18F8 B8E3 6A6D 8275 7D8A 9592 471C E707
"""
_words = np.array([int(w, 16) for w in _SCALE_WORDS.split()], dtype=np.uint16)
SCALE = _words.astype(np.int16).astype(np.int64).reshape(8, 8).T

ZIGZAG = [0, 8, 1, 2, 9, 16, 24, 17, 10, 3, 4, 11, 18, 25, 32, 40,
          33, 26, 19, 12, 5, 6, 13, 20, 27, 34, 41, 48, 56, 49, 42, 35,
          28, 21, 14, 7, 15, 22, 29, 36, 43, 50, 57, 58, 51, 44, 37, 30,
          23, 31, 38, 45, 52, 59, 60, 53, 46, 39, 47, 54, 61, 62, 55, 63]

# Codigos Huffman de MPEG-1 para los coeficientes AC: "bits corrida nivel".
_AC = """
11 0 1,011 1 1,0100 0 2,0101 2 1,00101 0 3,00111 3 1,00110 4 1,
000110 1 2,000111 5 1,000101 6 1,000100 7 1,
0000110 0 4,0000100 2 2,0000111 8 1,0000101 9 1,
00100110 0 5,00100001 0 6,00100101 1 3,00100100 3 2,00100111 10 1,
00100011 11 1,00100010 12 1,00100000 13 1,
0000001010 0 7,0000001100 1 4,0000001011 2 3,0000001111 4 2,0000001001 5 2,
0000001110 14 1,0000001101 15 1,0000001000 16 1,
000000011101 0 8,000000011000 0 9,000000010011 0 10,000000010000 0 11,
000000011011 1 5,000000010100 2 4,000000011100 3 3,000000010010 4 3,
000000011110 6 2,000000010101 7 2,000000010001 8 2,000000011111 17 1,
000000011010 18 1,000000011001 19 1,000000010111 20 1,000000010110 21 1,
0000000011010 0 12,0000000011001 0 13,0000000011000 0 14,0000000010111 0 15,
0000000010110 1 6,0000000010101 1 7,0000000010100 2 5,0000000010011 3 4,
0000000010010 5 3,0000000010001 9 2,0000000010000 10 2,0000000011111 22 1,
0000000011110 23 1,0000000011101 24 1,0000000011100 25 1,0000000011011 26 1,
00000000011111 0 16,00000000011110 0 17,00000000011101 0 18,00000000011100 0 19,
00000000011011 0 20,00000000011010 0 21,00000000011001 0 22,00000000011000 0 23,
00000000010111 0 24,00000000010110 0 25,00000000010101 0 26,00000000010100 0 27,
00000000010011 0 28,00000000010010 0 29,00000000010001 0 30,00000000010000 0 31,
000000000011000 0 32,000000000010111 0 33,000000000010110 0 34,000000000010101 0 35,
000000000010100 0 36,000000000010011 0 37,000000000010010 0 38,000000000010001 0 39,
000000000010000 0 40,000000000011111 1 8,000000000011110 1 9,000000000011101 1 10,
000000000011100 1 11,000000000011011 1 12,000000000011010 1 13,000000000011001 1 14,
0000000000010011 1 15,0000000000010010 1 16,0000000000010001 1 17,0000000000010000 1 18,
0000000000010100 6 3,0000000000011010 11 2,0000000000011001 12 2,0000000000011000 13 2,
0000000000010111 14 2,0000000000010110 15 2,0000000000010101 16 2,0000000000011111 27 1,
0000000000011110 28 1,0000000000011101 29 1,0000000000011100 30 1,0000000000011011 31 1
"""
EOB, ESCAPE = "eob", "escape"


def _table(codes, width):
    """Tabla de busqueda directa: los proximos `width` bits -> (largo, valor)."""
    table = [None] * (1 << width)
    for bits, value in codes:
        base = int(bits, 2) << (width - len(bits))
        for i in range(1 << (width - len(bits))):
            table[base + i] = (len(bits), value)
    return table


_ac_codes = [("10", EOB), ("000001", ESCAPE)]
for entry in _AC.replace("\n", "").split(","):
    bits, run, level = entry.split()
    _ac_codes.append((bits, (int(run), int(level))))
AC_TABLE = _table(_ac_codes, 16)
DC_LUMA = _table(zip("100 00 01 101 110 1110 11110 111110 1111110".split(), range(9)), 8)
DC_CHROMA = _table(zip("00 01 10 110 1110 11110 111110 1111110 11111110".split(), range(9)), 8)


class Bits:
    """Lee la secuencia en palabras de 16 bits little-endian, bit alto primero."""

    def __init__(self, data):
        words = np.frombuffer(data[:len(data) & ~1], dtype="<u2")
        self.data = words.astype(">u2").tobytes() + b"\x00" * 8
        self.pos = 0

    def peek(self, n):
        byte, shift = divmod(self.pos, 8)
        value = int.from_bytes(self.data[byte:byte + 4], "big")
        return (value >> (32 - shift - n)) & ((1 << n) - 1)

    def read(self, n):
        value = self.peek(n)
        self.pos += n
        return value

    def symbol(self, table, width):
        hit = table[self.peek(width)]
        if hit is None:
            raise ValueError("codigo invalido")
        self.pos += hit[0]
        return hit[1]


def decode_blocks(frame, macroblocks):
    """Descomprime el bitstream (version 3) a bloques de coeficientes."""
    magic = int.from_bytes(frame[2:4], "little")
    qscale = int.from_bytes(frame[4:6], "little")
    version = int.from_bytes(frame[6:8], "little")
    if magic != 0x3800 or version != 3:
        raise ValueError("no es un fondo comprimido")
    bits = Bits(frame[8:])
    quant = QUANT.tolist()
    blocks = np.zeros((macroblocks * 6, 64), dtype=np.int64)
    previous = [0, 0, 0]  # Cr, Cb, Y
    for index in range(macroblocks * 6):
        slot = index % 6
        channel = slot if slot < 2 else 2
        size = bits.symbol(DC_CHROMA if slot < 2 else DC_LUMA, 8)
        diff = 0
        if size:
            diff = bits.read(size)
            if not diff >> (size - 1):
                diff -= (1 << size) - 1
        previous[channel] += diff * 4
        dc = ((previous[channel] + 512) & 1023) - 512
        block = blocks[index]
        if qscale == 0:
            block[0] = max(-0x4000, min(0x3FFF, dc << 5))
        else:
            round_ = 0 if dc == 0 else (8 if dc < 0 else -8)
            block[0] = max(-0x4000, min(0x3FFF, ((dc * quant[0]) << 4) + round_))
        k = 0
        while True:
            symbol = bits.symbol(AC_TABLE, 16)
            if symbol == EOB:
                break
            if symbol == ESCAPE:
                raw = bits.read(16)
                run, level = raw >> 10, ((raw & 1023) ^ 512) - 512
            else:
                run, level = symbol
                if bits.read(1):
                    level = -level
            k += run + 1
            if k > 63:
                break
            scq = qscale * quant[k]
            if scq == 0:
                value = level << 5
            else:
                round_ = 0 if level == 0 else (8 if level < 0 else -8)
                value = (((level * scq) >> 3) << 4) + round_
            block[ZIGZAG[k]] = max(-0x4000, min(0x3FFF, value))
    return blocks.reshape(-1, 8, 8)


def idct(blocks):
    first = np.clip((blocks @ SCALE.T + 0x20000) >> 18, -32768, 32767)
    second = np.clip((first.transpose(0, 2, 1) @ SCALE.T + 0x20000) >> 18, -32768, 32767)
    return np.clip(sext9(second), -128, 127)


def sext9(v):
    return ((v + 256) & 511) - 256


def to_rgb(blocks):
    """(macrobloques*6, 8, 8) -> (macrobloques, 16, 16, 3) con la formula del MDEC."""
    b = blocks.reshape(-1, 6, 8, 8)
    cr, cb = b[:, 0], b[:, 1]
    luma = np.zeros((len(b), 16, 16), dtype=np.int64)
    luma[:, :8, :8], luma[:, :8, 8:] = b[:, 2], b[:, 3]
    luma[:, 8:, :8], luma[:, 8:, 8:] = b[:, 4], b[:, 5]
    r = (359 * cr + 0x80) >> 8
    g = ((((-88 * cb) >> 3) & ~3) + ((-183 * cr) >> 3) + 0x10) >> 5
    bl = (454 * cb + 0x80) >> 8
    channels = []
    for chroma in (r, g, bl):
        big = chroma.repeat(2, axis=1).repeat(2, axis=2)
        channels.append(np.clip(sext9(luma + big), -128, 127) + 128)
    return np.stack(channels, axis=-1)


def decode(frame):
    """Devuelve el fondo como pixeles de 15 bits (240, 320), igual que en la VRAM."""
    cols, rows = WIDTH // 16, HEIGHT // 16
    rgb = to_rgb(idct(decode_blocks(frame, cols * rows)))
    five = np.minimum((rgb + 4) >> 3, 31).astype(np.uint16)
    pixels = five[..., 0] | (five[..., 1] << 5) | (five[..., 2] << 10)
    # Los macrobloques vienen por columnas.
    return pixels.reshape(cols, rows, 16, 16).transpose(1, 2, 0, 3).reshape(HEIGHT, WIDTH)


def dump_name(pixels, bit15=0):
    data = (pixels | (bit15 << 15)).astype("<u2").tobytes()
    return "vram-write-%s.png" % xxhash.xxh3_128_hexdigest(data).upper()


def to_image(pixels):
    channels = [((pixels >> s) & 31).astype(np.uint8) for s in (0, 5, 10)]
    rgb = np.stack([(c << 3) | (c >> 2) for c in channels], axis=-1)
    return Image.fromarray(rgb, "RGB")


def frames(disc):
    for path in sorted(glob.glob(os.path.join(disc, "**", "*.BSS"), recursive=True)):
        with open(path, "rb") as f:
            data = f.read()
        for offset in range(0, len(data), CHUNK):
            yield os.path.basename(path), offset // CHUNK, data[offset:offset + CHUNK]


def main():
    disc, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    done = failed = 0
    for name, number, frame in frames(disc):
        try:
            pixels = decode(frame)
        except ValueError as error:
            failed += 1
            print(f"{name} #{number}: {error}")
            continue
        to_image(pixels).save(os.path.join(out, dump_name(pixels)))
        done += 1
    print(f"{done} fondos extraidos, {failed} sin decodificar")


if __name__ == "__main__":
    main()
