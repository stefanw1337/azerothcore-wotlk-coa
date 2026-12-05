"""D3 item ground models (flippies) -> static WoW M2s for Loot Goblins piles.

Usage: build_flippies.py <wow-model-toolkit/scripts> <extracted D3 Base folder> <output folder> [--nopreview]"""
import json, math, shutil, subprocess, sys
from pathlib import Path
TK = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(TK))
import assets, m2_writer
from d3_assets import appearance, texture
from validate import validate
BASE = Path(sys.argv[2])
NOPREV = '--nopreview' in sys.argv
OUT = Path(sys.argv[3])
# name: (app, tex, target max extent in yards)
ITEMS = {
 'Amulet':   ('Amulet_norm_base_flippy.app', 'amulet_norm_base_flippy_diff.tex', 0.85),
 'Ring':     ('ring_norm_base_flippy.app', 'ring_norm_base_flippy_diff.tex', 0.7),
 'Belt':     ('Belt_norm_base_flippy.app', 'Belt_norm_base_01_diff.tex', 0.9),
 'Boots':    ('Boots_norm_base_flippy.app', 'Boots_norm_base_01_diff.tex', 0.95),
 'Bracers':  ('Bracers_norm_base_flippy.app', 'BracerFlippy_diff.tex', 0.85),
 'Chest':    ('chestArmor_norm_base_flippy.app', 'chestArmor_norm_base_01_diff.tex', 1.35),
 'Gloves':   ('Gloves_norm_base_flippy.app', 'Gloves_norm_base_01_diff.tex', 0.85),
 'Helm':     ('Helm_norm_base_flippy.app', 'Helm_norm_base_flippy_01_diff.tex', 0.85),
 'Pants':    ('pants_norm_base_flippy.app', 'pants_norm_base_01_diff.tex', 1.2),
 'Shoulders':('shoulderPads_norm_base_flippy.app', 'shoulderPads_norm_base_flippy_diff.tex', 0.85),
 'Shield':   ('Shield_norm_base_flippy_01.app', 'Shield_norm_base_01_diff.tex', 1.1),
}
IDENT = dict(translation=[0.0, 0.0, 0.0], rotation=[0.0, 0.0, 0.0, 1.0], scale=[1.0, 1.0, 1.0])

def build(name, app, tex, size):
    m = appearance(BASE / 'Appearance' / app)
    subs = [s for s in m['meshes'] if s['name'] != 'FX_EMIT']
    P = [v['position'] for s in subs for v in s['vertices']]
    mn = [min(p[i] for p in P) for i in range(3)]; mx = [max(p[i] for p in P) for i in range(3)]
    k = size / max(mx[0] - mn[0], mx[1] - mn[1])
    cx, cy = (mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2
    verts, tris = [], []
    for s in subs:
        base = len(verts)
        for v in s['vertices']:
            x, y, z = v['position']
            n = v['normal']; l = math.sqrt(sum(a * a for a in n)) or 1
            verts.append(dict(position=[(x - cx) * k, (y - cy) * k, (z - mn[2]) * k + 0.02], normal=[a / l for a in n],
                              uv=[min(1, max(0, v['uv'][0])), min(1, max(0, v['uv'][1]))],
                              weights=[255, 0, 0, 0], bones=[0, 0, 0, 0]))
        tris += [[a + base, b + base, c + base] for a, b, c in s['triangles']]
    Q = [v['position'] for v in verts]
    lo = [min(p[i] for p in Q) for i in range(3)]; hi = [max(p[i] for p in Q) for i in range(3)]
    r = max(math.sqrt(sum(a * a for a in p)) for p in Q)
    seqs = [dict(name=n, id=i, loop=lp, duration=1000, timestamps=[0, 1000], source_frames=[1, 2], movespeed=0,
                 tracks=[[IDENT, IDENT]], minimum=lo, maximum=hi, radius=r)
            for n, i, lp in [('Stand', 0, True), ('Death', 1, False), ('Dead', 6, True)]]
    scene = dict(format='wow-model-toolkit-scene-v1', source=app, fps=30.0, vertices=verts, triangles=tris,
                 bones=[dict(name='Root', parent=-1, pivot=[0.0, 0.0, 0.0])], sequences=seqs, collision=None)
    d = OUT / name; d.mkdir(parents=True)
    (d / 'scene.json').write_text(json.dumps(scene))
    texture(BASE / 'Textures' / tex).convert('RGBA').save(d / 'diffuse.png')
    model = f'D3Flippy{name}'
    mp = assets.member(f'Creature/LootGoblins/Flippies/{model}.m2')
    tp = assets.member(f'Creature/LootGoblins/Flippies/{model}.blp')
    stage = OUT / 'archive'
    assets.texture(d / 'diffuse.png', stage / tp, 'opaque')
    info = m2_writer.write(scene, stage / mp, tp, {'blend': 'opaque', 'two_sided': True})
    v = validate(stage / mp, scene)
    if not NOPREV:
        preview = [sys.executable, 'preview.py', '--', str(stage / mp), str(d / 'diffuse.png'), str(d / 'preview')]
        subprocess.run(preview, cwd=TK, check=True, capture_output=True)
    print(name, info['vertices'], info['triangles'], [round(a, 2) for a in hi], v['max_serialization_error'])

if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir(parents=True)
for n, (a, t, s) in ITEMS.items(): build(n, a, t, s)
