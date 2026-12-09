#!/usr/bin/env python3
"""Deterministic geometric vector SVG + supersampled PNG/ICO brand asset generator for Karsa ERP."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
BRANDING_DIR = ROOT / "branding"
ADDONS_DIR = ROOT / "addons"

FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
FONT_SEMIBOLD = "/usr/share/fonts/truetype/noto/NotoSans-SemiBold.ttf"

NAVY = (15, 41, 66, 255)
TEAL = (13, 148, 136, 255)
BRIGHT_TEAL = (20, 184, 166, 255)
WHITE = (255, 255, 255, 255)
SLATE_LIGHT = (241, 245, 249, 255)
AMBER = (245, 158, 11, 255)

NAVY_HEX = "#0F2942"
TEAL_HEX = "#0D9488"
BRIGHT_TEAL_HEX = "#14B8A6"
WHITE_HEX = "#FFFFFF"

# Normalized geometric "K" polygons inside a [0, 1] x [0, 1] mark bounding box
PILLAR_POLY = [(0.24, 0.21), (0.37, 0.21), (0.37, 0.79), (0.24, 0.79)]
UPPER_WING_POLY = [(0.42, 0.50), (0.63, 0.21), (0.78, 0.21), (0.55, 0.52)]
LOWER_LEG_POLY = [(0.42, 0.52), (0.54, 0.45), (0.78, 0.79), (0.63, 0.79)]


def _scale_poly(poly, x0, y0, size, ss=1):
    return [((x0 + px * size) * ss, (y0 + py * size) * ss) for px, py in poly]


def _svg_poly(poly, x0, y0, size):
    return " ".join(f"{x0 + px * size:.2f},{y0 + py * size:.2f}" for px, py in poly)


def draw_mark_on_canvas(draw, x0, y0, size, ss=1, bg=NAVY):
    r = size * 0.22 * ss
    draw.rounded_rectangle(
        [x0 * ss, y0 * ss, (x0 + size) * ss, (y0 + size) * ss],
        radius=r,
        fill=bg,
    )
    draw.polygon(_scale_poly(PILLAR_POLY, x0, y0, size, ss), fill=WHITE)
    draw.polygon(_scale_poly(UPPER_WING_POLY, x0, y0, size, ss), fill=BRIGHT_TEAL)
    draw.polygon(_scale_poly(LOWER_LEG_POLY, x0, y0, size, ss), fill=WHITE)


def write_mark_svg(path, size=512):
    pad = 24
    box = size - 2 * pad
    rx = box * 0.22
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}" fill="none">
  <rect x="{pad}" y="{pad}" width="{box}" height="{box}" rx="{rx:.2f}" fill="{NAVY_HEX}"/>
  <polygon points="{_svg_poly(PILLAR_POLY, pad, pad, box)}" fill="{WHITE_HEX}"/>
  <polygon points="{_svg_poly(UPPER_WING_POLY, pad, pad, box)}" fill="{BRIGHT_TEAL_HEX}"/>
  <polygon points="{_svg_poly(LOWER_LEG_POLY, pad, pad, box)}" fill="{WHITE_HEX}"/>
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def write_horizontal_svg(path, dark_bg=False):
    w, h = 640, 160
    mark_x, mark_y, mark_s = 16, 20, 120
    rx = mark_s * 0.22
    text_color = WHITE_HEX if dark_bg else NAVY_HEX
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none">
  <rect x="{mark_x}" y="{mark_y}" width="{mark_s}" height="{mark_s}" rx="{rx:.2f}" fill="{NAVY_HEX}"/>
  <polygon points="{_svg_poly(PILLAR_POLY, mark_x, mark_y, mark_s)}" fill="{WHITE_HEX}"/>
  <polygon points="{_svg_poly(UPPER_WING_POLY, mark_x, mark_y, mark_s)}" fill="{BRIGHT_TEAL_HEX}"/>
  <polygon points="{_svg_poly(LOWER_LEG_POLY, mark_x, mark_y, mark_s)}" fill="{WHITE_HEX}"/>
  <text x="160" y="104" font-family="Noto Sans, Liberation Sans, sans-serif" font-weight="700" font-size="72" letter-spacing="2" fill="{text_color}">KARSA</text>
  <rect x="448" y="48" width="112" height="58" rx="12" fill="{TEAL_HEX}"/>
  <text x="504" y="88" text-anchor="middle" font-family="Noto Sans, Liberation Sans, sans-serif" font-weight="600" font-size="32" letter-spacing="3" fill="{WHITE_HEX}">ERP</text>
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def render_mark_png(path, size=512):
    ss = 4
    img = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = int(size * 0.047)
    draw_mark_on_canvas(draw, pad, pad, size - 2 * pad, ss=ss)
    out = img.resize((size, size), Image.Resampling.LANCZOS)
    out.save(path, format="PNG")
    return out


def render_horizontal_png(path, dark_bg=False):
    w, h = 640, 160
    ss = 4
    bg_color = (15, 23, 42, 255) if dark_bg else (0, 0, 0, 0)
    img = Image.new("RGBA", (w * ss, h * ss), bg_color)
    draw = ImageDraw.Draw(img)

    draw_mark_on_canvas(draw, 16, 20, 120, ss=ss)

    font_word = ImageFont.truetype(FONT_BOLD, 70 * ss)
    font_pill = ImageFont.truetype(FONT_SEMIBOLD, 30 * ss)

    text_color = WHITE if dark_bg else NAVY
    word_x = 160 * ss
    word_y = 38 * ss
    draw.text((word_x, word_y), "KARSA", font=font_word, fill=text_color)

    bbox = draw.textbbox((word_x, word_y), "KARSA", font=font_word)
    pill_x = bbox[2] + 24 * ss
    pill_h = 56 * ss
    pill_y = (bbox[1] + bbox[3] - pill_h) / 2
    pill_w = 108 * ss
    draw.rounded_rectangle(
        [pill_x, pill_y, pill_x + pill_w, pill_y + pill_h],
        radius=12 * ss,
        fill=TEAL,
    )
    pill_bbox = draw.textbbox((0, 0), "ERP", font=font_pill)
    pw = pill_bbox[2] - pill_bbox[0]
    ph = pill_bbox[3] - pill_bbox[1]
    draw.text(
        (pill_x + (pill_w - pw) / 2, pill_y + (pill_h - ph) / 2 - pill_bbox[1]),
        "ERP",
        font=font_pill,
        fill=WHITE,
    )

    out = img.resize((w, h), Image.Resampling.LANCZOS)
    out.save(path, format="PNG")


def render_module_icon_fmcg(path, size=256):
    ss = 4
    img = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = 12
    box = size - 2 * pad
    draw.rounded_rectangle(
        [pad * ss, pad * ss, (pad + box) * ss, (pad + box) * ss],
        radius=box * 0.22 * ss,
        fill=NAVY,
    )
    # Isometric supply cube in crisp vector geometry
    cx, cy = size * 0.5 * ss, size * 0.52 * ss
    r = size * 0.26 * ss
    top = [(cx, cy - r), (cx + r * 0.86, cy - r * 0.5), (cx, cy), (cx - r * 0.86, cy - r * 0.5)]
    left = [(cx - r * 0.86, cy - r * 0.5), (cx, cy), (cx, cy + r), (cx - r * 0.86, cy + r * 0.5)]
    right = [(cx, cy), (cx + r * 0.86, cy - r * 0.5), (cx + r * 0.86, cy + r * 0.5), (cx, cy + r)]
    draw.polygon(top, fill=BRIGHT_TEAL)
    draw.polygon(left, fill=WHITE)
    draw.polygon(right, fill=(203, 213, 225, 255))
    img.resize((size, size), Image.Resampling.LANCZOS).save(path, format="PNG")


def render_module_icon_connector(path, size=256):
    ss = 4
    img = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = 12
    box = size - 2 * pad
    draw.rounded_rectangle(
        [pad * ss, pad * ss, (pad + box) * ss, (pad + box) * ss],
        radius=box * 0.22 * ss,
        fill=TEAL,
    )
    # Two opposing geometric sync arrows + center hub node
    s = size * ss
    draw.line([(s * 0.28, s * 0.38), (s * 0.68, s * 0.38)], fill=WHITE, width=int(16 * ss))
    draw.polygon([(s * 0.65, s * 0.26), (s * 0.78, s * 0.38), (s * 0.65, s * 0.50)], fill=WHITE)
    draw.line([(s * 0.72, s * 0.62), (s * 0.32, s * 0.62)], fill=NAVY, width=int(16 * ss))
    draw.polygon([(s * 0.35, s * 0.50), (s * 0.22, s * 0.62), (s * 0.35, s * 0.74)], fill=NAVY)
    img.resize((size, size), Image.Resampling.LANCZOS).save(path, format="PNG")


def render_module_icon_dashboard(path, size=256):
    ss = 4
    img = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = 12
    box = size - 2 * pad
    draw.rounded_rectangle(
        [pad * ss, pad * ss, (pad + box) * ss, (pad + box) * ss],
        radius=box * 0.22 * ss,
        fill=NAVY,
    )
    # 3 crisp ascending bars + baseline
    s = size * ss
    bars = [
        (0.26, 0.56, 0.37, 0.74, WHITE),
        (0.44, 0.42, 0.55, 0.74, WHITE),
        (0.62, 0.26, 0.73, 0.74, BRIGHT_TEAL),
    ]
    for x1, y1, x2, y2, col in bars:
        draw.rounded_rectangle([s * x1, s * y1, s * x2, s * y2], radius=6 * ss, fill=col)
    img.resize((size, size), Image.Resampling.LANCZOS).save(path, format="PNG")


def main():
    BRANDING_DIR.mkdir(parents=True, exist_ok=True)

    write_mark_svg(BRANDING_DIR / "karsa-mark.svg")
    write_horizontal_svg(BRANDING_DIR / "karsa-logo-horizontal.svg", dark_bg=False)
    write_horizontal_svg(BRANDING_DIR / "karsa-logo-dark.svg", dark_bg=True)

    mark_img = render_mark_png(BRANDING_DIR / "karsa-mark.png", size=512)
    render_horizontal_png(BRANDING_DIR / "karsa-logo-horizontal.png", dark_bg=False)
    render_horizontal_png(BRANDING_DIR / "karsa-logo-dark.png", dark_bg=True)

    mark_img.save(
        BRANDING_DIR / "favicon.ico",
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48)],
    )

    # Copy assets into addon static directories
    branding_img_dir = ADDONS_DIR / "karsa_branding" / "static" / "img"
    branding_img_dir.mkdir(parents=True, exist_ok=True)
    (branding_img_dir / "logo.png").write_bytes((BRANDING_DIR / "karsa-logo-horizontal.png").read_bytes())
    (branding_img_dir / "mark.png").write_bytes((BRANDING_DIR / "karsa-mark.png").read_bytes())
    (branding_img_dir / "favicon.ico").write_bytes((BRANDING_DIR / "favicon.ico").read_bytes())

    # Generate 4 module icons
    for mod in [
        "karsa_branding",
        "karsa_fmcg_core",
        "karsa_omnichannel_connector",
        "karsa_executive_dashboard",
    ]:
        desc_dir = ADDONS_DIR / mod / "static" / "description"
        desc_dir.mkdir(parents=True, exist_ok=True)

    render_mark_png(ADDONS_DIR / "karsa_branding" / "static" / "description" / "icon.png", size=256)
    render_module_icon_fmcg(ADDONS_DIR / "karsa_fmcg_core" / "static" / "description" / "icon.png", size=256)
    render_module_icon_connector(ADDONS_DIR / "karsa_omnichannel_connector" / "static" / "description" / "icon.png", size=256)
    render_module_icon_dashboard(ADDONS_DIR / "karsa_executive_dashboard" / "static" / "description" / "icon.png", size=256)

    print("Brand assets generated cleanly.")


if __name__ == "__main__":
    main()
