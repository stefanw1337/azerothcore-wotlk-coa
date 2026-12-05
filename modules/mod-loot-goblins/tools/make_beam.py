"""Writes the loot beam: a tall additive light pillar (3 crossed planes) as a WotLK (v264) M2 + skin, and one BLP
texture per quality. The model's texture is a creature skin (type 11), so one model serves every colour.
Sparkles: small camera-facing glints (billboarded bones) that rise up the beam, flare and fade, on a loop.

Usage: make_beam.py <output folder> <wow-model-toolkit/scripts>"""
import math, struct, sys
from pathlib import Path

OUT = Path(sys.argv[1])
FOLDER = "Creature\\LootGoblins\\Beam"
NAME = "LootBeam"
HEIGHT, RADIUS = 14.0, 0.55
SPARKLES, LOOP_MS = 14, 2600        # glints in flight at once; one rise takes the loop
RISE, SPARK_SIZE = 5.0, 0.16
COLOURS = {  # quality -> (name, rgb)
    1: ("white", (200, 200, 200)), 2: ("green", (30, 230, 30)), 3: ("blue", (20, 70, 255)),
    4: ("purple", (130, 20, 255)), 5: ("orange", (255, 140, 20)), 6: ("gold", (255, 215, 80)),
}


def blp(rgb, w=32, h=128):
    """BLP2, uncompressed BGRA (encoding 3), 8-bit alpha, with mip levels."""
    levels, data = [], b""
    ww, hh = w, h
    while True:
        px = bytearray()
        for y in range(hh):
            t = y / max(1, hh - 1)                   # 0 top .. 1 bottom (row 0 = top of the texture)
            fade = t ** 1.6                          # bright at the bottom, gone at the top
            for x in range(ww):
                s = abs((x + 0.5) / ww * 2 - 1)      # 0 centre .. 1 edge
                core = max(0.0, 1 - s) ** 1.5
                a = int(255 * fade * core)
                white = core ** 6 * 0.12     # only a thin hot centre: three crossed additive planes add up fast
                r, g, b = (int(min(255, c * (1 - white) + 255 * white)) for c in rgb)
                px += bytes((b, g, r, a))
        levels.append(bytes(px))
        if ww == 1 and hh == 1:
            break
        ww, hh = max(1, ww // 2), max(1, hh // 2)
    header = bytearray(b"BLP2" + struct.pack("<I", 1) + bytes((3, 8, 8, 1)) + struct.pack("<II", w, h))
    offsets, sizes, body, pos = [], [], b"", 148 + 1024
    for lv in levels:
        offsets.append(pos + len(body)); sizes.append(len(lv)); body += lv
    offsets += [0] * (16 - len(offsets)); sizes += [0] * (16 - len(sizes))
    header += struct.pack("<16I", *offsets) + struct.pack("<16I", *sizes)
    return bytes(header) + bytes(1024) + body


def sparkle_tracks(i):
    """Keys for glint i: rises RISE yards over the loop, grows in, holds, shrinks out (scale 0 hides it, additive)."""
    import random
    rnd = random.Random(1000 + i)
    phase = i / SPARKLES
    a = rnd.uniform(0, 2 * math.pi)
    r = rnd.uniform(0.05, RADIUS * 0.9)
    x, y = math.cos(a) * r, math.sin(a) * r
    z0 = rnd.uniform(0.0, 1.2)
    size = rnd.uniform(0.6, 1.25)

    def at(u):                                       # u = 0..1 along this glint's life
        z = z0 + RISE * u
        if u < 0.15:
            k = u / 0.15
        elif u < 0.6:
            k = 1.0 + 0.35 * math.sin((u - 0.15) / 0.45 * math.pi)   # a little flare in the middle
        else:
            k = max(0.0, (1 - u) / 0.4)
        return (x, y, z), size * k

    times, pos, scl = [], [], []
    steps = 12
    for n in range(steps + 1):                       # sample the loop; at the wrap the glint jumps (at scale 0)
        t = int(LOOP_MS * n / steps)
        u = (n / steps + phase) % 1.0
        p, k = at(u)
        times.append(t); pos.append(p); scl.append(k)
    wrap = int(round((1.0 - phase) % 1.0 * LOOP_MS))
    if 0 < wrap < LOOP_MS:                           # exact keys either side of the wrap
        for t, u in ((wrap - 1, 0.9999), (wrap, 0.0)):
            p, k = at(u)
            j = next((j for j, tt in enumerate(times) if tt > t), len(times))
            if times[j - 1] == t:
                pos[j - 1], scl[j - 1] = p, k
            else:
                times.insert(j, t); pos.insert(j, p); scl.insert(j, k)
    return (x, y), times, pos, scl


def m2():
    # 3 vertical planes through the centre, 60 degrees apart, each 4 vertices.
    verts, tris = [], []
    for k in range(3):
        a = math.pi * k / 3
        dx, dy = math.cos(a) * RADIUS, math.sin(a) * RADIUS
        base = len(verts)
        corners = ((-dx, -dy, 0, 0, 1), (dx, dy, 0, 1, 1), (dx, dy, HEIGHT, 1, 0), (-dx, -dy, HEIGHT, 0, 0))
        for (x, y, z, u, v) in corners:
            verts.append((x, y, z, u, v, 0))
        tris += [base, base + 1, base + 2, base, base + 2, base + 3]
    beam_verts, beam_tris = len(verts), len(tris)
    # one quad per glint, in its bone's Y-Z plane (a spherical-billboard bone turns its +X to the camera)
    sparks = [sparkle_tracks(i) for i in range(SPARKLES)]
    for i in range(SPARKLES):
        base = len(verts)
        h = SPARK_SIZE
        for (dy, dz, u, v) in ((-h, -h, 0, 1), (h, -h, 1, 1), (h, h, 1, 0), (-h, h, 0, 0)):
            verts.append((0.0, dy, dz, u, v, i + 1))
        tris += [base, base + 1, base + 2, base, base + 2, base + 3]

    d = bytearray(0x130)
    def align():
        while len(d) % 16: d.append(0)
    def put(fmt, *vals):
        align(); off = len(d); d.extend(struct.pack(fmt, *vals)); return off
    def arr(at, count, off): struct.pack_into("<II", d, at, count, off)

    struct.pack_into("<4sI", d, 0, b"MD20", 264)
    name = (NAME + "\0").encode(); align(); off = len(d); d += name; arr(0x08, len(name), off)
    struct.pack_into("<I", d, 0x10, 0)
    top = max(HEIGHT, RISE + 1.5)
    bmin, bmax = (-RADIUS, -RADIUS, 0.0), (RADIUS, RADIUS, top)
    radius = math.sqrt(RADIUS ** 2 * 2 + top ** 2) / 2
    seq = struct.pack("<HHIfIhHIII3f3ffhH", 0, 0, LOOP_MS, 0.0, 0x20, 0x7FFF, 0, 0, 0, 150, *bmin, *bmax, radius, -1, 0)
    align(); off = len(d); d += seq; arr(0x1C, 1, off)
    # sequence lookup, indexed by animation id: it must cover every id the client may ask for (Walk, Death ...),
    # -1 = "not in this model" (the client falls back to Stand); a 1-entry table made it read past the end and hang
    lookup = [0] + [-1] * 505
    off = put("<506h", *lookup); arr(0x24, 506, off)

    def track(fmt=None, times=None, values=None):
        if not times:
            return struct.pack("<hhIIII", 0, -1, 0, 0, 0, 0)
        align(); t_data = len(d); d.extend(struct.pack(f"<{len(times)}I", *times))
        align(); v_data = len(d)
        for v in values:
            d.extend(struct.pack(fmt, *v))
        align(); t_arr = len(d); d.extend(struct.pack("<II", len(times), t_data))
        align(); v_arr = len(d); d.extend(struct.pack("<II", len(values), v_data))
        return struct.pack("<hhIIII", 1, -1, 1, t_arr, 1, v_arr)            # linear, one sequence

    bones = [struct.pack("<iIhHI", -1, 0, -1, 0, 0) + track() + track() + track() + struct.pack("<3f", 0, 0, 0)]
    for (x, y), times, pos, scl in sparks:
        # translation is relative to the pivot (the glint's start point at the ground)
        tr = track("<3f", times, [(px - x, py - y, pz) for px, py, pz in pos])
        sc = track("<3f", times, [(k, k, k) for k in scl])
        bones.append(struct.pack("<iIhHI", -1, 0x8, -1, 0, 0) + tr + track() + sc + struct.pack("<3f", x, y, 0.0))
    align(); off = len(d)
    for b in bones:
        d += b
    arr(0x2C, len(bones), off)
    off = put("<27h", *([-1] * 27)); arr(0x34, 27, off)                    # key bones: none
    align(); off = len(d)
    for (x, y, z, u, v, bone) in verts:
        px, py = (x, y) if bone == 0 else (sparks[bone - 1][0][0] + x, sparks[bone - 1][0][1] + y)
        d += struct.pack("<3f4B4B3f2f2f", px, py, z, 255, 0, 0, 0, bone, 0, 0, 0, 1, 0, 0, u, v, 0, 0)
    arr(0x3C, len(verts), off)
    struct.pack_into("<I", d, 0x44, 1)                                       # one skin profile
    texname = b"\0"; align(); toff = len(d); d += texname
    spark_name = (FOLDER + "\\sparkle.blp\0").encode(); align(); soff = len(d); d += spark_name
    align(); off = len(d)
    d += struct.pack("<IIII", 11, 0, 1, toff)      # texture 0: creature skin 1 (the beam colour)
    d += struct.pack("<IIII", 0, 0, len(spark_name), soff)                 # texture 1: the glint
    arr(0x50, 2, off)
    # texture weight: full, keyed once for the one sequence
    align(); ts = len(d); d += struct.pack("<I", 0)
    align(); vs = len(d); d += struct.pack("<h", 32767)
    align(); tsa = len(d); d += struct.pack("<II", 1, ts)
    align(); vsa = len(d); d += struct.pack("<II", 1, vs)
    off = put("<hhIIII", 0, -1, 1, tsa, 1, vsa); arr(0x58, 1, off)
    off = put("<14h", *([-1] * 11 + [0] + [-1] * 2)); arr(0x68, 14, off)     # replaceable lookup: type 11 -> texture 0
    off = put("<HHHH", 0x01 | 0x02 | 0x04 | 0x10, 4, 0x01 | 0x02 | 0x04 | 0x10, 4); arr(0x70, 2, off)   # both additive
    off = put(f"<{1 + SPARKLES}H", *range(1 + SPARKLES)); arr(0x78, 1 + SPARKLES, off)   # bone lookup
    off = put("<2h", 0, 1); arr(0x80, 2, off)                                # texture lookup
    off = put("<h", 0); arr(0x88, 1, off)                                    # texture unit lookup
    off = put("<h", 0); arr(0x90, 1, off)                                    # transparency lookup
    off = put("<h", -1); arr(0x98, 1, off)                                   # texture transform lookup: none
    struct.pack_into("<3f3ff", d, 0xA0, *bmin, *bmax, radius)
    align()

    s = bytearray(48)
    def sput(raw):
        while len(s) % 16: s.append(0)
        o = len(s); s.extend(raw); return o
    o = sput(struct.pack(f"<{len(verts)}H", *range(len(verts))))
    struct.pack_into("<4sII", s, 0, b"SKIN", len(verts), o)
    o = sput(struct.pack(f"<{len(tris)}H", *tris)); struct.pack_into("<II", s, 12, len(tris), o)
    # per-vertex bone indices into the submesh's slice of the bone lookup
    props = b"".join(bytes([0, 0, 0, 0]) if bone == 0 else bytes([bone - 1, 0, 0, 0]) for (*_, bone) in verts)
    o = sput(props); struct.pack_into("<II", s, 20, len(verts), o)
    spark_verts, spark_tris = len(verts) - beam_verts, len(tris) - beam_tris
    sub = (struct.pack("<10H3f3ff", 0, 0, 0, beam_verts, 0, beam_tris, 1, 0, 0, 0,
                       0, 0, HEIGHT / 2, 0, 0, HEIGHT / 2, radius)
           + struct.pack("<10H3f3ff", 0, 0, beam_verts, spark_verts, beam_tris, spark_tris, SPARKLES, 1, 0, 0,
                         0, 0, RISE / 2, 0, 0, RISE / 2, radius))
    o = sput(sub); struct.pack_into("<II", s, 28, 2, o)
    batch = (struct.pack("<BbHHHhHHHHHHH", 0, 0, 0, 0, 0, -1, 0, 0, 1, 0, 0, 0, 0)
             + struct.pack("<BbHHHhHHHHHHH", 0, 1, 0, 1, 1, -1, 1, 0, 1, 1, 0, 0, 0))
    o = sput(batch); struct.pack_into("<II", s, 36, 2, o)
    struct.pack_into("<I", s, 44, 1)
    return bytes(d), bytes(s)


folder = OUT / FOLDER.replace("\\", "/")
folder.mkdir(parents=True, exist_ok=True)
model, skin = m2()
(folder / f"{NAME}.m2").write_bytes(model)
(folder / f"{NAME}00.skin").write_bytes(skin)
sys.path.insert(0, sys.argv[2])
from PIL import Image
from assets import texture   # BC3 (DXT5) BLP with mips, as the D3 goblins use

def png(rgb, w=32, h=128):
    im = Image.new("RGBA", (w, h))
    for y in range(h):
        fade = (y / (h - 1)) ** 1.6
        for x in range(w):
            s = abs((x + 0.5) / w * 2 - 1)
            core = max(0.0, 1 - s) ** 1.5
            white = core ** 6 * 0.12     # only a thin hot centre: three crossed additive planes add up fast
            r, g, b = (int(min(255, c * (1 - white) + 255 * white)) for c in rgb)
            im.putpixel((x, y), (r, g, b, int(255 * fade * core * 0.35)))
    return im

def sparkle_png(w=32):
    """A soft white glint with a four-pointed star."""
    im = Image.new("RGBA", (w, w))
    for yy in range(w):
        for xx in range(w):
            dx, dy = (xx + 0.5) / w * 2 - 1, (yy + 0.5) / w * 2 - 1
            rr = math.hypot(dx, dy)
            glow = max(0.0, 1 - rr) ** 3
            star = max(0.0, 1 - abs(dx) * 9) * max(0.0, 1 - abs(dy)) + max(0.0, 1 - abs(dy) * 9) * max(0.0, 1 - abs(dx))
            a = min(1.0, glow + star * 0.8)
            im.putpixel((xx, yy), (255, 250, 235, int(255 * a)))
    return im


src = OUT / "sparkle.png"
sparkle_png().save(src)
dst = folder / "sparkle.blp"
if dst.exists():
    dst.unlink()
texture(src, dst, "alpha")
src.unlink()

for q, (name, rgb) in COLOURS.items():
    src = OUT / f"beam_{name}.png"
    png(rgb).save(src)
    dst = folder / f"beam_{name}.blp"
    if dst.exists():
        dst.unlink()
    texture(src, dst, "alpha")
    src.unlink()
print(f"{FOLDER}\\{NAME}.m2", " ".join(f"{q}:beam_{n}" for q, (n, _) in COLOURS.items()))
