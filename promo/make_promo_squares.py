from pathlib import Path
import itertools
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "promo" / "assets"
OUT = ROOT / "docs"
S = 1440

FONT_BOLD = r"C:\Windows\Fonts\Noto Sans SC Bold (TrueType).otf"
FONT_MED = r"C:\Windows\Fonts\Noto Sans SC Medium (TrueType).otf"
FONT_REG = r"C:\Windows\Fonts\Noto Sans SC (TrueType).otf"
FONT_BAHN = r"C:\Windows\Fonts\bahnschrift.ttf"
FONT_SEGOE = r"C:\Windows\Fonts\segoeui.ttf"
FONT_SEGOE_B = r"C:\Windows\Fonts\segoeuib.ttf"

ORANGE = (255, 122, 26)
AMBER = (255, 180, 84)
WHITE = (244, 248, 252)
SOFT = (196, 209, 222)
MUTED = (148, 164, 181)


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
    return cur


def draw_centered_segments(canvas, center_x, baseline, parts):
    total = sum(fnt.getlength(text) for text, fnt, _ in parts)
    cur = center_x - total / 2
    draw = ImageDraw.Draw(canvas)
    for text, fnt, fill in parts:
        draw.text((cur, baseline), text, font=fnt, fill=fill, anchor="ls")
        cur += fnt.getlength(text)
    return draw


def draw_gradient_text(layer, xy, text, fnt, top_rgb, bottom_rgb, anchor="ls"):
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    md.text(xy, text, font=fnt, fill=255, anchor=anchor)
    bbox = mask.getbbox()
    if not bbox:
        return
    y0, y1 = bbox[1], bbox[3]
    t = np.zeros((S,), dtype=np.float32)
    for y in range(max(0, y0), min(S, y1)):
        t[y] = (y - y0) / max(1, y1 - y0 - 1)
    top = np.array(top_rgb, dtype=np.float32)
    bottom = np.array(bottom_rgb, dtype=np.float32)
    rows = top[None, :] * (1 - t[:, None]) + bottom[None, :] * t[:, None]
    arr = np.zeros((S, S, 4), dtype=np.uint8)
    arr[:, :, 0:3] = np.clip(rows[:, None, :], 0, 255).astype(np.uint8)
    arr[:, :, 3] = np.asarray(mask, dtype=np.uint8)
    layer.alpha_composite(Image.fromarray(arr, "RGBA"))


# ---------- Background ----------
YY, XX = np.mgrid[0:S, 0:S].astype(np.float32)


def add_glow(arr, cx, cy, rx, ry, rgb, strength, power=2.0):
    d = np.sqrt(((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2)
    a = np.clip(1 - d, 0, 1) ** power * strength
    c = np.array(rgb, dtype=np.float32) / 255.0
    for k in range(3):
        arr[..., k] = 255.0 - (255.0 - arr[..., k]) * (1 - c[k] * a)


def make_background(glows):
    t = (YY / S)[..., None]
    top_c = np.array([4, 8, 14], dtype=np.float32)
    bot_c = np.array([9, 18, 29], dtype=np.float32)
    arr = (top_c[None, None, :] * (1 - t) + bot_c[None, None, :] * t).astype(np.float32)
    arr += (XX / S)[..., None] * np.array([3.0, 1.0, 0.0], dtype=np.float32)
    for spec in glows:
        add_glow(arr, *spec)
    v = np.sqrt(((XX - S * 0.55) / (S * 0.80)) ** 2 + ((YY - S * 0.52) / (S * 0.84)) ** 2)
    vig = np.clip((v - 0.55) / 0.85, 0, 1) * 0.36
    arr *= (1 - vig[..., None])
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    canvas = Image.fromarray(arr, "RGB").convert("RGBA")
    grid = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for gy in range(36, S, 54):
        for gx in range(36, S, 54):
            a = 20 if (gx + gy) % 3 == 0 else 11
            gd.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=(120, 155, 185, a))
    canvas.alpha_composite(grid)
    return canvas


# ---------- Common chrome ----------
def draw_header(canvas, page):
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((90, 74, 96, 110), radius=3, fill=ORANGE)
    f = font(FONT_BAHN, 21)
    baseline = 100
    x = 112
    x = draw_tracked(d, x, baseline, "DEEPSEEK HARNESS", f, (218, 227, 237), 2.2)
    x = draw_tracked(d, x + 6, baseline, "×", f, (128, 145, 162), 2.2)
    x = draw_tracked(d, x + 6, baseline, "TRIPO 3D", f, AMBER, 2.2)
    f_pill = font(FONT_BAHN, 15)
    pill_text = "PLUGIN + SKILL"
    pw = tracked_width(pill_text, f_pill, 1.6)
    pill_x = x + 18
    d.rounded_rectangle((pill_x, 72, pill_x + pw + 26, 110), radius=19, fill=(255, 132, 40))
    draw_tracked(d, pill_x + 13, 99, pill_text, f_pill, (12, 19, 26), 1.6)
    # Series page number, top right.
    f_num = font(FONT_BAHN, 24)
    f_of = font(FONT_BAHN, 20)
    num = f"{page:02d}"
    tail = " / 04"
    total = f_num.getlength(num) + f_of.getlength(tail)
    start = 1350 - total
    d.text((start, 100), num, font=f_num, fill=AMBER, anchor="ls")
    d.text((start + f_num.getlength(num), 100), tail, font=f_of, fill=(131, 150, 168), anchor="ls")


def draw_footer(canvas):
    d = ImageDraw.Draw(canvas)
    d.line((90, 1322, 1350, 1322), fill=(42, 58, 76), width=1)
    f_slug = font(FONT_BAHN, 26)
    f_small = font(FONT_MED, 18)
    f_tiny = font(FONT_SEGOE, 15)
    d.text((90, 1372), "dsh-tripo3d", font=f_slug, fill=(239, 245, 251), anchor="ls")
    slug_w = f_slug.getlength("dsh-tripo3d")
    d.ellipse((90 + slug_w + 14, 1361, 90 + slug_w + 22, 1369), fill=ORANGE)
    d.text((90 + slug_w + 36, 1372), "DeepSeek Harness 插件 + Tripo 3D 建模 Skill",
           font=f_small, fill=(137, 155, 173), anchor="ls")
    tiny = "studio.tripo3d.com  →  blender"
    draw_tracked_right_edge(d, 1350, 1372, tiny, f_tiny, (112, 132, 150), 1.6)


def save_page(canvas, path, page):
    draw_header(canvas, page)
    draw_footer(canvas)
    OUT.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(path, "PNG", optimize=True)
    print("SAVED", path, Image.open(path).size, path.stat().st_size)


# ---------- Screenshot placement ----------
def paste_rounded(canvas, img, box, radius=22, border=(64, 92, 118), shadow=True, brightness=1.0, contrast=1.0):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    img = img.convert("RGBA").resize((w, h), Image.LANCZOS)
    if brightness != 1.0:
        img = ImageEnhance.Brightness(img).enhance(brightness)
    if contrast != 1.0:
        img = ImageEnhance.Contrast(img).enhance(contrast)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w, h), radius=radius, fill=255)
    if shadow:
        sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle((x0 + 2, y0 + 14, x1 + 2, y1 + 16), radius=radius, fill=(0, 0, 0, 170))
        sh = sh.filter(ImageFilter.GaussianBlur(24))
        canvas.alpha_composite(sh)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    layer.paste(img, (0, 0), mask)
    canvas.alpha_composite(layer, (x0, y0))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle(box, radius=radius, outline=border, width=2)


def glass_card(canvas, box, radius, fill=(10, 19, 29, 216), border=(67, 95, 121, 200),
               shadow=True, shadow_alpha=160, shadow_blur=20):
    if shadow:
        sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle((box[0] + 2, box[1] + 12, box[2] + 2, box[3] + 14),
                             radius=radius, fill=(0, 0, 0, shadow_alpha))
        sh = sh.filter(ImageFilter.GaussianBlur(shadow_blur))
        canvas.alpha_composite(sh)
    card = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle(box, radius=radius, fill=fill, outline=border, width=2)
    canvas.alpha_composite(card)


def chip_bar(canvas, box, labels, size=23):
    glass_card(canvas, box, radius=(box[3] - box[1]) // 2, fill=(9, 18, 28, 212),
               border=(58, 83, 106, 190), shadow_alpha=120, shadow_blur=18)
    d = ImageDraw.Draw(canvas)
    f = font(FONT_MED, size)
    inner_l, inner_r = box[0] + 44, box[2] - 44
    n = len(labels)
    cell = (inner_r - inner_l) / n
    cy = (box[1] + box[3]) // 2
    for i in range(n - 1):
        sx = inner_l + cell * (i + 1)
        d.line((sx, box[1] + 22, sx, box[3] - 22), fill=(52, 75, 97), width=1)
    for i, label in enumerate(labels):
        cx = inner_l + cell * (i + 0.5)
        w = f.getlength(label)
        dot_x = cx - w / 2 - 16
        d.ellipse((dot_x - 4, cy - 4, dot_x + 4, cy + 4), fill=ORANGE)
        d.text((cx + 5, cy), label, font=f, fill=(215, 226, 237), anchor="mm")


def draw_caption(canvas, text, baseline=410):
    d = ImageDraw.Draw(canvas)
    d.text((1350, baseline), text, font=font(FONT_REG, 18), fill=(126, 145, 164), anchor="rs")


# ---------- Cover: mesh sphere & ring ----------
def draw_ring(canvas, cx, cy, radius):
    ss = 2
    layer = Image.new("RGBA", (S * ss, S * ss), (0, 0, 0, 0))
    rd = ImageDraw.Draw(layer)
    for r, col, w in [(radius, (255, 155, 68, 55), 1), (radius - 25, (80, 214, 193, 44), 1)]:
        rd.ellipse(((cx - r) * ss, (cy - r) * ss, (cx + r) * ss, (cy + r) * ss),
                   outline=col, width=w * ss)
    for i in range(72):
        ang = math.radians(i * 5)
        major = i % 6 == 0
        r1 = radius
        r2 = radius + (17 if major else 8)
        rd.line(((cx + math.cos(ang) * r1) * ss, (cy + math.sin(ang) * r1) * ss,
                 (cx + math.cos(ang) * r2) * ss, (cy + math.sin(ang) * r2) * ss),
                fill=(255, 176, 95, 105 if major else 55), width=(3 if major else 2) * ss)
    box = ((cx - radius) * ss, (cy - radius) * ss, (cx + radius) * ss, (cy + radius) * ss)
    rd.arc(box, 204, 276, fill=(255, 143, 52, 175), width=4 * ss)
    rd.arc(box, 24, 78, fill=(70, 224, 199, 125), width=3 * ss)
    layer = layer.resize((S, S), Image.LANCZOS)
    canvas.alpha_composite(layer)


def draw_mesh_orb(canvas, cx, cy, radius):
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    base_verts = [
        (0, 1, phi), (1, phi, 0), (phi, 0, 1),
        (-1, phi, 0), (-phi, 0, 1), (0, 1, -phi),
        (0, -1, phi), (1, -phi, 0), (phi, 0, -1),
        (-1, -phi, 0), (-phi, 0, -1), (0, -1, -phi),
    ]

    def norm(p):
        n = math.sqrt(p[0] ** 2 + p[1] ** 2 + p[2] ** 2)
        return (p[0] / n, p[1] / n, p[2] / n)

    verts = [norm(p) for p in base_verts]

    def dot(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    faces = []
    for i, j, k in itertools.combinations(range(len(base_verts)), 3):
        a, b, c = verts[i], verts[j], verts[k]
        if dot(a, b) > 0.2 and dot(b, c) > 0.2 and dot(c, a) > 0.2:
            faces.append((i, j, k))
    for _ in range(2):
        idx = {(round(v[0], 6), round(v[1], 6), round(v[2], 6)): i for i, v in enumerate(verts)}

        def midpoint(i, j):
            a, b = verts[i], verts[j]
            p = norm(((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, (a[2] + b[2]) * 0.5))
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

    ax, ay, az = math.radians(-12), math.radians(28), math.radians(8)
    cax, sax = math.cos(ax), math.sin(ax)
    cay, say = math.cos(ay), math.sin(ay)
    caz, saz = math.cos(az), math.sin(az)

    def rot(p):
        x, y, z = p
        y, z = y * cax - z * sax, y * sax + z * cax
        x, z = x * cay + z * say, -x * say + z * cay
        x, y = x * caz - y * saz, x * saz + y * caz
        return x, y, z

    rotated = [rot(p) for p in verts]
    ss = 2
    proj = [((cx + p[0] * radius) * ss, (cy - p[1] * radius) * ss, p[2]) for p in rotated]
    edges = set()
    for a, b, c in faces:
        for i, j in ((a, b), (b, c), (c, a)):
            edges.add((i, j) if i < j else (j, i))

    # Dark translucent orb inside.
    dist = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2)
    inside = np.clip(1 - dist / (radius + 7), 0, 1)
    orb = np.zeros((S, S, 4), dtype=np.uint8)
    orb[:, :, 0:3] = (6, 12, 20)
    orb[:, :, 3] = (inside ** 0.72 * 126).astype(np.uint8)
    canvas.alpha_composite(Image.fromarray(orb, "RGBA"))

    mesh = Image.new("RGBA", (S * ss, S * ss), (0, 0, 0, 0))
    md = ImageDraw.Draw(mesh)
    for a, b in sorted(edges, key=lambda e: (proj[e[0]][2] + proj[e[1]][2]) * 0.5):
        z_avg = (proj[a][2] + proj[b][2]) * 0.5
        t = max(0.0, min(1.0, (z_avg + 1.0) * 0.5))
        col = mix((32, 150, 139), (255, 145, 45), t ** 1.15)
        if t > 0.82:
            col = mix(col, (255, 218, 152), (t - 0.82) / 0.18 * 0.5)
        alpha = int(48 + 202 * (t ** 1.6))
        width = 4 if t > 0.58 else 3
        md.line((proj[a][0], proj[a][1], proj[b][0], proj[b][1]),
                fill=col + (alpha,), width=width)
    for sx, sy, z in proj:
        if z > 0.12:
            rr = (6.5 if z > 0.62 else 4.6) * ss
            aa = int(125 + 120 * min(1.0, z))
            md.ellipse((sx - rr, sy - rr, sx + rr, sy + rr), fill=(255, 226, 178, aa))
    mesh_1x = mesh.resize((S, S), Image.LANCZOS)
    glow = mesh_1x.filter(ImageFilter.GaussianBlur(10))
    glow.putalpha(glow.getchannel("A").point(lambda p: int(p * 0.72)))
    canvas.alpha_composite(glow)
    canvas.alpha_composite(mesh_1x)


# ---------- Page 1: cover ----------
def build_cover():
    bg = make_background([
        (760, 820, 520, 520, (255, 132, 45), 0.30, 2.25),
        (1150, 160, 500, 400, (255, 145, 45), 0.13, 2.4),
        (220, 1360, 560, 300, (37, 190, 166), 0.065, 2.4),
    ])
    draw_ring(bg, 720, 830, 278)
    draw_mesh_orb(bg, 720, 830, 188)

    d = ImageDraw.Draw(bg)
    # Headline
    f_head = font(FONT_BOLD, 180)
    p1, p2 = "对话即", "建模"
    w1, w2 = f_head.getlength(p1), f_head.getlength(p2)
    hx = (S - (w1 + w2)) / 2
    d.text((hx, 326), p1, font=f_head, fill=WHITE, anchor="ls")
    draw_gradient_text(bg, (hx + w1, 326), p2, f_head, (255, 201, 98), (255, 99, 0))
    d = ImageDraw.Draw(bg)

    # Subheadline and tagline
    draw_centered_segments(bg, 720, 405, [
        ("一句需求，生成高模并交付 ", font(FONT_MED, 46), (232, 239, 246)),
        (".blend", font(FONT_BAHN, 52), (255, 155, 62)),
    ])
    d = ImageDraw.Draw(bg)
    d.text((720, 458), "把 Tripo 3D 接进 DeepSeek Harness，让建模师只负责创意。",
           font=font(FONT_REG, 23), fill=(168, 185, 201), anchor="ms")

    # Three-step flow bar.
    flow_box = (232, 1160, 1208, 1232)
    glass_card(bg, flow_box, radius=36, fill=(9, 18, 28, 215), border=(64, 91, 116, 195),
               shadow_alpha=140, shadow_blur=22)
    d = ImageDraw.Draw(bg)
    f_step = font(FONT_MED, 25)
    f_num = font(FONT_BAHN, 22)
    f_arrow = font(FONT_SEGOE, 22)
    f_end = font(FONT_BAHN, 30)
    parts = [
        ("01", f_num, (255, 170, 84)), ("  一句话需求", f_step, (223, 233, 243)),
        ("     →    ", f_arrow, (104, 126, 147)),
        ("02", f_num, (255, 170, 84)), ("  Tripo 3D", f_step, (223, 233, 243)),
        ("     →    ", f_arrow, (104, 126, 147)),
        ("03", f_num, (255, 170, 84)), ("  .blend", f_end, (255, 184, 91)),
    ]
    total = sum(fnt.getlength(text) for text, fnt, _ in parts)
    cur = 720 - total / 2
    for text, fnt, fill in parts:
        d.text((cur, 1208), text, font=fnt, fill=fill, anchor="ls")
        cur += fnt.getlength(text)
    save_page(bg, OUT / "promo-01-cover.png", 1)


# ---------- Page 2: DSH toggle ----------
def draw_big_toggle(canvas):
    box = (220, 650, 1220, 900)
    # Warm halo and card shadow.
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((260, 620, 1180, 930), fill=(255, 120, 32, 46))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    canvas.alpha_composite(glow)
    glass_card(canvas, box, radius=125, fill=(10, 20, 30, 240), border=(68, 96, 121, 225),
               shadow_alpha=200, shadow_blur=32)
    d = ImageDraw.Draw(canvas)
    # Cube icon.
    cxx, cyy, hw = 348, 775, 42
    top = [(cxx, cyy - hw), (cxx + hw, cyy - hw * 0.42), (cxx, cyy + hw * 0.16), (cxx - hw, cyy - hw * 0.42)]
    left = [(cxx - hw, cyy - hw * 0.42), (cxx, cyy + hw * 0.16), (cxx, cyy + hw * 1.0), (cxx - hw, cyy + hw * 0.42)]
    right = [(cxx, cyy + hw * 0.16), (cxx + hw, cyy - hw * 0.42), (cxx + hw, cyy + hw * 0.42), (cxx, cyy + hw * 1.0)]
    d.polygon(top, fill=(255, 190, 94))
    d.polygon(left, fill=(255, 118, 28))
    d.polygon(right, fill=(206, 78, 8))
    d.line([(cxx - hw, cyy - hw * 0.42), (cxx, cyy + hw * 0.16), (cxx + hw, cyy - hw * 0.42)],
           fill=(255, 212, 136), width=3)
    # Label and switch.
    f_title = font(FONT_SEGOE_B, 80)
    d.text((458, 807), "Tripo 3D", font=f_title, fill=(245, 249, 253), anchor="ls")
    d.text((823, 805), "ON", font=font(FONT_SEGOE_B, 46), fill=(118, 167, 255), anchor="ls")
    sw_box = (1030, 735, 1170, 815)
    d.rounded_rectangle(sw_box, radius=40, fill=(70, 130, 255))
    d.ellipse((1132, 738, 1166, 812), fill=(246, 250, 255))
    d.rounded_rectangle(sw_box, radius=40, outline=(124, 170, 255), width=2)


def build_dsh():
    bg = make_background([
        (1120, 170, 560, 380, (255, 132, 40), 0.23, 2.4),
        (160, 1300, 620, 300, (37, 190, 166), 0.07, 2.4),
    ])
    d = ImageDraw.Draw(bg)
    # Header title
    f_title = font(FONT_BOLD, 122)
    base = 330
    p1, p2 = "左上角，", "一键开启"
    w1 = f_title.getlength(p1)
    d.text((90, base), p1, font=f_title, fill=WHITE, anchor="ls")
    draw_gradient_text(bg, (90 + w1, base), p2, f_title, (255, 201, 98), (255, 99, 0))
    d = ImageDraw.Draw(bg)
    d.text((90, 398), "开启后，所有 3D 建模请求自动走 Tripo 3D。",
           font=font(FONT_REG, 27), fill=(170, 187, 203), anchor="ls")

    # Real DSH header screenshot.
    strip_img = Image.open(ASSETS / "dsh_header.png")
    sx, sy, sw = 100, 460, 1240
    sh = round(strip_img.height * sw / strip_img.width)
    paste_rounded(bg, strip_img, (sx, sy, sx + sw, sy + sh), radius=16, border=(65, 92, 118))
    draw_caption(bg, "实机截图 · DSH 对话界面", baseline=444)

    # Highlight the toggle in the real UI.
    fx, fy = sw / strip_img.width, sh / strip_img.height
    hbox = (sx + 300 * fx, sy + 17 * fy, sx + 451 * fx, sy + 60 * fy)
    hl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    hd.rounded_rectangle(hbox, radius=26, outline=(255, 148, 54, 190), width=5)
    hl = hl.filter(ImageFilter.GaussianBlur(7))
    bg.alpha_composite(hl)
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle(hbox, radius=26, outline=(255, 168, 76), width=3)

    # Dotted connector down to the enlarged toggle.
    for yy in (588, 604, 620, 636):
        d.ellipse((716, yy - 3, 724, yy + 3), fill=(225, 136, 64))

    draw_big_toggle(bg)

    # Feature bar and closing line.
    chip_bar(bg, (160, 980, 1280, 1052),
             ["状态持久化", "系统提示自动切换", "自动打开 Tripo 登录窗"])
    d = ImageDraw.Draw(bg)
    d.text((720, 1124), "ON / OFF 随时切换，无需重启 DSH",
           font=font(FONT_REG, 22), fill=(133, 152, 170), anchor="ms")
    save_page(bg, OUT / "promo-02-dsh.png", 2)


# ---------- Page 3: Tripo UI ----------
def build_tripo():
    bg = make_background([
        (1140, 180, 560, 400, (255, 132, 40), 0.22, 2.4),
        (170, 1290, 620, 300, (37, 190, 166), 0.07, 2.4),
    ])
    d = ImageDraw.Draw(bg)
    f_title = font(FONT_BOLD, 104)
    p1, p2 = "Tripo 3D", "，自动生成"
    w1 = f_title.getlength(p1)
    d.text((90, 300), p1, font=f_title, fill=(255, 179, 82), anchor="ls")
    d.text((90 + w1, 300), p2, font=f_title, fill=WHITE, anchor="ls")
    d.text((90, 365), "提示词、模型档位与积分核价，都由 Agent 自动完成。",
           font=font(FONT_REG, 27), fill=(170, 187, 203), anchor="ls")
    draw_caption(bg, "实机截图 · Tripo 3D 工作台", baseline=412)

    tripo = Image.open(ASSETS / "tripo_ui.png")
    box = (120, 430, 1320, 430 + round(1200 * tripo.height / tripo.width))
    paste_rounded(bg, tripo, box, radius=22, border=(63, 91, 116), brightness=1.02)
    save_page(bg, OUT / "promo-03-tripo.png", 3)


# ---------- Page 4: Raze Blender UI ----------
def build_blender():
    bg = make_background([
        (1140, 180, 560, 400, (255, 132, 40), 0.22, 2.4),
        (170, 1290, 620, 300, (37, 190, 166), 0.075, 2.4),
    ])
    d = ImageDraw.Draw(bg)
    f_cn = font(FONT_BOLD, 104)
    f_ext = font(FONT_SEGOE_B, 106)
    base = 310
    p1 = "自动打包，交付 "
    d.text((90, base), p1, font=f_cn, fill=WHITE, anchor="ls")
    d.text((90 + f_cn.getlength(p1), base), ".blend", font=f_ext, fill=(255, 184, 91), anchor="ls")
    d.text((90, 375), "贴图打包、场景整理、重新打开验证，全部自动完成。",
           font=font(FONT_REG, 27), fill=(170, 187, 203), anchor="ls")
    draw_caption(bg, "实机截图 · 雷兹高模 Blender 工程", baseline=420)

    blender = Image.open(ASSETS / "raze_blender_ui.png")
    box = (90, 438, 1350, 1110)
    paste_rounded(bg, blender, box, radius=22, border=(78, 97, 116),
                  brightness=1.10, contrast=1.04)

    chip_bar(bg, (180, 1160, 1260, 1232),
             ["贴图已打包", "独立资产集合", "重新打开验证"])
    d = ImageDraw.Draw(bg)
    d.text((720, 1282), "Blender 5.2 LTS · 打开工程即可继续制作",
           font=font(FONT_REG, 21), fill=(133, 152, 170), anchor="ms")
    save_page(bg, OUT / "promo-04-blender.png", 4)


def make_contact_sheet():
    paths = [OUT / f"promo-0{i}-{name}.png" for i, name in
             ((1, "cover"), (2, "dsh"), (3, "tripo"), (4, "blender"))]
    thumbs = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        im.thumbnail((720, 720), Image.LANCZOS)
        thumbs.append(im)
    sheet = Image.new("RGB", (1440, 1440), (8, 14, 22))
    for i, im in enumerate(thumbs):
        sheet.paste(im, ((i % 2) * 720, (i // 2) * 720))
    sheet.save(OUT / "promo-squares-overview.png", "PNG", optimize=True)
    print("SAVED", OUT / "promo-squares-overview.png")


if __name__ == "__main__":
    build_cover()
    build_dsh()
    build_tripo()
    build_blender()
    make_contact_sheet()
