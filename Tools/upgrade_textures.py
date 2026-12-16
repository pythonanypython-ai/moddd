#!/usr/bin/env python3
"""Generate high-detail seamless PBR textures for MSC Part Expansion.
Run from anywhere: python upgrade_textures.py [optional output root].
All patterns are procedural and tile seamlessly.
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
TEX = os.path.join(ROOT, 'Assets', 'MSCPartExpansion', 'Textures')
os.makedirs(TEX, exist_ok=True)
S = 1024
SEED = 260121
rng = np.random.default_rng(SEED)


def noise(sigma, shape=(S, S)):
    a = rng.normal(0.0, 1.0, shape).astype(np.float32)
    a = gaussian_filter(a, sigma=sigma, mode='wrap')
    a /= (a.std() + 1e-6)
    return a


def multinoise():
    return 0.54*noise(1.0) + 0.30*noise(4.0) + 0.16*noise(15.0)


def periodic_scratches(count, min_len=8, max_len=100, intensity=18, vertical=False):
    out = np.zeros((S, S), np.float32)
    xs0 = rng.integers(0, S, size=count, dtype=np.int32)
    ys0 = rng.integers(0, S, size=count, dtype=np.int32)
    lens = rng.integers(min_len, max_len, size=count, dtype=np.int32)
    signs = rng.choice(np.array([-1.0, 1.0], dtype=np.float32), size=count)
    steps = np.arange(max_len, dtype=np.int32)[None, :]
    valid = steps < lens[:, None]
    if vertical:
        xs = np.broadcast_to(xs0[:, None], valid.shape)
        ys = (ys0[:, None] + steps) % S
    else:
        xs = (xs0[:, None] + steps) % S
        ys = (ys0[:, None] + rng.integers(-1, 2, size=valid.shape, dtype=np.int32)) % S
    vals = np.broadcast_to(signs[:, None] * intensity, valid.shape)
    np.add.at(out, (ys[valid], xs[valid]), vals[valid])
    return out


def periodic_dots(count, radius_min=1, radius_max=3, amount=20):
    impulses = np.zeros((S, S), np.float32)
    ys = rng.integers(0, S, size=count)
    xs = rng.integers(0, S, size=count)
    vals = rng.uniform(0.4, 1.0, size=count).astype(np.float32) * amount
    np.add.at(impulses, (ys, xs), vals)
    sigma = max(0.65, (radius_min + radius_max) / 3.2)
    return gaussian_filter(impulses, sigma=sigma, mode='wrap')


def rgb(base, variation):
    out = np.stack([base[i] + variation for i in range(3)], axis=2)
    return np.uint8(np.clip(out, 0, 255))


def draw_label(arr):
    im = Image.fromarray(arr, 'RGB')
    d = ImageDraw.Draw(im)
    def getfont(sz):
        for f in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf']:
            if os.path.exists(f): return ImageFont.truetype(f, sz)
        return ImageFont.load_default()
    # Compact motorsport equipment label with fine print and serial strip.
    d.rounded_rectangle((70, 90, 954, 928), radius=30, fill=(218,220,215), outline=(50,57,61), width=10)
    d.rounded_rectangle((88, 108, 936, 275), radius=18, fill=(24,29,33))
    d.text((128, 132), 'MSC  /  EXTENDED', font=getfont(68), fill=(237,239,231))
    d.text((130, 218), 'PERFORMANCE COMPONENTS', font=getfont(25), fill=(179,187,190))
    d.rectangle((112, 316, 910, 330), fill=(167,35,43))
    d.text((132, 382), 'ENGINEERED FOR THE FINNISH ROAD', font=getfont(28), fill=(40,48,53))
    d.text((132, 438), 'SERIES  /  01     •     OEM+ SPECIFICATION', font=getfont(21), fill=(78,86,89))
    d.rounded_rectangle((132, 520, 890, 680), radius=8, outline=(84,92,96), width=4)
    d.text((160, 548), 'WARNING  /  HOT SURFACE', font=getfont(27), fill=(122,28,30))
    d.text((160, 600), 'CHECK FASTENERS BEFORE OPERATION', font=getfont(19), fill=(58,65,68))
    # Serial bar-code-like marks.
    x = 138
    for i, w in enumerate([4,8,2,3,7,2,5,3,9,2,4,7,3,2,8,4,2,6,3,7,2,5,4,2,8,3,5,2,7,4,3,8]):
        d.rectangle((x, 744, x+w, 844), fill=(31,38,43)); x += w+7
    d.text((134, 866), 'MSC-EX  /  FINLAND  /  001', font=getfont(20), fill=(63,70,74))
    return np.asarray(im).copy()


def make_material(name, base, kind, metallic, roughness):
    n = multinoise()
    xx, yy = np.meshgrid(np.arange(S, dtype=np.float32), np.arange(S, dtype=np.float32))
    height = np.zeros((S,S), np.float32)
    var = np.zeros((S,S), np.float32)

    if kind == 'brushed_metal':
        # Directional machining lines, brushed satin finish and fine tool marks.
        bands = noise((0.55, 24.0)) * 3.2
        hair = periodic_scratches(2100, 10, 125, 8, vertical=False)
        var = n*3.1 + bands*3.6 + hair
        height = n*0.012 + bands*0.018 + hair*0.00055
        rough = roughness + noise(5)*0.035 + np.abs(noise(1))*0.018
    elif kind == 'cast_metal':
        pits = periodic_dots(5500, 1, 3, 5)
        var = n*6.2 - pits*0.7 + noise(19)*2.5
        height = n*0.055 - pits*0.004
        rough = roughness + noise(4)*0.055 + pits*0.001
    elif kind == 'rubber':
        grain = np.abs(noise(1.25))*8.0 + noise(5)*2.2
        # Fine, molded micro-dimple field (not a large repeating tread).
        dots = periodic_dots(12000, 1, 2, 1.6)
        var = n*2.7 + grain - dots*0.8
        height = grain*0.008 + noise(2)*0.018 - dots*0.002
        rough = roughness + noise(2)*0.035
    elif kind == 'powder_coat':
        orange_peel = noise((2.3,2.3))*2.4 + noise((8,8))*1.2
        chips = periodic_dots(360, 1, 2, 20)
        var = n*2.0 + orange_peel - chips*0.13
        height = orange_peel*0.005 - chips*0.001
        rough = roughness + noise(3)*0.03
    elif kind == 'plastic':
        micro = noise(0.9)*1.8 + noise(7)*1.6
        var = n*1.7 + micro
        height = micro*0.009
        rough = roughness + noise(5)*0.035
    elif kind == 'anodized':
        brushed = noise((0.6,16))*2.2
        var = n*3.2 + brushed*1.5 + periodic_scratches(650,8,55,5)
        height = n*0.016 + brushed*0.012
        rough = roughness + noise(4)*0.04
    elif kind == 'fabric':
        fibers = np.sin(xx*math.pi*0.38)*3.3 + np.sin(xx*math.pi*0.76)*1.2
        weave = np.sin(xx*math.pi*0.20)*np.sin(yy*math.pi*0.22)*2.6
        var = n*2.8 + fibers + weave
        height = (fibers+weave)*0.009 + n*0.008
        rough = roughness + noise(2)*0.025
    elif kind == 'carbon':
        # 2x2 diagonal twill carbon weave with a restrained clear-coat sheen.
        period=16.0
        u=(xx+yy)/period; v=(xx-yy)/period
        weave=(np.sin(u*math.pi)**8 + np.sin(v*math.pi)**8)*8.0
        twill=((np.floor(u)+np.floor(v))%4)/4.0
        var = weave + twill*4.0 + n*1.4
        height = weave*0.007 + n*0.005
        rough = roughness + noise(5)*0.02
    elif kind == 'label':
        var = n*0.8 + noise(18)*0.8
        height = noise(3)*0.002
        rough = roughness + noise(3)*0.02
    elif kind == 'dark':
        var = n*1.6 + noise(10)*1.1
        height = noise(2)*0.006
        rough = roughness + noise(5)*0.025
    else:
        var=n*2; height=n*.01; rough=roughness+noise(4)*.03

    # Patina and mild heat tint are kept subtle; this is a manufactured part, not a grunge prop.
    if name == 'copper':
        patina = np.clip(noise(38)*0.5 + noise(12)*0.3, -1.5, 1.5)
        var += patina*5
        height += patina*.003
    if name == 'brass':
        var += noise((1.0,18))*2.2 + noise(28)*1.3
    if name == 'steel':
        var += periodic_scratches(1700, 7, 85, 7)
        height += periodic_scratches(800, 8, 70, 1)*.0004
    if name == 'red_coat':
        var += periodic_scratches(420, 6, 40, 4)

    # Texture map is deliberately authored as an albedo, with lighting-free color.
    albedo = rgb(base, var)
    if name == 'label_white': albedo = draw_label(albedo)

    # Micro height converted to tangent-space normal map.
    gy, gx = np.gradient(height)
    # Restrained micro-normal intensity: machining detail should catch highlights,
    # not turn every metal surface into crumpled foil.
    sx = np.clip(gx * 3.5, -0.12, 0.12)
    sy = np.clip(gy * 3.5, -0.12, 0.12)
    nx = np.clip(128.0 - sx*127.0, 0, 255)
    ny = np.clip(128.0 - sy*127.0, 0, 255)
    nz = np.clip(255.0 - np.sqrt((nx-128)**2+(ny-128)**2)*0.20, 220, 255)
    normal = np.stack([nx,ny,nz],axis=2).astype(np.uint8)

    rough = np.clip(rough, 0.04, 0.98)
    # MetallicGloss map: R=metallic, A=smoothness for Unity Standard shader.
    metal = np.clip(metallic + noise(11)*0.008, 0, 1)
    mg = np.zeros((S,S,4), np.uint8)
    mg[:,:,0] = np.uint8(metal*255)
    mg[:,:,1] = np.uint8(metal*255)
    mg[:,:,2] = np.uint8(metal*255)
    mg[:,:,3] = np.uint8((1.0-rough)*255)
    rough_img = np.uint8(rough*255)
    height_img = np.uint8(np.clip((height-height.min())/(height.max()-height.min()+1e-6)*255,0,255))

    Image.fromarray(albedo, 'RGB').save(os.path.join(TEX,name+'.png'), optimize=False, compress_level=2)
    Image.fromarray(normal, 'RGB').save(os.path.join(TEX,name+'_normal.png'), optimize=False, compress_level=2)
    Image.fromarray(mg, 'RGBA').save(os.path.join(TEX,name+'_metallicgloss.png'), optimize=False, compress_level=2)
    Image.fromarray(rough_img, 'L').save(os.path.join(TEX,name+'_roughness.png'), optimize=False, compress_level=2)
    Image.fromarray(height_img, 'L').save(os.path.join(TEX,name+'_height.png'), optimize=False, compress_level=2)

MATERIALS = {
    'aluminum': ((166,174,180), 'brushed_metal', .96, .31),
    'cast_aluminum': ((119,130,137), 'cast_metal', .88, .53),
    'steel': ((91,101,108), 'brushed_metal', .96, .29),
    'black_rubber': ((25,28,30), 'rubber', .00, .88),
    'red_coat': ((151,22,29), 'powder_coat', .10, .25),
    'copper': ((171,94,57), 'brushed_metal', .92, .34),
    'black_plastic': ((29,33,36), 'plastic', .02, .76),
    'brass': ((185,145,67), 'anodized', .90, .28),
    'filter_media': ((100,18,27), 'fabric', .00, .91),
    'label_white': ((224,225,217), 'label', .00, .54),
    'carbon': ((22,26,30), 'carbon', .34, .19),
    'dark_slot': ((8,11,13), 'dark', .02, .82),
}

selected = set(sys.argv[2:])
for name, (base, kind, metallic, roughness) in MATERIALS.items():
    if selected and name not in selected:
        continue
    make_material(name, base, kind, metallic, roughness)

# PBR values for common importers. Existing files are preserved as part of this package.
mtl = os.path.join(ROOT, 'Assets', 'MSCPartExpansion', 'Parts', 'materials.mtl')
with open(mtl, 'w', encoding='utf-8') as f:
    for name, (base, kind, metallic, roughness) in MATERIALS.items():
        f.write(f'newmtl {name}\n')
        f.write('Ka 0.0 0.0 0.0\n')
        f.write('Kd %.4f %.4f %.4f\n' % tuple(c/255 for c in base))
        f.write('Ks 0.32 0.32 0.32\n')
        f.write('Ns %.1f\n' % (max(8.0, (1.0-roughness)*180.0)))
        f.write('d 1.0\nillum 2\n')
        f.write(f'Pm {metallic:.3f}\nPr {roughness:.3f}\n')
        f.write(f'map_Kd ../Textures/{name}.png\n')
        f.write(f'map_Bump ../Textures/{name}_normal.png\n')
        f.write(f'map_Pr ../Textures/{name}_roughness.png\n')
        f.write(f'map_Pm ../Textures/{name}_metallicgloss.png\n\n')

print(f'Generated {len(MATERIALS)} seamless PBR materials at {S}x{S} in {TEX}')
