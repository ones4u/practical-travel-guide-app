#!/usr/bin/env python3
"""
Generate the launcher icons and Play Store graphics for Practical Travel Guide.

Outputs:
  app/src/main/res/mipmap-*/ic_launcher.png, ic_launcher_round.png, ic_launcher_foreground.png
  store-assets/icon-512.png
  store-assets/feature-graphic-1024x500.png

Run from the project root:  python3 tools/make_assets.py
Requires Pillow (PIL).
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "app/src/main/res"
STORE = ROOT / "store-assets"
STORE.mkdir(exist_ok=True)
FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"

NAVY = (11, 34, 57)
NAVY_2 = (22, 69, 109)
BLUE = (29, 110, 140)
AMBER = (242, 165, 65)
WHITE = (255, 255, 255)

# Airplane silhouette, nose up, normalised to [-1, 1]
HALF = [
    (0.00, -1.00),
    (0.085, -0.86),
    (0.095, -0.38),
    (0.92, 0.02),
    (0.94, 0.15),
    (0.10, -0.14),
    (0.10, 0.42),
    (0.42, 0.74),
    (0.42, 0.86),
    (0.075, 0.72),
    (0.06, 0.95),
    (0.00, 1.00),
]
PLANE = HALF + [(-x, y) for x, y in reversed(HALF[1:-1])]


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def gradient_bg(size):
    img = Image.new("RGB", (size, size), NAVY)
    px = img.load()
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2.0 * size)
            if t < 0.55:
                c = lerp(NAVY, NAVY_2, t / 0.55)
            else:
                c = lerp(NAVY_2, BLUE, (t - 0.55) / 0.45 * 0.85)
            px[x, y] = c
    return img.convert("RGBA")


def draw_plane(layer, cx, cy, scale, angle_deg, fill=WHITE):
    pts = []
    for x, y in PLANE:
        pts.append((x * scale, y * scale))
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    rot = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]
    ImageDraw.Draw(layer).polygon(rot, fill=fill)


def draw_dashed_arc(draw, cx, cy, r, start_deg, end_deg, width, fill, dash_deg=5.0, gap_deg=4.0):
    d = start_deg
    while d < end_deg:
        a1 = math.radians(d)
        a2 = math.radians(min(d + dash_deg, end_deg))
        draw.arc([cx - r, cy - r, cx + r, cy + r], start=d, end=min(d + dash_deg, end_deg), fill=fill, width=width)
        d += dash_deg + gap_deg


def make_icon_canvas(size, with_bg=True):
    """Full icon artwork: gradient background + rings + dashed route + plane."""
    if with_bg:
        base = gradient_bg(size)
    else:
        base = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    # soft compass rings (right-bottom)
    rings = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rings)
    rcx, rcy = size * 0.80, size * 0.82
    for r, alpha, w in [(size * 0.46, 26, int(size * 0.030)), (size * 0.30, 34, int(size * 0.018))]:
        rd.ellipse([rcx - r, rcy - r, rcx + r, rcy + r], outline=(255, 255, 255, alpha), width=w)
    base = Image.alpha_composite(base, rings)

    # dashed route arc from lower-left to upper-right
    route = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    rdraw = ImageDraw.Draw(route)
    draw_dashed_arc(rdraw, size * 0.50, size * 0.92, size * 0.62, 228, 322, int(size * 0.022), AMBER + (235,), dash_deg=3.2, gap_deg=2.8)
    base = Image.alpha_composite(base, route)

    # origin dot (lower-left) and destination dot (upper-right)
    dots = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dots)
    ox, oy = size * 0.245, size * 0.765
    dx, dy = size * 0.815, size * 0.235
    dd.ellipse([ox - size * 0.036, oy - size * 0.036, ox + size * 0.036, oy + size * 0.036], fill=(255, 255, 255, 235))
    dd.ellipse([ox - size * 0.018, oy - size * 0.018, ox + size * 0.018, oy + size * 0.018], fill=NAVY_2 + (255,))
    dd.ellipse([dx - size * 0.062, dy - size * 0.062, dx + size * 0.062, dy + size * 0.062], fill=WHITE + (255,))
    dd.ellipse([dx - size * 0.044, dy - size * 0.044, dx + size * 0.044, dy + size * 0.044], fill=AMBER + (255,))
    base = Image.alpha_composite(base, dots)

    # airplane with soft shadow
    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw_plane(shadow, size * 0.505, size * 0.525, size * 0.40, 38, fill=(0, 0, 0, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(size * 0.028))
    base = Image.alpha_composite(base, shadow)

    plane = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw_plane(plane, size * 0.50, size * 0.51, size * 0.40, 38, fill=WHITE + (255,))
    base = Image.alpha_composite(base, plane)
    return base


def rounded(icon, radius_ratio=0.22):
    size = icon.size[0]
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=int(size * radius_ratio), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(icon, (0, 0), mask)
    return out


def circle(icon):
    size = icon.size[0]
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 1, size - 1], fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(icon, (0, 0), mask)
    return out


def make_foreground(size):
    """Adaptive-icon foreground: transparent canvas, artwork inside the 66/108 safe zone."""
    inner = make_icon_canvas(size, with_bg=False)
    # artwork was drawn for a full-size canvas; shrink to ~62% so it fits the safe zone
    small = inner.resize((int(size * 0.62), int(size * 0.62)), Image.LANCZOS)
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    off = (size - small.size[0]) // 2
    layer.paste(small, (off, off), small)
    return layer


def make_feature_graphic():
    W, H = 1024, 500
    img = gradient_bg(max(W, H)).resize((W, H)).convert("RGBA")
    # right-side glow
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W * 0.58, -H * 0.35, W * 1.15, H * 1.35], fill=(29, 110, 140, 110))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    img = Image.alpha_composite(img, glow)

    d = ImageDraw.Draw(img)
    # app icon motif top-left
    mark = make_icon_canvas(180)
    mark = rounded(mark, 0.24)
    img.alpha_composite(mark, (56, 44))

    # title
    f_title = ImageFont.truetype(FONT_BOLD, 58)
    f_sub = ImageFont.truetype(FONT_REG, 27)
    f_small = ImageFont.truetype(FONT_REG, 20)
    f_bold_small = ImageFont.truetype(FONT_BOLD, 20)
    d = ImageDraw.Draw(img)
    d.text((56, 248), "Practical Travel Guide", font=f_title, fill=WHITE)
    d.text((58, 318), "Korea · Japan · Thailand · Europe Rail", font=f_sub, fill=(255, 255, 255, 235))
    d.text((58, 428), "100% offline guides  ·  fare tables  ·  calculator  ·  checklist", font=f_small, fill=(255, 255, 255, 200))

    # phone card on the right showing the four country tabs
    px0, py0, px1, py1 = 742, 46, 968, 454
    d.rounded_rectangle([px0, py0, px1, py1], radius=34, fill=(8, 20, 34, 255))
    d.rounded_rectangle([px0 + 10, py0 + 10, px1 - 10, py1 - 10], radius=26, fill=(243, 241, 236, 255))
    d.rounded_rectangle([px0 + 10, py0 + 10, px1 - 10, py0 + 74], radius=26, fill=NAVY)
    d.rounded_rectangle([px0 + 10, py0 + 50, px1 - 10, py0 + 74], radius=0, fill=NAVY)
    f_phone = ImageFont.truetype(FONT_BOLD, 17)
    d.text((px0 + 28, py0 + 28), "Practical Travel", font=f_phone, fill=WHITE)
    rows = [
        ("KR", "Korea", (29, 78, 137)),
        ("JP", "Japan", (158, 43, 37)),
        ("TH", "Thailand", (15, 107, 92)),
        ("EU", "Europe Rail", (122, 34, 49)),
    ]
    y = py0 + 96
    for code, name, col in rows:
        d.rounded_rectangle([px0 + 24, y, px1 - 24, y + 68], radius=16, fill=WHITE)
        d.ellipse([px0 + 36, y + 16, px0 + 74, y + 54], fill=col)
        d.text((px0 + 46, y + 26), code, font=ImageFont.truetype(FONT_BOLD, 15), fill=WHITE)
        d.text((px0 + 86, y + 23), name, font=ImageFont.truetype(FONT_BOLD, 18), fill=(23, 35, 46))
        d.text((px0 + 86, y + 44), "guides · fares · tools", font=ImageFont.truetype(FONT_REG, 12), fill=(110, 120, 130))
        y += 78

    img.convert("RGB").save(STORE / "feature-graphic-1024x500.png", optimize=True)


def main():
    # Store 512 icon
    icon512 = make_icon_canvas(512).convert("RGB")
    icon512.save(STORE / "icon-512.png", optimize=True)

    # Legacy launcher icons (rounded square + round)
    densities = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    for name, px in densities.items():
        folder = RES / f"mipmap-{name}"
        folder.mkdir(parents=True, exist_ok=True)
        big = make_icon_canvas(px * 4)
        rounded(big).resize((px, px), Image.LANCZOS).save(folder / "ic_launcher.png", optimize=True)
        circle(big).resize((px, px), Image.LANCZOS).save(folder / "ic_launcher_round.png", optimize=True)

    # Adaptive icon foreground (108dp canvas)
    fg_sizes = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}
    for name, px in fg_sizes.items():
        folder = RES / f"mipmap-{name}"
        folder.mkdir(parents=True, exist_ok=True)
        make_foreground(px * 2).resize((px, px), Image.LANCZOS).save(
            folder / "ic_launcher_foreground.png", optimize=True
        )

    make_feature_graphic()
    print("icons + feature graphic generated")


if __name__ == "__main__":
    main()
