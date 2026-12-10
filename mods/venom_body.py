"""Cuerpo de Venom sobre el esqueleto de Spidey.

Las animaciones de jefe de Venom no sirven para el personaje jugable (se le
separaban las piernas y se veia gigante). Los dos modelos estan cortados en las
mismas piezas, asi que se toma el esqueleto y las 300 animaciones de Spidey y se
le ponen las mallas y texturas de Venom, escaladas a su tamano.
"""
import struct

# Para cada malla de Spidey: (malla(s) de Venom, escala x, y, z).
# Las duplicadas son las dos versiones de cada mano.
LEG = (0.66, 0.58, 0.66)
ARM = (0.62, 0.53, 0.62)
HAND = (0.58, 0.55, 0.58)
FOOT = (0.60, 0.60, 0.60)
PARTS = [
    ((0,), (0.56, 0.55, 0.60)),      # cadera
    ((7,), (0.50, 0.53, 0.60)),      # pecho
    ((8,), (0.54, 0.55, 0.60)),      # abdomen
    ((9,), ARM), ((10,), ARM), ((11,), HAND), ((11,), HAND),
    ((16, 15), (0.62, 0.62, 0.62)),  # cabeza (con el cuello)
    ((12,), ARM), ((13,), ARM), ((14,), HAND), ((14,), HAND),
    ((4,), LEG), ((5,), LEG), ((6,), FOOT),
    ((1,), LEG), ((2,), LEG), ((3,), FOOT),
]
# Animaciones largas de "gestos estando quieto": se reemplazan por la de estar
# quieto solo si hace falta lugar.
SPARE_ANIMATIONS = [290, 293, 280, 292, 291, 275, 124]
HEADER = 28


def u16(data, pos):
    return struct.unpack_from("<H", data, pos)[0]


def u32(data, pos):
    return struct.unpack_from("<I", data, pos)[0]


class Model:
    def __init__(self, data):
        self.data = data
        self.tags = u32(data, 4)
        count = u32(data, 8)
        self.objects = [data[12 + i * 36:12 + (i + 1) * 36] for i in range(count)]
        table = 12 + count * 36
        meshes = u32(data, table)
        offsets = [u32(data, table + 4 + i * 4) for i in range(meshes)]
        self.meshes = [parse_mesh(data, o) for o in offsets]
        length = u32(data, self.tags + 4)
        self.animation_block = data[self.tags + 8:self.tags + 8 + length]
        pos = self.tags + 8 + length
        self.extra_tags = {}
        while data[pos:pos + 4] != b"\xff\xff\xff\xff":
            size = u32(data, pos + 4)
            self.extra_tags[data[pos:pos + 4]] = data[pos:pos + 8 + size]
            pos += 8 + size
        self.names = [data[pos + 4 + i * 4:pos + 8 + i * 4] for i in range(meshes)]
        self.texture_start = pos + 4 + meshes * 4

    def position(self, mesh):
        """Posicion del hueso que usa esa malla."""
        for obj in self.objects:
            if u16(obj, 22) == mesh:
                return struct.unpack_from("<3i", obj, 4)
        raise SystemExit(f"La malla {mesh} no tiene hueso")


def parse_mesh(data, offset):
    flags, nv, nn, nf = struct.unpack_from("<4H", data, offset)
    head = data[offset:offset + HEADER]
    verts = [list(struct.unpack_from("<hhhH", data, offset + HEADER + i * 8)) for i in range(nv)]
    pos = offset + HEADER + nv * 8
    normals = [data[pos + i * 8:pos + i * 8 + 8] for i in range(nn)]
    pos += nn * 8
    faces = []
    for _ in range(nf):
        size = u16(data, pos + 2)
        faces.append(bytearray(data[pos:pos + size]))
        pos += size
    return {"head": head, "verts": verts, "normals": normals, "faces": faces}


def shared_vertices(model):
    """Indice global -> (malla, vertice): los puntos que una pieza le presta a otra."""
    found = []
    for m, mesh in enumerate(model.meshes):
        found += [(m, i) for i, v in enumerate(mesh["verts"]) if v[3] == 1]
    return found


def build_meshes(venom):
    shared = shared_vertices(venom)
    new_index = {}  # (malla de Venom, vertice) -> indice global nuevo
    counter = 0
    result = []
    for sources, scale in PARTS:
        main = sources[0]
        verts, vertex_normals, face_normals, faces = [], [], [], []
        total = sum(len(venom.meshes[s]["verts"]) for s in sources)
        done_verts = done_faces = 0
        for source in sources:
            mesh = venom.meshes[source]
            nv = len(mesh["verts"])
            shift = [(a - b) // 256 for a, b in zip(venom.position(source), venom.position(main))]
            for i, (x, y, z, kind) in enumerate(mesh["verts"]):
                if kind == 2:
                    owner, j = shared[y]
                    if owner in sources:  # punto de la misma pieza unida: se copia
                        ox, oy, oz, _ = venom.meshes[owner]["verts"][j]
                        move = [(a - b) // 256 for a, b in zip(venom.position(owner), venom.position(main))]
                        point = (ox + move[0], oy + move[1], oz + move[2])
                        verts.append([int(round(c * s)) for c, s in zip(point, scale)] + [0])
                    else:
                        verts.append([x, new_index[(owner, j)], z, 2])
                    continue
                point = (x + shift[0], y + shift[1], z + shift[2])
                verts.append([int(round(c * s)) for c, s in zip(point, scale)] + [kind])
                if kind == 1:
                    new_index[(source, i)] = counter
                    counter += 1
            vertex_normals += mesh["normals"][:nv]
            face_normals += mesh["normals"][nv:]
            for face in mesh["faces"]:
                face = bytearray(face)
                for k in range(4):
                    face[4 + k] += done_verts
                # La cuarta esquina de un triangulo no se usa y vale 0.
                if not u16(face, 0) & 0x10 == 0:
                    face[7] = 0
                normal = u16(face, 12)
                struct.pack_into("<H", face, 12, total + done_faces + (normal - nv))
                faces.append(face)
            done_verts += nv
            done_faces += len(mesh["faces"])
        result.append(pack_mesh(venom.meshes[main]["head"], verts, vertex_normals + face_normals, faces, scale))
    return result


def pack_mesh(head, verts, normals, faces, scale):
    head = bytearray(head)
    struct.pack_into("<3H", head, 2, len(verts), len(normals), len(faces))
    struct.pack_into("<I", head, 8, int(u32(head, 8) * max(scale)))
    solid = [v for v in verts if v[3] != 2]
    if solid:
        box = []
        for axis in range(3):
            values = [v[axis] for v in solid]
            box += [-(-max(values) // 16), min(values) // 16]
        struct.pack_into("<6h", head, 12, *box)
    body = b"".join(struct.pack("<hhhH", *v) for v in verts) + b"".join(normals) + b"".join(bytes(f) for f in faces)
    return bytes(head) + body


def fit_animations(block, room):
    """Devuelve el bloque de animaciones, achicado si no entra en `room` bytes."""
    count = u32(block, 0)
    table = [struct.unpack_from("<II", block, 4 + i * 8) for i in range(count)]
    starts = sorted(o for o, _ in table) + [len(block)]
    data = {i: block[o:starts[starts.index(o) + 1]] for i, (o, _) in enumerate(table)}
    spare = list(SPARE_ANIMATIONS)
    dropped = []
    while 4 + count * 8 + sum(len(data[i]) for i in range(count) if i not in dropped) + 4 > room:
        if not spare:
            raise SystemExit("El modelo no entra en el lugar del original")
        dropped.append(spare.pop(0))
    out, entries, position = [], {}, 4 + count * 8
    for i in sorted(range(count), key=lambda n: table[n][0]):
        if i in dropped:
            continue
        entries[i] = (position, table[i][1])
        out.append(data[i])
        position += len(data[i])
    for i in dropped:
        entries[i] = entries[0]
    packed = struct.pack("<I", count) + b"".join(struct.pack("<II", *entries[i]) for i in range(count)) + b"".join(out)
    return packed + b"\x00" * (-len(packed) % 4), dropped


def build(spidey_data, venom_data):
    """Devuelve (modelo nuevo, animaciones sacrificadas, posicion nueva de las texturas - vieja)."""
    spidey, venom = Model(spidey_data), Model(venom_data)
    meshes = build_meshes(venom)
    count = len(spidey.objects)
    first = 12 + count * 36 + 4 + len(meshes) * 4
    offsets, position = [], first
    for mesh in meshes:
        offsets.append(position)
        position += len(mesh)
    geometry = b"".join(meshes)
    geometry += b"\x00" * (-(first + len(geometry)) % 4)
    tags_at = first + len(geometry)

    head = (venom_data[:4] + struct.pack("<II", tags_at, count) + b"".join(spidey.objects)
            + struct.pack("<I", len(meshes)) + struct.pack("<%dI" % len(offsets), *offsets) + geometry)

    extra = spidey.extra_tags[b"HIER"] + venom.extra_tags.get(b"RGBs", b"")
    names = b"\xff\xff\xff\xff" + b"".join(spidey.names)
    textures = venom_data[venom.texture_start:]
    fixed = len(head) + 8 + len(extra) + len(names) + len(textures)
    block, dropped = fit_animations(spidey.animation_block, len(spidey_data) - fixed)

    before = head + spidey_data[spidey.tags:spidey.tags + 4] + struct.pack("<I", len(block)) + block + extra + names
    return before + textures, dropped, len(before) - venom.texture_start
