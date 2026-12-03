"""Give One Lazy Thin a Kul Tiran that keeps the Twin's own hair and beard: the Kul Tiran male model with his own hair
and beards hidden and the Thin Twins' hairstyles, beards and hat cuts carried onto his head. Every hair and beard
point is carried with the skin point it hangs from: the face is matched by chin, mouth, nose and crown, the rest of the
head by its size, and the point keeps its distance and direction from the skin, so a beard follows the wider jaw and
long hair still falls on the shoulders. Points are bound to the Kul Tiran's matching bones and kept outside his skin.
The model gets its own hidden race (124, "Kul Tiran Twin"), a copy of the Kul Tiran's skin and faces with the Thin
Twins' hair, hair colours and beards, so the Twin's own choices show unchanged and real Kul Tirans keep theirs.
    python mkkultirantwin.py <kultiranmale.m2> <kultiranmale00.skin> <thintwinsmale.m2> <thintwinsmale00.skin>
                             <out .m2> <out 00.skin>
    python mkkultirantwin.py --client <Data folder> [<backup folder>]
    python mkkultirantwin.py --server <dbc folder> [<more dbc folders>]
The client form builds the model from the client's own two models, adds the race, display 977603 and model 901399 to
the client's newest tables up to patch-ZZZZZY.MPQ and merges it all into patch-ZZZZZY.MPQ; archives that load after
it and carry one of those tables get the same rows in their copy. The server form adds display 977603 and model
901399 to the CreatureDisplayInfo.dbc and CreatureModelData.dbc of each folder that has them."""
import shutil
import struct
import sys
from pathlib import Path

from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
for folder in (HERE, HERE.parents[2] / "tools" if len(HERE.parents) > 2 else HERE):
    if str(folder) not in sys.path:
        sys.path.append(str(folder))
import build_vault_patches as patches  # noqa: E402

KUL_TIRAN_RACE, TWINS_RACE, RACE, MALE = 16, 96, 124, 0
RACE_NAME = "Kul Tiran Twin"
DISPLAY, MODEL = 977603, 901399
MODEL_PATH = "custom\\thintwins\\native\\male\\kultirantwinmale.m2"
HAIR, BEARD, CUTS = (2, 3, 4), (102, 103, 104, 105, 106, 107), (302, 303, 304)
HIDDEN_FROM = {range(1, 100): 90, range(101, 200): 190, range(301, 400): 390}
BODY_GEOSETS = (0, 10000)
KEY_HEAD, KEY_JAW = 6, 7
CAPES = 15
FACIAL_SECTION, HAIR_SECTION = 2, 3
SECTION_TEXTURES, SECTION_VARIATION, SECTION_COLOR = (4, 5, 6), 8, 9
VERTEX_SIZE, BONE_SIZE, SUBMESH_SIZE, UNIT_SIZE = 48, 88, 48, 24
VERTICES, BONES, KEY_BONES, BONE_COMBOS = 60, 44, 52, 120
SKIN_VERTICES, SKIN_INDICES, SKIN_PROPERTIES, SKIN_SUBMESHES, SKIN_UNITS = 4, 12, 20, 28, 36
REACH, GAP, OUTSIDE_PASSES = 0.07, 0.004, 2
SHELL_AROUND, SHELL_DOWN, SHELL_BLUR = 48, 24, 6
DRAPE_ROUNDS, DRAPE_REACH, DRAPE_GAP = 40, 0.02, 0.01
FOLLOW_NEAR, FOLLOW_FAR, FOLLOW_REACH = 0.03, 0.1, 0.03
RATIO_LIMITS = (1.2, 2.2)

CHR_RACES = "DBFilesClient\\ChrRaces.dbc"
MODEL_DATA, DISPLAY_INFO = "DBFilesClient\\CreatureModelData.dbc", "DBFilesClient\\CreatureDisplayInfo.dbc"
SECTION_TABLES = ("DBFilesClient\\CharSections.dbc", "DBFilesClient\\HDCharSections.dbc")
HAIR_TABLES = ("DBFilesClient\\CharHairGeosets.dbc", "DBFilesClient\\HDCharHairGeosets.dbc")
FACIAL_TABLES = ("DBFilesClient\\CharacterFacialHairStyles.dbc", "DBFilesClient\\HDCharacterFacialHairStyles.dbc")
BARBER = "DBFilesClient\\BarberShopStyle.dbc"
BARBER_FIELDS, BARBER_FIRST_ID, BARBER_PER_SEX = 40, 9600, 50
BARBER_HAIR, BARBER_FACIAL, BARBER_SKIN = 0, 2, 3
BARBER_IDS = {BARBER_HAIR: range(0, 10), BARBER_FACIAL: range(10, 40), BARBER_SKIN: range(40, 50)}
BARBER_COSTS = {BARBER_HAIR: 1.0, BARBER_FACIAL: 0.75, BARBER_SKIN: 0.5}
CHR_DISPLAYS, CHR_NAMES = (4, 5), (14, 31, 48)
MODEL_NAME_FIELD, DISPLAY_MODEL_FIELD = 2, 1


def arr(data, offset):
    return struct.unpack_from("<II", data, offset)


class Blob:
    def __init__(self, data):
        self.data = bytearray(data)

    def append(self, payload, align=16):
        while len(self.data) % align:
            self.data.append(0)
        offset = len(self.data)
        self.data += payload
        return offset


def bone_parents(m2):
    count, offset = arr(m2, BONES)
    return [struct.unpack_from("<h", m2, offset + bone * BONE_SIZE + 8)[0] for bone in range(count)]


def pivots(m2):
    count, offset = arr(m2, BONES)
    return np.array([struct.unpack_from("<3f", m2, offset + bone * BONE_SIZE + 76) for bone in range(count)])


def subtree(parents, roots):
    inside = set(roots)
    grown = True
    while grown:
        grown = False
        for bone, parent in enumerate(parents):
            if parent in inside and bone not in inside:
                inside.add(bone)
                grown = True
    return inside


def load_mesh(m2, skin, wanted):
    raw = vertex_table(m2)
    positions = raw[:, 0:12].copy().view(np.float32).reshape(-1, 3).astype(np.float64)
    weights, indices = raw[:, 12:16].astype(np.int32), raw[:, 16:20].astype(np.int32)
    bones = indices[np.arange(len(indices)), weights.argmax(axis=1)]
    found = [triangles_of(skin, geoset) for geoset in sorted(wanted)]
    return SimpleNamespace(positions=positions, bones=bones,
                           triangles=np.concatenate(found) if found else np.zeros((0, 3), np.int64))


def nearest(points, among, chunk=512):
    found = np.empty(len(points), np.int64)
    distance = np.empty(len(points))
    squared = (among ** 2).sum(axis=1)
    for start in range(0, len(points), chunk):
        part = points[start:start + chunk]
        gaps = squared[None, :] - 2 * part @ among.T + (part ** 2).sum(axis=1)[:, None]
        found[start:start + chunk] = gaps.argmin(axis=1)
        distance[start:start + chunk] = np.sqrt(np.maximum(gaps.min(axis=1), 0))
    return distance, found


class Head:
    def __init__(self, m2, skin):
        self.m2, self.skin = m2, skin
        count, offset = arr(m2, KEY_BONES)
        key = np.frombuffer(m2, np.int16, count, offset)
        self.head, self.jaw = int(key[KEY_HEAD]), int(key[KEY_JAW])
        self.parents, self.pivots = bone_parents(m2), pivots(m2)
        count, offset = arr(m2, BONES)
        self.keys = [struct.unpack_from("<i", m2, offset + bone * BONE_SIZE)[0] for bone in range(count)]
        self.head_bones = subtree(self.parents, {self.head})
        self.jaw_bones = subtree(self.parents, {self.jaw})
        self.body = load_mesh(m2, skin, {geoset for geoset in geosets(skin) if is_body(geoset)})
        used = np.unique(self.body.triangles)
        on_head = used[np.isin(self.body.bones[used], list(self.head_bones))]
        self.head_points, self.head_point_bones = self.body.positions[on_head], self.body.bones[on_head]
        self.low, self.high = self.head_points.min(0), self.head_points.max(0)
        self.marks = self.landmarks()

    def landmarks(self):
        p, size = self.head_points, (self.high - self.low)[2]
        mid = np.abs(p[:, 1]) < 0.035 * size
        front = p[mid, 0].max()
        lips = mid & np.isin(self.head_point_bones, list(self.jaw_bones)) & (p[:, 0] > front - 0.09 * size)
        mouth = p[lips, 2].max()
        chin = p[mid & (p[:, 0] > front - 0.15 * size), 2].min()
        band = mid & (p[:, 2] > mouth) & (p[:, 2] < mouth + 0.35 * size)
        nose = p[band][p[band, 0].argmax()][2]
        return np.array([chin, mouth, nose, p[:, 2].max()])

    def profiles(self, levels):
        size = self.marks[-1] - self.marks[0]
        width, front, depth = [], [], []
        for level in levels:
            near = self.head_points[np.abs(self.head_points[:, 2] - level) < 0.04 * size]
            mid = near[np.abs(near[:, 1]) < 0.06 * size]
            width.append(np.abs(near[:, 1]).max())
            front.append(mid[:, 0].max() if len(mid) else near[:, 0].max())
            depth.append(np.ptp(mid[:, 0]) if len(mid) else np.ptp(near[:, 0]))
        return np.array(width), np.array(front), np.array(depth)

    def surface(self, head_only=False, with_capes=False):
        triangles, positions = self.body.triangles, self.body.positions
        if head_only:
            triangles = triangles[np.isin(self.body.bones[triangles], list(self.head_bones)).all(axis=1)]
        if with_capes:
            capes = load_mesh(self.m2, self.skin, {geoset for geoset in geosets(self.skin) if geoset // 100 == CAPES})
            triangles = np.concatenate([triangles, capes.triangles])
        corners = positions[triangles]
        normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        normals /= np.linalg.norm(normals, axis=1, keepdims=True) + 1e-12
        blends = ((1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6), (1, 0, 0))
        points = np.concatenate([corners[:, 0] * a + corners[:, 1] * b + corners[:, 2] * c for a, b, c in blends])
        normals = np.concatenate([normals] * len(blends))
        outward = points - (self.high + self.low) / 2
        facing = np.einsum("ij,ij->i", outward, normals) > 0.2 * np.linalg.norm(outward, axis=1)
        return points[facing], normals[facing]


def geosets(skin):
    count, offset = arr(skin, SKIN_SUBMESHES)
    return {struct.unpack_from("<H", skin, offset + index * SUBMESH_SIZE)[0] for index in range(count)}


def is_body(geoset):
    return geoset in BODY_GEOSETS or 1000 <= geoset < 1100


def warp(points, kul_tiran, twin):
    marks, theirs = twin.marks, kul_tiran.marks
    overall = (theirs[-1] - theirs[0]) / (marks[-1] - marks[0])
    crown = (theirs[-1] - theirs[-2]) / (marks[-1] - marks[-2])
    z = points[:, 2]
    height = np.interp(z, marks, theirs)
    height = np.where(z < marks[0], theirs[0] + (z - marks[0]) * overall, height)
    height = np.where(z > marks[-1], theirs[-1] + (z - marks[-1]) * crown, height)
    levels = np.linspace(marks[0], marks[-1], 24)
    twin_width, twin_front, twin_depth = twin.profiles(levels)
    kt_width, kt_front, kt_depth = kul_tiran.profiles(np.interp(levels, marks, theirs))
    at = np.clip(z, levels[0], levels[-1])
    width = np.clip(np.interp(at, levels, kt_width / twin_width), *RATIO_LIMITS)
    depth = np.clip(np.interp(at, levels, kt_depth / twin_depth), *RATIO_LIMITS)
    front = np.interp(at, levels, kt_front) + (points[:, 0] - np.interp(at, levels, twin_front)) * depth
    face = np.c_[front, points[:, 1] * width, height]
    scale = (kul_tiran.high - kul_tiran.low) / (twin.high - twin.low)
    head = (kul_tiran.high + kul_tiran.low) / 2 + (points - (twin.high + twin.low) / 2) * scale
    middle = (twin.high[0] + twin.low[0]) / 2
    share = np.clip((points[:, 0] - middle) / (0.6 * (twin.high[0] - middle)), 0, 1)
    share *= np.clip((z - marks[0] + 0.03) / 0.03, 0, 1) * np.clip((marks[2] + 0.04 - z) / 0.03, 0, 1)
    return face * share[:, None] + head * (1 - share[:, None])


def turned(vectors, source, target):
    axis = np.cross(source, target)
    sine = np.linalg.norm(axis, axis=1, keepdims=True)
    cosine = np.einsum("ij,ij->i", source, target)[:, None]
    axis = axis / np.maximum(sine, 1e-9)
    return (vectors * cosine + np.cross(axis, vectors) * sine +
            axis * np.einsum("ij,ij->i", axis, vectors)[:, None] * (1 - cosine))


def kept_outside(placed, kt_skin, kt_normals):
    _, below = nearest(placed, kt_skin)
    depth = np.einsum("ij,ij->i", placed - kt_skin[below], kt_normals[below])
    sunk = depth < GAP
    placed[sunk] += kt_normals[below[sunk]] * (GAP - depth[sunk])[:, None]
    return placed


def head_shell(head):
    centre = (head.high + head.low) / 2
    skin, _ = head.surface(head_only=True)
    offset = skin - centre
    reach = np.linalg.norm(offset, axis=1)
    around = ((np.arctan2(offset[:, 1], offset[:, 0]) + np.pi) / (2 * np.pi) * SHELL_AROUND).astype(int) % SHELL_AROUND
    down = np.clip((np.arccos(np.clip(offset[:, 2] / reach, -1, 1)) / np.pi * SHELL_DOWN).astype(int), 0,
                   SHELL_DOWN - 1)
    shell = np.full((SHELL_AROUND, SHELL_DOWN), -np.inf)
    np.maximum.at(shell, (around, down), reach)
    shell[np.isinf(shell)] = np.nan
    while np.isnan(shell).any():
        padded = np.pad(np.pad(shell, ((1, 1), (0, 0)), mode="wrap"), ((0, 0), (1, 1)), mode="edge")
        sides = np.stack([padded[:-2, 1:-1], padded[2:, 1:-1], padded[1:-1, :-2], padded[1:-1, 2:]])
        counted = (~np.isnan(sides)).sum(axis=0)
        filled = np.where(counted > 0, np.nansum(sides, axis=0) / np.maximum(counted, 1), np.nan)
        shell = np.where(np.isnan(shell), filled, shell)
    for _ in range(SHELL_BLUR):
        padded = np.pad(np.pad(shell, ((1, 1), (0, 0)), mode="wrap"), ((0, 0), (1, 1)), mode="edge")
        shell = (shell * 2 + padded[:-2, 1:-1] + padded[2:, 1:-1] + padded[1:-1, :-2] + padded[1:-1, 2:]) / 6
    return centre, shell


def shell_reach(shell, directions):
    around = (np.arctan2(directions[:, 1], directions[:, 0]) + np.pi) / (2 * np.pi) * SHELL_AROUND - 0.5
    down = np.clip(np.arccos(np.clip(directions[:, 2], -1, 1)) / np.pi * SHELL_DOWN - 0.5, 0, SHELL_DOWN - 1)
    a, d = np.floor(around).astype(int), np.floor(down).astype(int)
    fa, fd = around - a, down - d
    d1 = np.clip(d + 1, 0, SHELL_DOWN - 1)
    at = lambda i, j: shell[i % SHELL_AROUND, j]
    return (at(a, d) * (1 - fa) * (1 - fd) + at(a + 1, d) * fa * (1 - fd) + at(a, d1) * (1 - fa) * fd +
            at(a + 1, d1) * fa * fd)


def shaped(points, kul_tiran, twin):
    twin_centre, twin_shell = head_shell(twin)
    kt_centre, kt_shell = head_shell(kul_tiran)
    offset = points - twin_centre
    reach = np.linalg.norm(offset, axis=1)
    above = reach - shell_reach(twin_shell, offset / reach[:, None])
    toward = warp(points, kul_tiran, twin) - kt_centre
    toward /= np.linalg.norm(toward, axis=1, keepdims=True)
    scale = float(np.mean((kul_tiran.high - kul_tiran.low) / (twin.high - twin.low)))
    return kt_centre + toward * (shell_reach(kt_shell, toward) + above * scale)[:, None]


def draped(placed, twin_points, kt_skin, kt_normals):
    gaps = ((twin_points[:, None, :] - twin_points[None, :, :]) ** 2).sum(axis=-1)
    blend = np.exp(-gaps / DRAPE_REACH ** 2)
    blend /= blend.sum(axis=1, keepdims=True)
    shift = np.zeros_like(placed)
    for _ in range(DRAPE_ROUNDS):
        moved = placed + shift
        _, below = nearest(moved, kt_skin)
        depth = np.einsum("ij,ij->i", moved - kt_skin[below], kt_normals[below])
        shift = blend @ (shift + np.clip(DRAPE_GAP - depth, 0, None)[:, None] * kt_normals[below])
    return placed + shift


def body_follow(placed, twin_points, kul_tiran, kt_raw, is_hair):
    skin = np.unique(kul_tiran.body.triangles)
    distance, closest = nearest(placed, kul_tiran.body.positions[skin])
    under = skin[closest]
    bones, amounts = kt_raw[under, 16:20].astype(int), kt_raw[under, 12:16].astype(float)
    on_head = (np.isin(bones, list(kul_tiran.head_bones)) * amounts).sum(axis=1) / np.maximum(amounts.sum(axis=1), 1)
    near = np.clip((FOLLOW_FAR - distance) / (FOLLOW_FAR - FOLLOW_NEAR), 0, 1)
    share = np.where(is_hair, (1 - on_head) * near, 0)
    gaps = ((twin_points[:, None, :] - twin_points[None, :, :]) ** 2).sum(axis=-1)
    blend = np.exp(-gaps / FOLLOW_REACH ** 2) * is_hair[None, :]
    share = np.where(is_hair, blend @ share / np.maximum(blend.sum(axis=1), 1e-9), 0)
    weights = [{int(bone): float(amount) for bone, amount in zip(bones[index], amounts[index]) if amount}
               for index in range(len(under))]
    return SimpleNamespace(share=share, weights=weights)


def behind_share(points, twin):
    middle, depth = (twin.high[0] + twin.low[0]) / 2, twin.high[0] - twin.low[0]
    share = np.clip((middle - 0.05 * depth - points[:, 0]) / (0.25 * depth), 0, 1)
    return share * share * (3 - 2 * share)


def carried(points, normals, kul_tiran, twin):
    scale = float(np.mean((kul_tiran.high - kul_tiran.low) / (twin.high - twin.low)))
    twin_head, twin_normals = twin.surface(head_only=True)
    kt_head, kt_head_normals = kul_tiran.surface(head_only=True)
    distance, closest = nearest(points, twin_head)
    anchor = twin_head[closest]
    moved = warp(anchor, kul_tiran, twin)
    _, landed = nearest(moved, kt_head)
    source, target = twin_normals[closest], kt_head_normals[landed]
    on_skin = moved - target * np.einsum("ij,ij->i", moved - kt_head[landed], target)[:, None]
    hung = on_skin + turned(points - anchor, source, target) * scale + target * GAP
    share = np.clip(1 - distance / REACH, 0, 1)[:, None]
    base = warp(points, kul_tiran, twin)
    placed = hung * share + base * (1 - share)
    facing = turned(normals, source, target) * share + normals * (1 - share)
    return placed, facing / np.maximum(np.linalg.norm(facing, axis=1, keepdims=True), 1e-9)


def matching_bones(kul_tiran, twin, used, hair_bones):
    keyed = {key: bone for bone, key in enumerate(kul_tiran.keys) if key >= 0}
    on_head = sorted(hair_bones | {kul_tiran.head})
    on_jaw = sorted({bone for bone in hair_bones if bone in kul_tiran.jaw_bones} | {kul_tiran.jaw})
    placed = warp(twin.pivots[sorted(used)], kul_tiran, twin)
    chosen = {}
    for bone, pivot in zip(sorted(used), placed):
        key = twin.keys[bone]
        if key >= 0 and key in keyed:
            chosen[bone] = keyed[key]
            continue
        if bone in twin.head_bones:
            pool = on_jaw if bone in twin.jaw_bones else on_head
            chosen[bone] = pool[int(np.argmin(np.linalg.norm(kul_tiran.pivots[pool] - pivot, axis=1)))]
            continue
        parent = bone
        while parent >= 0 and (twin.keys[parent] < 0 or twin.keys[parent] not in keyed):
            parent = twin.parents[parent]
        chosen[bone] = keyed[twin.keys[parent]] if parent >= 0 else kul_tiran.head
    return chosen


def vertex_table(m2):
    count, offset = arr(m2, VERTICES)
    return np.frombuffer(m2, np.uint8, count * VERTEX_SIZE, offset).reshape(-1, VERTEX_SIZE).copy()


def submeshes(skin):
    count, offset = arr(skin, SKIN_SUBMESHES)
    return [struct.unpack_from("<6H", skin, offset + index * SUBMESH_SIZE) for index in range(count)]


def triangles_of(skin, geoset):
    lookup = np.frombuffer(skin, np.uint16, *arr(skin, SKIN_VERTICES))
    corners = np.frombuffer(skin, np.uint16, *arr(skin, SKIN_INDICES))
    found = []
    for number, level, _, _, start, size in submeshes(skin):
        if number == geoset:
            first = start | level << 16
            found.append(lookup[corners[first:first + size]].astype(np.int64).reshape(-1, 3))
    return np.concatenate(found) if found else np.zeros((0, 3), np.int64)


def hidden(geoset):
    for span, base in HIDDEN_FROM.items():
        if geoset in span:
            return base + geoset % 100 % 10
    return geoset


def kul_tiran_hair_bones(kul_tiran):
    raw = vertex_table(kul_tiran.m2)
    bones = set()
    for geoset in geosets(kul_tiran.skin):
        if hidden(geoset) != geoset:
            for vertex in np.unique(triangles_of(kul_tiran.skin, geoset)):
                bones |= {int(bone) for bone, weight in zip(raw[vertex, 16:20], raw[vertex, 12:16]) if weight}
    return {bone for bone in bones if bone in kul_tiran.head_bones}


def unit_template(skin, geoset):
    numbers = [index for index, entry in enumerate(submeshes(skin)) if entry[0] == geoset]
    count, offset = arr(skin, SKIN_UNITS)
    for unit in range(count):
        if struct.unpack_from("<H", skin, offset + unit * UNIT_SIZE + 4)[0] in numbers:
            return bytearray(skin[offset + unit * UNIT_SIZE:offset + (unit + 1) * UNIT_SIZE]), numbers[0]
    raise ValueError(f"the Kul Tiran skin has no texture unit for geoset {geoset}")


def carried_model(kt_m2, kt_skin, twin_m2, twin_skin):
    kul_tiran, twin = Head(kt_m2, kt_skin), Head(twin_m2, twin_skin)
    twin_raw, kt_raw = vertex_table(twin_m2), vertex_table(kt_m2)
    wanted = [geoset for geoset in HAIR + BEARD + CUTS if geoset in geosets(twin_skin)]
    faces = {geoset: triangles_of(twin_skin, geoset) for geoset in wanted}
    used = np.unique(np.concatenate([faces[geoset].ravel() for geoset in wanted]))
    points = twin_raw[used, 0:12].copy().view(np.float32).reshape(-1, 3).astype(np.float64)
    normals = twin_raw[used, 20:32].copy().view(np.float32).reshape(-1, 3).astype(np.float64)
    placed, facing = carried(points, normals, kul_tiran, twin)
    body, body_normals = kul_tiran.surface(with_capes=True)
    for geoset in HAIR:
        if geoset in faces:
            hair = np.searchsorted(used, np.unique(faces[geoset]))
            behind = behind_share(points[hair], twin)
            mixed = placed[hair] * (1 - behind[:, None]) + shaped(points[hair], kul_tiran, twin) * behind[:, None]
            placed[hair] = draped(mixed, points[hair], body, body_normals)
    for _ in range(OUTSIDE_PASSES):
        placed = kept_outside(placed, body, body_normals)
    follow = body_follow(placed, points, kul_tiran, kt_raw,
                         np.isin(used, np.concatenate([faces[geoset].ravel() for geoset in HAIR if geoset in faces])))
    twin_bones = {int(bone) for vertex in used for bone, weight in zip(twin_raw[vertex, 16:20], twin_raw[vertex, 12:16])
                  if weight}
    bone_of = matching_bones(kul_tiran, twin, twin_bones, kul_tiran_hair_bones(kul_tiran))
    new_index = {int(vertex): len(kt_raw) + number for number, vertex in enumerate(used)}
    added = bytearray()
    weights = []
    for number, vertex in enumerate(used):
        merged = {}
        for bone, weight in zip(twin_raw[vertex, 16:20], twin_raw[vertex, 12:16]):
            if weight:
                merged[bone_of[int(bone)]] = merged.get(bone_of[int(bone)], 0) + int(weight) * (1 - follow.share[number])
        for bone, weight in follow.weights[number].items():
            merged[bone] = merged.get(bone, 0) + weight * follow.share[number]
        kept = [item for item in sorted(merged.items(), key=lambda item: -item[1])[:4] if item[1] >= 3]
        total = sum(weight for _, weight in kept)
        amounts = [int(round(255 * weight / total)) for _, weight in kept]
        amounts[0] += 255 - sum(amounts)
        weights.append([bone for bone, _ in kept])
        record = bytearray(twin_raw[vertex].tobytes())
        struct.pack_into("<3f", record, 0, *placed[number])
        struct.pack_into("<4B4B", record, 12, *(amounts + [0] * (4 - len(kept))),
                         *([bone for bone, _ in kept] + [0] * (4 - len(kept))))
        struct.pack_into("<3f", record, 20, *facing[number])
        added += record
    model = Blob(kt_m2)
    count, offset = arr(kt_m2, VERTICES)
    struct.pack_into("<II", model.data, VERTICES, count + len(used),
                     model.append(kt_m2[offset:offset + count * VERTEX_SIZE] + bytes(added)))
    combo_count, combo_offset = arr(kt_m2, BONE_COMBOS)
    combos = bytearray(kt_m2[combo_offset:combo_offset + combo_count * 2])

    arrays = {}
    for header, size in ((SKIN_VERTICES, 2), (SKIN_INDICES, 2), (SKIN_PROPERTIES, 4), (SKIN_SUBMESHES, SUBMESH_SIZE),
                         (SKIN_UNITS, UNIT_SIZE)):
        count_, at = arr(kt_skin, header)
        arrays[header] = bytearray(kt_skin[at:at + count_ * size])
    for number in range(len(arrays[SKIN_SUBMESHES]) // SUBMESH_SIZE):
        geoset = struct.unpack_from("<H", arrays[SKIN_SUBMESHES], number * SUBMESH_SIZE)[0]
        struct.pack_into("<H", arrays[SKIN_SUBMESHES], number * SUBMESH_SIZE, hidden(geoset))
    templates = {HAIR: unit_template(kt_skin, 2), BEARD: unit_template(kt_skin, 101), CUTS: unit_template(kt_skin, 301)}
    for geoset in wanted:
        triangles = faces[geoset]
        corners = np.unique(triangles)
        bones = sorted({bone for vertex in corners for bone in weights[int(np.searchsorted(used, vertex))]})
        slot = {bone: index for index, bone in enumerate(bones)}
        first_vertex = len(arrays[SKIN_VERTICES]) // 2
        first_index = len(arrays[SKIN_INDICES]) // 2
        local = {int(vertex): number for number, vertex in enumerate(corners)}
        for vertex in corners:
            arrays[SKIN_VERTICES] += struct.pack("<H", new_index[int(vertex)])
            own = [slot[bone] for bone in weights[int(np.searchsorted(used, vertex))]]
            arrays[SKIN_PROPERTIES] += bytes(own + [0] * (4 - len(own)))
        flat = [first_vertex + local[int(vertex)] for vertex in triangles.ravel()]
        arrays[SKIN_INDICES] += struct.pack(f"<{len(flat)}H", *flat)
        template, source = next((unit, number) for group, (unit, number) in templates.items() if geoset in group)
        section = bytearray(arrays[SKIN_SUBMESHES][source * SUBMESH_SIZE:(source + 1) * SUBMESH_SIZE])
        struct.pack_into("<10H", section, 0, geoset, first_index >> 16, first_vertex, len(corners),
                         first_index & 0xFFFF, len(flat), len(bones), len(combos) // 2,
                         max(len(weights[int(np.searchsorted(used, vertex))]) for vertex in corners), 0)
        combos += struct.pack(f"<{len(bones)}H", *bones)
        centre = placed[np.searchsorted(used, corners)].mean(axis=0)
        struct.pack_into("<3f", section, 20, *centre)
        struct.pack_into("<3f", section, 32, *centre)
        radius = np.linalg.norm(placed[np.searchsorted(used, corners)] - centre, axis=1).max()
        struct.pack_into("<f", section, 44, float(radius))
        target = len(arrays[SKIN_SUBMESHES]) // SUBMESH_SIZE
        arrays[SKIN_SUBMESHES] += section
        unit = bytearray(template)
        struct.pack_into("<HH", unit, 4, target, target)
        arrays[SKIN_UNITS] += unit
    struct.pack_into("<II", model.data, BONE_COMBOS, len(combos) // 2, model.append(bytes(combos), 4))
    out = Blob(kt_skin)
    for header, size in ((SKIN_VERTICES, 2), (SKIN_INDICES, 2), (SKIN_PROPERTIES, 4), (SKIN_SUBMESHES, SUBMESH_SIZE),
                         (SKIN_UNITS, UNIT_SIZE)):
        struct.pack_into("<II", out.data, header, len(arrays[header]) // size, out.append(bytes(arrays[header]), 16))
    return bytes(model.data), bytes(out.data), wanted, bone_of


def table(dbc):
    magic, count, fields, size, text_size = struct.unpack_from("<4s4I", dbc, 0)
    if magic != b"WDBC":
        raise ValueError("not a DBC table")
    rows = [list(struct.unpack_from(f"<{fields}I", dbc, 20 + index * size)) for index in range(count)]
    return rows, fields, size, bytearray(dbc[20 + count * size:20 + count * size + text_size])


def packed(rows, fields, size, texts):
    body = b"".join(struct.pack(f"<{fields}I", *row) + bytes(size - fields * 4) for row in rows)
    return struct.pack("<4s4I", b"WDBC", len(rows), fields, size, len(texts)) + body + bytes(texts)


def text(texts, value):
    offset = len(texts)
    texts += value.encode("latin1") + b"\0"
    return offset


def read_text(texts, offset):
    return bytes(texts[offset:texts.index(b"\0", offset)]).decode("latin1")


def with_race_row(dbc):
    rows, fields, size, texts = table(dbc)
    rows = [row for row in rows if row[0] != RACE]
    row = list(next(row for row in rows if row[0] == KUL_TIRAN_RACE))
    row[0] = RACE
    for field in CHR_DISPLAYS:
        row[field] = DISPLAY
    name = text(texts, RACE_NAME)
    for field in CHR_NAMES:
        row[field] = name
    return packed(rows + [row], fields, size, texts)


def with_look_rows(dbc, race_field, sex_field, section_field=None):
    rows, fields, size, texts = table(dbc)
    rows = [row for row in rows if row[race_field] != RACE]
    numbered = race_field != 0
    next_id = max(row[0] for row in rows) + 1 if numbered else 0
    added = []
    for row in rows:
        if row[sex_field] != MALE:
            continue
        if section_field is None:
            wanted = row[race_field] == TWINS_RACE
        else:
            twin_part = row[section_field] in (FACIAL_SECTION, HAIR_SECTION)
            wanted = row[race_field] == (TWINS_RACE if twin_part else KUL_TIRAN_RACE)
        if not wanted:
            continue
        copy = list(row)
        copy[race_field] = RACE
        if section_field is not None and row[section_field] == HAIR_SECTION:
            scalp = scalp_of(rows, race_field, sex_field, section_field, row[SECTION_COLOR])
            if scalp is not None:
                copy[SECTION_TEXTURES[1]], copy[SECTION_TEXTURES[2]] = scalp
        if numbered:
            copy[0] = next_id
            next_id += 1
        added.append(copy)
    return packed(rows + added, fields, size, texts), len(added)


def scalp_of(rows, race_field, sex_field, section_field, color):
    scalps = {row[SECTION_COLOR]: (row[SECTION_TEXTURES[1]], row[SECTION_TEXTURES[2]]) for row in rows
              if row[race_field] == KUL_TIRAN_RACE and row[sex_field] == MALE and row[section_field] == HAIR_SECTION
              and row[SECTION_TEXTURES[1]] and row[SECTION_TEXTURES[2]]}
    return scalps.get(color, scalps.get(0))


def display_of_race(races, race, sex=MALE):
    rows, _, _, _ = table(races)
    return next(row for row in rows if row[0] == race)[CHR_DISPLAYS[sex]]


def model_path_of(displays, models, display):
    display_rows, _, _, _ = table(displays)
    model_rows, _, _, texts = table(models)
    model = next(row for row in display_rows if row[0] == display)[DISPLAY_MODEL_FIELD]
    name = read_text(texts, next(row for row in model_rows if row[0] == model)[MODEL_NAME_FIELD])
    return (name[:-len(".mdx")] + ".m2" if name.lower().endswith(".mdx") else name), model


def with_cloned(dbc, source, clone, change, fallback=None):
    rows, fields, size, texts = table(dbc)
    rows = [row for row in rows if row[0] != clone]
    row = list(next((row for row in rows if row[0] == source), fallback or ()))
    if not row:
        raise SystemExit(f"a table has no row {source} to copy")
    row[0] = clone
    change(row, texts)
    return packed(rows + [row], fields, size, texts)


def new_model_row(row, texts):
    row[MODEL_NAME_FIELD] = text(texts, MODEL_PATH[:-len(".m2")] + ".mdx")


def new_display_row(row, _):
    row[DISPLAY_MODEL_FIELD] = MODEL


def barber_id(sex, kind, variation):
    return BARBER_FIRST_ID + sex * BARBER_PER_SEX + BARBER_IDS[kind].start + variation


def twin_variations(loaded):
    hair = table(loaded[HAIR_TABLES[0]])[0]
    facial = table(loaded[FACIAL_TABLES[0]])[0]
    skins = [row for row in table(loaded[SECTION_TABLES[0]])[0] if row[3] == 0 and row[SECTION_VARIATION] == 0]
    return {(sex, kind): sorted({row[variation] for row in rows if row[race] == TWINS_RACE and row[sex_field] == sex})
            for sex in (0, 1)
            for kind, rows, race, sex_field, variation in ((BARBER_HAIR, hair, 1, 2, 3), (BARBER_FACIAL, facial, 0, 1, 2),
                                                           (BARBER_SKIN, skins, 1, 2, SECTION_COLOR))}


def with_twin_barber(dbc, variations):
    rows, fields, size, texts = table(dbc)
    if fields != BARBER_FIELDS:
        raise SystemExit(f"{BARBER} has {fields} fields, expected {BARBER_FIELDS}")
    ours = {barber_id(sex, kind, variation) for (sex, kind), found in variations.items() for variation in found}
    if any(row[0] in ours and row[37] != TWINS_RACE for row in rows):
        raise SystemExit(f"{BARBER} already uses ids {BARBER_FIRST_ID}-{BARBER_FIRST_ID + 2 * BARBER_PER_SEX - 1}")
    rows = [row for row in rows if row[0] not in ours]
    masks = rows[0][18], rows[0][35]
    for (sex, kind), found in sorted(variations.items()):
        for variation in found:
            if variation >= len(BARBER_IDS[kind]):
                raise SystemExit(f"Twins style {variation} does not fit the barber id range")
            row = [0] * fields
            row[0], row[1] = barber_id(sex, kind, variation), kind
            row[2] = text(texts, f"Style {variation + 1}")
            row[18], row[35] = masks
            row[36] = struct.unpack("<I", struct.pack("<f", BARBER_COSTS[kind]))[0]
            row[37], row[38], row[39] = TWINS_RACE, sex, variation
            rows.append(row)
    return packed(rows, fields, size, texts)


def table_changes(loaded):
    changes = {CHR_RACES: with_race_row}
    if loaded.get(BARBER) is not None:
        variations = twin_variations(loaded)
        changes[BARBER] = lambda dbc: with_twin_barber(dbc, variations)
    kt_display = display_of_race(loaded[CHR_RACES], KUL_TIRAN_RACE)
    _, kt_model = model_path_of(loaded[DISPLAY_INFO], loaded[MODEL_DATA], kt_display)
    display_row = next(row for row in table(loaded[DISPLAY_INFO])[0] if row[0] == kt_display)
    model_row = next(row for row in table(loaded[MODEL_DATA])[0] if row[0] == kt_model)
    changes[MODEL_DATA] = lambda dbc: with_cloned(dbc, kt_model, MODEL, new_model_row, model_row)
    changes[DISPLAY_INFO] = lambda dbc: with_cloned(dbc, kt_display, DISPLAY, new_display_row, display_row)
    for names, fields in ((SECTION_TABLES, (1, 2, 3)), (HAIR_TABLES, (1, 2, None)), (FACIAL_TABLES, (0, 1, None))):
        for name in names:
            if loaded[name] is not None:
                changes[name] = lambda dbc, fields=fields: with_look_rows(dbc, *fields)[0]
    return changes


def up_to_merged(data):
    merged = patches.patch_order(Path(patches.MERGED))
    return [path for path in patches.ordered_archives(data)
            if path.parent.name.lower() in patches.LOCALES or patches.patch_order(path) <= merged]


def later_archives(data):
    merged = patches.patch_order(Path(patches.MERGED))
    return [path for path in patches.ordered_archives(data)
            if path.parent == data and path.name.lower() != patches.MERGED.lower()
            and patches.patch_order(path) > merged]


def carry_forward(data, changes, backup_folder):
    for path in later_archives(data):
        archive = patches.Archive(str(path))
        try:
            carried = {name: change(table_bytes) for name, change in changes.items()
                       if (table_bytes := archive.extract(name)) is not None}
        finally:
            archive.close()
        if not carried:
            continue
        print(f"{path.name} loads after {patches.MERGED} and has its own {', '.join(sorted(carried))}: "
              "adding our rows there too", flush=True)
        patches.require_writable([path])
        backup = backup_folder / (path.name + ".before-kultirantwin")
        if not backup.exists():
            shutil.copy2(path, backup)
        addition = path.with_name(path.name + ".adding")
        patches.write_archive(addition, patches.listed(carried))
        try:
            patches.write_archive(path, patches.merge([(path, False), (addition, False)], set()))
        finally:
            addition.unlink(missing_ok=True)


def client(data, backup_folder=None):
    backup_folder = backup_folder or data
    patches.require_writable([data / patches.MERGED])
    archives = up_to_merged(data)
    found = patches.Client(archives)
    loaded = {}
    for name in (CHR_RACES, MODEL_DATA, DISPLAY_INFO, BARBER) + SECTION_TABLES + HAIR_TABLES + FACIAL_TABLES:
        loaded[name], _ = found.newest(name, archives)
    for name in (CHR_RACES, MODEL_DATA, DISPLAY_INFO, SECTION_TABLES[0], HAIR_TABLES[0], FACIAL_TABLES[0]):
        if loaded[name] is None:
            raise SystemExit(f"no archive in Data has {name}")
    kt_path, _ = model_path_of(loaded[DISPLAY_INFO], loaded[MODEL_DATA],
                               display_of_race(loaded[CHR_RACES], KUL_TIRAN_RACE))
    twin_path, _ = model_path_of(loaded[DISPLAY_INFO], loaded[MODEL_DATA],
                                 display_of_race(loaded[CHR_RACES], TWINS_RACE))
    models = {}
    for path in (kt_path, twin_path):
        model, source = found.newest(path, archives)
        skin, _ = found.newest(patches.skin_name(path), archives)
        if model is None or skin is None:
            raise SystemExit(f"no archive in Data has {path} and its skin")
        print(f"reading {path} from {source.name}", flush=True)
        models[path] = (model, skin)
    print(f"carrying the Thin Twins' hair and beards onto {MODEL_PATH}", flush=True)
    m2, skin, carried_geosets, bones = carried_model(*models[kt_path], *models[twin_path])
    print(f"geosets {carried_geosets}, bones {bones}", flush=True)
    changes = table_changes(loaded)
    additions = {MODEL_PATH: m2, patches.skin_name(MODEL_PATH): skin}
    for name, change in changes.items():
        additions[name] = change(loaded[name])
        print(f"{name}: rows for race {RACE}, display {DISPLAY} and model {MODEL} added"
              if name != BARBER else f"{name}: barber styles for the Twins (race {TWINS_RACE}) added", flush=True)
    found.close()
    print(f"writing {patches.MERGED}", flush=True)
    patches.merge_into_merged(data, additions, backup_folder / (patches.MERGED + ".before-kultirantwin"))
    carry_forward(data, changes, backup_folder)
    print(f"done: race {RACE} ({RACE_NAME}), display {DISPLAY} and its model are in {patches.MERGED}", flush=True)


def server(folders):
    for folder in folders:
        races, models, displays = (folder / name for name in ("ChrRaces.dbc", "CreatureModelData.dbc",
                                                                 "CreatureDisplayInfo.dbc"))
        if not (races.exists() and models.exists() and displays.exists()):
            continue
        kt_display = display_of_race(races.read_bytes(), KUL_TIRAN_RACE)
        _, kt_model = model_path_of(displays.read_bytes(), models.read_bytes(), kt_display)
        for path, source, clone, change in ((models, kt_model, MODEL, new_model_row),
                                            (displays, kt_display, DISPLAY, new_display_row)):
            backup = path.with_name(path.name + ".before-kultirantwin")
            if not backup.exists():
                backup.write_bytes(path.read_bytes())
            path.write_bytes(with_cloned(path.read_bytes(), source, clone, change))
            print(f"{path}: row {clone} made from row {source}", flush=True)


def main(arguments):
    if arguments and arguments[0] == "--server":
        server([Path(folder) for folder in arguments[1:]])
        return
    if arguments and arguments[0] == "--client":
        client(Path(arguments[1]), Path(arguments[2]) if len(arguments) > 2 else None)
        return
    kt_m2, kt_skin, twin_m2, twin_skin, out_m2, out_skin = arguments
    m2, skin, carried_geosets, bones = carried_model(*(Path(path).read_bytes()
                                                       for path in (kt_m2, kt_skin, twin_m2, twin_skin)))
    Path(out_m2).write_bytes(m2)
    Path(out_skin).write_bytes(skin)
    print(f"geosets {carried_geosets}, bones {bones}")


if __name__ == "__main__":
    main(sys.argv[1:])
