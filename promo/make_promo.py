from pathlib import Path
import itertools
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "promo-banner.png"
W, H = 2560, 1440

FONT_BOLD = r"C:\Windows\Fonts\Noto Sans SC Bold (TrueType).otf"
FONT_MED = r"C:\Windows\Fonts\Noto Sans SC Medium (TrueType).otf"
FONT_REG = r"C:\Windows\Fonts\Noto Sans SC (TrueType).otf"
FONT_BAHN = r"C:\Windows\Fonts\bahnschrift.ttf"
FONT_SEGOE_B = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_SEGOE = r"C:\Windows\Fonts\segoeui.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def mix(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(len(a)))


def tracked_width(text, fnt, tracking):
    return sum(fnt.getlength(ch) for ch in text) + max(0, len(text) - 1) * tracking


def draw_tracked(draw, x, baseline, text, fnt, fill, tracking=0.0):
    cur = x
    for ch in text:
        draw.text((cur, baseline), ch, font=fnt, fill=fill, anchor="ls")
        cur += fnt.getlength(ch) + tracking
    return cur


def draw_tracked_right_edge(draw, right_x, baseline, text, fnt, fill, tracking=0.0):
    width = tracked_width(text, fnt, tracking)
    return draw_tracked(draw, right_x - width, baseline, text, fnt, fill, tracking)


def draw_right_segments(draw, right_x, baseline, parts):
    total = sum(fnt.getlength(text) for text, fnt, _ in parts)
    cur = right_x - total
    for text, fnt, fill in parts:
        draw.text((cur, baseline), text, font=fnt, fill=fill, anchor="ls")
        cur += fnt.getlength(text)


def draw_gradient_text(layer, xy, text, fnt, top_rgb, bottom_rgb, anchor="ls"):
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.text(xy, text, font=fnt, fill=255, anchor=anchor)
    bbox = mask.getbbox()
    if not bbox:
        return
    y0, y1 = bbox[1], bbox[3]
    t = np.zeros((H,), dtype=np.float32)
    lo, hi = bbox[1], bbox[3]
    for y in range(max(0, lo), min(H, hi)):
        t[y] = (y - lo) / max(1, hi - lo - 1)
    top = np.array(top_rgb, dtype=np.float32)
    bottom = np.array(bottom_rgb, dtype=np.float32)
    rows = top[None, :] * (1 - t[:, None]) + bottom[None, :] * t[:, None]
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    arr[:, :, 0:3] = np.clip(rows[:, None, :], 0, 255).astype(np.uint8)
    arr[:, :, 3] = np.asarray(mask, dtype=np.uint8)
    layer.alpha_composite(Image.fromarray(arr, "RGBA"))


# ---------- Background ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
t = (yy / H)[..., None]
top_c = np.array([4, 8, 14], dtype=np.float32)
bot_c = np.array([9, 18, 29], dtype=np.float32)
arr = (top_c[None, None, :] * (1 - t) + bot_c[None, None, :] * t).astype(np.float32)
arr += (xx / W)[..., None] * np.array([4.0, 1.5, 0.0], dtype=np.float32)


def add_glow(arr, cx, cy, rx, ry, rgb, strength, power=2.0):
    """Screen-blend a soft elliptical light into a float RGB array."""
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    a = np.clip(1 - d, 0, 1) ** power * strength
    c = np.array(rgb, dtype=np.float32) / 255.0
    for k in range(3):
        ck = c[k]
        arr[..., k] = 255.0 - (255.0 - arr[..., k]) * (1 - ck * a)


add_glow(arr, 1990, 770, 930, 1050, (255, 105, 28), 0.42, 2.25)
add_glow(arr, 2410, 1280, 560, 380, (255, 145, 35), 0.25, 2.4)
add_glow(arr, 1560, 850, 570, 760, (255, 175, 80), 0.12, 2.2)
add_glow(arr, 640, 1330, 850, 360, (37, 190, 166), 0.085, 2.4)
add_glow(arr, 380, 80, 700, 360, (70, 95, 220), 0.05, 2.5)

# Vignette.
v = np.sqrt(((xx - W * 0.54) / (W * 0.78)) ** 2 + ((yy - H * 0.52) / (H * 0.82)) ** 2)
vig = np.clip((v - 0.55) / 0.82, 0, 1) * 0.38
arr *= (1 - vig[..., None])
arr = np.clip(arr, 0, 255).astype(np.uint8)
canvas = Image.fromarray(arr, "RGB").convert("RGBA")

# Faint technical dot grid.
grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(grid)
for gx in range(40, W, 64):
    for gy in range(40, H, 64):
        a = 26 if (gx > 1280 or gy < 260) else 14
        gd.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=(120, 160, 190, a))
canvas.alpha_composite(grid)

# Large dial / ring behind the hero, drawn at 2x for smoother curves.
SS = 2
ring = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
rd = ImageDraw.Draw(ring)
cx, cy = 1968, 786
for r, col, w in [
    (548, (255, 155, 68, 42), 1),
    (500, (80, 214, 193, 34), 1),
    (595, (255, 155, 68, 24), 1),
]:
    rd.ellipse(((cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS),
               outline=col, width=w * SS)
# Tick marks on the dial.
for i in range(72):
    ang = math.radians(i * 5)
    major = i % 6 == 0
    r1 = 548
    r2 = 584 if major else 567
    x1 = (cx + math.cos(ang) * r1) * SS
    y1 = (cy + math.sin(ang) * r1) * SS
    x2 = (cx + math.cos(ang) * r2) * SS
    y2 = (cy + math.sin(ang) * r2) * SS
    rd.line((x1, y1, x2, y2), fill=(255, 176, 95, 95 if major else 48), width=(3 if major else 2) * SS)
# Two bright arcs.
box = ((cx - 548) * SS, (cy - 548) * SS, (cx + 548) * SS, (cy + 548) * SS)
rd.arc(box, 204, 276, fill=(255, 143, 52, 170), width=4 * SS)
rd.arc(box, 24, 78, fill=(70, 224, 199, 120), width=3 * SS)
ring = ring.resize((W, H), Image.LANCZOS)
canvas.alpha_composite(ring)

# ---------- Abstract 3D mesh hero ----------
# A geodesic wire sphere: no third-party characters, just a clean modeling motif.
phi = (1.0 + math.sqrt(5.0)) / 2.0
base_verts = [
    (0, 1, phi), (1, phi, 0), (phi, 0, 1),
    (-1, phi, 0), (-phi, 0, 1), (0, 1, -phi),
    (0, -1, phi), (1, -phi, 0), (phi, 0, -1),
    (-1, -phi, 0), (-phi, 0, -1), (0, -1, -phi),
]
base_faces = []


def normalize3(p):
    n = math.sqrt(p[0] ** 2 + p[1] ** 2 + p[2] ** 2)
    return (p[0] / n, p[1] / n, p[2] / n)


def dot3(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


for i, j, k in itertools.combinations(range(len(base_verts)), 3):
    a = normalize3(base_verts[i])
    b = normalize3(base_verts[j])
    c = normalize3(base_verts[k])
    if dot3(a, b) > 0.2 and dot3(b, c) > 0.2 and dot3(c, a) > 0.2:
        base_faces.append((i, j, k))


verts = [normalize3(p) for p in base_verts]
faces = list(base_faces)
for _ in range(2):
    idx = {(round(v[0], 6), round(v[1], 6), round(v[2], 6)): i for i, v in enumerate(verts)}

    def midpoint(i, j):
        a, b = verts[i], verts[j]
        p = normalize3(((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, (a[2] + b[2]) * 0.5))

        key = (round(p[0], 6), round(p[1], 6), round(p[2], 6))
        if key not in idx:
            idx[key] = len(verts)
            verts.append(p)
        return idx[key]

    new_faces = []
    for a, b, c in faces:
        ab, bc, ca = midpoint(a, b), midpoint(b, c), midpoint(c, a)
        new_faces += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
    faces = new_faces

ang_x, ang_y, ang_z = math.radians(-12), math.radians(28), math.radians(8)
cxr, sxr = math.cos(ang_x), math.sin(ang_x)
cyr, syr = math.cos(ang_y), math.sin(ang_y)
czr, szr = math.cos(ang_z), math.sin(ang_z)


def rotate3(p):
    x, y, z = p
    y, z = y * cxr - z * sxr, y * sxr + z * cxr
    x, z = x * cyr + z * syr, -x * syr + z * cyr
    x, y = x * czr - y * szr, x * szr + y * czr
    return x, y, z


mesh_r = 300
rotated = [rotate3(p) for p in verts]
proj = [
    ((cx + p[0] * mesh_r) * SS, (cy - p[1] * mesh_r) * SS, p[2])
    for p in rotated
]
edges = set()
for a, b, c in faces:
    for i, j in ((a, b), (b, c), (c, a)):
        edges.add((i, j) if i < j else (j, i))

# Darken the inside of the orb so the mesh reads as a 3D object.
orb_dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
orb_inside = np.clip(1 - orb_dist / (mesh_r + 10), 0, 1)
orb_alpha = (orb_inside ** 0.72 * 132).astype(np.uint8)
orb = np.zeros((H, W, 4), dtype=np.uint8)
orb[:, :, 0:3] = (6, 12, 20)
orb[:, :, 3] = orb_alpha
canvas.alpha_composite(Image.fromarray(orb, "RGBA"))

mesh_layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
md = ImageDraw.Draw(mesh_layer)
for a, b in sorted(edges, key=lambda e: (proj[e[0]][2] + proj[e[1]][2]) * 0.5):
    z_avg = (proj[a][2] + proj[b][2]) * 0.5
    t = max(0.0, min(1.0, (z_avg + 1.0) * 0.5))
    col = mix((32, 150, 139), (255, 145, 45), t ** 1.15)
    if t > 0.82:
        col = mix(col, (255, 218, 152), (t - 0.82) / 0.18 * 0.55)
    alpha = int(36 + 198 * (t ** 1.75))
    width = 4 if t > 0.58 else 3
    md.line((proj[a][0], proj[a][1], proj[b][0], proj[b][1]),
            fill=col + (alpha,), width=width)
# Glowing nodes on the front hemisphere.
for (sx, sy, z) in proj:
    if z > 0.12:
        rr = (6.0 if z > 0.62 else 4.2) * SS
        aa = int(120 + 120 * min(1.0, z))
        md.ellipse((sx - rr, sy - rr, sx + rr, sy + rr),
                   fill=(255, 226, 178, aa))

mesh_1x = mesh_layer.resize((W, H), Image.LANCZOS)
mesh_glow = mesh_1x.filter(ImageFilter.GaussianBlur(13))
mesh_glow.putalpha(mesh_glow.getchannel("A").point(lambda p: int(p * 0.72)))
canvas.alpha_composite(mesh_glow)
canvas.alpha_composite(mesh_1x)

# Final subtle vignette over background + mesh (text is added later).
vign = np.clip((v - 0.7) / 0.7, 0, 1) * 0.22
black = Image.new("RGBA", (W, H), (0, 0, 0, 0))
black.putalpha(Image.fromarray((vign * 255).astype(np.uint8), "L"))
canvas.alpha_composite(black)


def add_glass_card(box, radius=22):
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((box[0] + 2, box[1] + 10, box[2] + 2, box[3] + 12),
                         radius=radius, fill=(0, 0, 0, 158))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    canvas.alpha_composite(shadow)
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle(box, radius=radius, fill=(10, 19, 29, 216),
                         outline=(67, 95, 121, 200), width=2)
    canvas.alpha_composite(card)


chat_box = (1468, 300, 1830, 398)
blend_box = (2110, 1146, 2472, 1244)
add_glass_card(chat_box)
add_glass_card(blend_box)

d = ImageDraw.Draw(canvas)
# Step 01 card: the brief.
d.rounded_rectangle((1492, 328, 1544, 370), radius=12, fill=(255, 132, 40))
d.text((1518, 349), "01", font=font(FONT_SEGOE_B, 22), fill=(12, 19, 26), anchor="mm")
d.text((1564, 349), "一句话需求", font=font(FONT_BOLD, 28), fill=(244, 248, 252), anchor="ls")
d.text((1564, 382), "在对话里描述你想要的模型", font=font(FONT_REG, 19), fill=(158, 175, 192), anchor="ls")

# Step 03 card: the Blender deliverable.
d.rounded_rectangle((2134, 1174, 2186, 1216), radius=12, fill=(255, 132, 40))
d.text((2160, 1195), "03", font=font(FONT_SEGOE_B, 22), fill=(12, 19, 26), anchor="mm")
d.text((2204, 1196), ".blend", font=font(FONT_SEGOE_B, 34), fill=(244, 248, 252), anchor="ls")
d.text((2204, 1228), "可编辑工程 · 贴图已打包", font=font(FONT_REG, 19), fill=(158, 175, 192), anchor="ls")

# Step 02 pill under the mesh.
d.rounded_rectangle((1828, 1112, 2088, 1160), radius=24, fill=(10, 19, 29),
                    outline=(116, 73, 40), width=2)
f_step = font(FONT_BAHN, 24)
s1, s2 = "02", "TRIPO 3D"
w1 = tracked_width(s1, f_step, 2.0)
w2 = tracked_width(s2, f_step, 2.0)
step_gap = 20
start_x = 1968 - (w1 + step_gap + w2) / 2
draw_tracked(d, start_x, 1145, s1, f_step, (255, 170, 88), 2.0)
draw_tracked(d, start_x + w1 + step_gap, 1145, s2, f_step, (224, 234, 244), 2.0)

# ---------- Top-left lockup ----------
ORANGE = (255, 122, 26)
AMBER = (255, 180, 84)
TEAL = (57, 224, 199)
WHITE = (244, 248, 252)
SOFT = (196, 209, 222)
MUTED = (148, 164, 181)
d.rounded_rectangle((140, 84, 146, 122), radius=3, fill=ORANGE)
f_kick = font(FONT_BAHN, 27)
x = 166
baseline = 112
x = draw_tracked(d, x, baseline, "DEEPSEEK HARNESS", f_kick, (218, 227, 237), 2.8)
x = draw_tracked(d, x + 8, baseline, "×", f_kick, (128, 145, 162), 2.8)
x = draw_tracked(d, x + 8, baseline, "TRIPO 3D", f_kick, AMBER, 2.8)
# PLUGIN + SKILL pill.
f_pill = font(FONT_BAHN, 20)
pill_text = "PLUGIN + SKILL"
pw = tracked_width(pill_text, f_pill, 2.0)
pill_x = x + 26
pill_box = (pill_x, 80, pill_x + pw + 34, 126)
d.rounded_rectangle(pill_box, radius=23, fill=(255, 132, 40))
draw_tracked(d, pill_x + 17, 112, pill_text, f_pill, (12, 19, 26), 2.0)

# ---------- Headline ----------
f_head = font(FONT_BOLD, 234)
head_base = 486
d.text((138, head_base), "对话即", font=f_head, fill=WHITE, anchor="ls")
x2 = 138 + f_head.getlength("对话即")
draw_gradient_text(canvas, (x2, head_base), "建模", f_head, (255, 199, 96), (255, 99, 0))
d = ImageDraw.Draw(canvas)

# ---------- Subheadline ----------
f_sub = font(FONT_MED, 59)
f_blend = font(FONT_BAHN, 72)
sub_base = 596
sub_x = 140
d.text((sub_x, sub_base), "一句需求，生成高模并交付 ", font=f_sub, fill=(233, 239, 246), anchor="ls")
blend_x = sub_x + f_sub.getlength("一句需求，生成高模并交付 ")
d.text((blend_x, sub_base), ".blend", font=f_blend, fill=(255, 150, 56), anchor="ls")

# ---------- Paragraph ----------
f_para = font(FONT_REG, 35)
para_base = 670
d.text((140, para_base), "把 Tripo 3D 接进 DeepSeek Harness，让建模师只负责创意。",
       font=f_para, fill=(175, 190, 205), anchor="ls")

# ---------- Toggle mock ----------
card = (140, 742, 512, 838)
# shadow
sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sdr = ImageDraw.Draw(sh)
sdr.rounded_rectangle(card, radius=48, fill=(0, 0, 0, 150))
sh = sh.filter(ImageFilter.GaussianBlur(20))
canvas.alpha_composite(sh)
d = ImageDraw.Draw(canvas)
d.rounded_rectangle(card, radius=48, fill=(12, 22, 33, 242), outline=(50, 70, 90, 235), width=2)
# Orange cube icon.
cube_c = (191, 790)
top = [(191, 767), (212, 779), (191, 791), (170, 779)]
left_face = [(170, 779), (191, 791), (191, 818), (170, 806)]
right_face = [(191, 791), (212, 779), (212, 806), (191, 818)]
d.polygon(top, fill=(255, 188, 92))
d.polygon(left_face, fill=(255, 118, 28))
d.polygon(right_face, fill=(206, 78, 8))
d.line([(170, 779), (191, 791), (212, 779)], fill=(255, 208, 130), width=2)
# Label + switch.
f_ui = font(FONT_SEGOE_B, 36)
d.text((232, 800), "Tripo 3D", font=f_ui, fill=(245, 249, 253), anchor="ls")
f_on = font(FONT_SEGOE_B, 24)
d.text((388, 799), "ON", font=f_on, fill=(118, 167, 255), anchor="ls")
sw_x0, sw_y0, sw_x1, sw_y1 = 434, 768, 490, 804
d.rounded_rectangle((sw_x0, sw_y0, sw_x1, sw_y1), radius=18, fill=(70, 130, 255))
d.ellipse((sw_x1 - 36, sw_y0 + 2, sw_x1 - 2, sw_y1 - 2), fill=(245, 249, 255))
# Callout to the right of the mock.
d.line((538, 764, 538, 820), fill=(210, 108, 46), width=3)
f_lab = font(FONT_MED, 32)
f_lab2 = font(FONT_REG, 25)
d.text((564, 790), "对话界面左上角 · 一键开启", font=f_lab, fill=(226, 234, 243), anchor="ls")
d.text((564, 831), "自动打开内置浏览器登录 Tripo", font=f_lab2, fill=(144, 161, 178), anchor="ls")

# ---------- Feature list ----------
f_tag = font(FONT_BOLD, 38)
f_desc = font(FONT_MED, 38)
features = [
    ("提示词", "AI 建模师视角生成英文 Prompt"),
    ("档位", "H3.0 / H3.1 自动取舍，优先质量"),
    ("交付", "生成后自动打包 .blend 与预览图"),
]
fy = 930
for tag, desc in features:
    d.rounded_rectangle((140, fy - 24, 148, fy - 8), radius=4, fill=(255, 138, 46))
    d.text((168, fy), tag, font=f_tag, fill=(255, 174, 86), anchor="ls")
    d.text((318, fy), desc, font=f_desc, fill=(211, 222, 234), anchor="ls")
    fy += 82

# Divider + small pipeline line.
d.line((140, 1150, 1300, 1150), fill=(49, 66, 84, 220), width=1)
f_mini = font(FONT_BAHN, 22)
xf = draw_tracked(d, 140, 1196, "FROM CHAT TO .BLEND", f_mini, (255, 154, 71), 3.4)
draw_tracked(d, xf + 12, 1196, "— AUTOMATICALLY", f_mini, (123, 143, 163), 3.4)

# ---------- Footer ----------
f_slug = font(FONT_BAHN, 32)
f_foot = font(FONT_MED, 25)
d.text((140, 1356), "dsh-tripo3d", font=f_slug, fill=(239, 245, 251), anchor="ls")
slug_w = f_slug.getlength("dsh-tripo3d")
d.ellipse((140 + slug_w + 18, 1345, 140 + slug_w + 26, 1353), fill=(255, 132, 38))
d.text((140 + slug_w + 42, 1356), "DeepSeek Harness 插件 + Tripo 3D 建模 Skill", font=f_foot,
       fill=(137, 155, 173), anchor="ls")

# ---------- Workflow caption (top right) ----------
right_x = 2462
draw_tracked_right_edge(d, right_x, 102, "SKILL WORKFLOW", font(FONT_BAHN, 24),
                        (255, 164, 82), 3.0)
f_flow = font(FONT_SEGOE_B, 46)
draw_right_segments(d, right_x, 170, [
    ("Tripo 3D ", f_flow, (245, 249, 253)),
    ("→ ", f_flow, (255, 128, 36)),
    (".blend", f_flow, (255, 186, 92)),
])
d.text((right_x, 212), "从一句话需求到可编辑工程", font=font(FONT_REG, 24),
       fill=(158, 175, 192), anchor="rs")
d.line((right_x - 460, 232, right_x, 232), fill=(150, 91, 48), width=1)

# Small accent bottom-right.
f_tiny = font(FONT_BAHN, 17)
draw_tracked_right_edge(d, right_x, 1409, "studio.tripo3d.com  →  blender", f_tiny,
                        (113, 132, 151), 2.0)

# ---------- Save ----------
OUT.parent.mkdir(parents=True, exist_ok=True)
rgb = canvas.convert("RGB")
rgb.save(OUT, "PNG", optimize=True)
print("PROMO_SAVED", OUT, rgb.size, OUT.stat().st_size)
