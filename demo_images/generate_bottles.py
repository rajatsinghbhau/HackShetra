"""Generate realistic pesticide bottle & pouch test images with crisp OCR-readable labels."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

out = Path(__file__).resolve().parent


def get_font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/seguisb.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


f_brand = get_font(34, True)
f_chem = get_font(19, True)
f_body = get_font(16, False)
f_small = get_font(13, False)
f_diamond = get_font(11, True)


def draw_fitted_text(
    d: ImageDraw.ImageDraw,
    pos: tuple[int, int],
    text: str,
    start_size: int,
    bold: bool,
    max_width: int,
    fill: str,
) -> None:
    size = start_size
    font = get_font(size, bold)
    while size > 11 and d.textlength(text, font=font) > max_width:
        size -= 1
        font = get_font(size, bold)
    d.text(pos, text, font=font, fill=fill)

TOX_COLORS = {
    "Green": "#15803D",
    "Yellow": "#D97706",
    "Blue": "#1D4ED8",
    "Red": "#B91C1C",
}

BOTTLES = [
    {
        "file": "bottle_1_coragen.png",
        "bottle_color": "#F3F4F6",
        "cap_color": "#174D35",
        "accent": "#174D35",
        "brand": "CORAGEN",
        "chem": "Chlorantraniliprole 18.5% SC",
        "reg": "CIR-DEMO-61204/2009",
        "batch": "Batch: DEMO-B2026-11 | Exp: 2028-07",
        "use": "Tomato (Fruit Borer) • 0.3 ml/L",
        "phi": "PHI: 3 days | Cap: 10 ml",
        "band": "Green",
    },
    {
        "file": "bottle_2_confidor.png",
        "bottle_color": "#E5E7EB",
        "cap_color": "#1D4ED8",
        "accent": "#1E3A8A",
        "brand": "CONFIDOR",
        "chem": "Imidacloprid 17.8% SL",
        "reg": "CIR-DEMO-33418/2000",
        "batch": "Batch: DEMO-IM-04 | Exp: 2028-07",
        "use": "Cotton (Aphids & Jassids) • 0.4 ml/L",
        "phi": "PHI: 40 days | Avoid bee flowering",
        "band": "Yellow",
    },
    {
        "file": "bottle_3_monocrotophos.png",
        "bottle_color": "#F5F5F4",
        "cap_color": "#B91C1C",
        "accent": "#991B1B",
        "brand": "MONOCIL",
        "chem": "Monocrotophos 36% SL",
        "reg": "CIR-DEMO-00912/1982",
        "batch": "Batch: DEMO-MC-99 | Exp: 2027-04",
        "use": "WARNING: PROHIBITED ON VEGETABLES",
        "phi": "Discontinued S.O. 4294(E)",
        "band": "Red",
    },
    {
        "file": "bottle_4_proclaim_ingested.png",
        "bottle_color": "#F9FAFB",
        "cap_color": "#0F766E",
        "accent": "#0F766E",
        "brand": "PROCLAIM",
        "chem": "Emamectin Benzoate 5% SG",
        "reg": "CIR-DEMO-SG-2026",
        "batch": "Batch: DEMO-EM-05 | Exp: 2028-09",
        "use": "Tomato & Chilli (Fruit Borer) • 0.4 g/L",
        "phi": "PHI: 3 days (Import via PDF)",
        "band": "Yellow",
    },
    {
        "file": "bottle_5_saaf_fungicide.png",
        "bottle_color": "#EFF6FF",
        "cap_color": "#1E40AF",
        "accent": "#1D4ED8",
        "brand": "SAAF",
        "chem": "Carbendazim 12% + Mancozeb 63% WP",
        "reg": "CIR-SAMPLE-SAAF-WP",
        "batch": "Batch: DEMO-SF-14 | Exp: 2028-07",
        "use": "Tomato Early Blight • Potato Late Blight",
        "phi": "Test Web Lookup / PDF Ingest",
        "band": "Blue",
    },
]


def draw_bottle(item: dict) -> None:
    W, H = 760, 820
    img = Image.new("RGB", (W, H), "#DDE6D5")
    d = ImageDraw.Draw(img)

    # Soft agricultural background gradient & wooden table surface
    for y in range(H):
        if y < 610:
            t = y / 610
            r = int(226 - 20 * t)
            g = int(238 - 14 * t)
            b = int(220 - 22 * t)
        else:
            t = (y - 610) / (H - 610)
            r = int(176 - 26 * t)
            g = int(142 - 22 * t)
            b = int(108 - 18 * t)
        d.line([(0, y), (W, y)], fill=(r, g, b))

    # Drop shadow under bottle
    d.ellipse([195, 695, 565, 745], fill="#7B6249")

    # Bottle body (cylindrical silhouette with shading)
    bx1, by1, bx2, by2 = 190, 210, 570, 715
    d.rounded_rectangle([bx1, by1, bx2, by2], radius=48, fill=item["bottle_color"], outline="#9CA3AF", width=3)
    # Left & right cylindrical shading strips
    d.rounded_rectangle([bx1 + 6, by1 + 20, bx1 + 36, by2 - 20], radius=16, fill="#D1D5DB")
    d.rounded_rectangle([bx2 - 40, by1 + 20, bx2 - 8, by2 - 20], radius=16, fill="#D1D5DB")
    # Specular highlight
    d.rounded_rectangle([bx1 + 52, by1 + 18, bx1 + 74, by2 - 18], radius=10, fill="#FFFFFF")

    # Bottle shoulder & neck
    d.polygon([(265, 212), (495, 212), (440, 150), (320, 150)], fill=item["bottle_color"], outline="#9CA3AF")
    d.rectangle([315, 118, 445, 154], fill="#E5E7EB", outline="#9CA3AF", width=2)

    # Ribbed screw cap
    d.rounded_rectangle([302, 58, 458, 122], radius=14, fill=item["cap_color"], outline="#111827", width=2)
    for rx in range(314, 450, 14):
        d.line([(rx, 64), (rx, 116)], fill="#FFFFFF", width=2)

    # Wrap-around crisp product label on the bottle body
    lx1, ly1, lx2, ly2 = 204, 268, 556, 650
    max_text_w = (lx2 - lx1) - 32
    d.rounded_rectangle([lx1, ly1, lx2, ly2], radius=14, fill="#FFFFFF", outline=item["accent"], width=3)
    d.rectangle([lx1 + 2, ly1 + 2, lx2 - 2, ly1 + 68], fill=item["accent"])

    d.text((lx1 + 18, ly1 + 14), item["brand"], font=f_brand, fill="#FFFFFF")
    d.text((lx2 - 72, ly1 + 24), "DEMO", font=f_small, fill="#D1FAE5")

    draw_fitted_text(d, (lx1 + 16, ly1 + 84), item["chem"], 19, True, max_text_w, "#111827")
    d.text((lx1 + 16, ly1 + 114), f"Reg: {item['reg']}", font=f_small, fill="#4B5563")
    d.text((lx1 + 16, ly1 + 136), item["batch"], font=f_small, fill="#4B5563")

    d.line([(lx1 + 14, ly1 + 164), (lx2 - 14, ly1 + 164)], fill="#D1D5DB", width=2)

    draw_fitted_text(d, (lx1 + 16, ly1 + 178), item["use"], 16, False, max_text_w, "#18221D")
    draw_fitted_text(d, (lx1 + 16, ly1 + 206), item["phi"], 16, False, max_text_w, "#174D35")

    # Official Toxicity Diamond at bottom of label
    band = item["band"]
    hex_col = TOX_COLORS[band]
    cx, cy = lx2 - 66, ly2 - 58
    d.polygon([(cx, cy - 32), (cx + 46, cy), (cx, cy + 32), (cx - 46, cy)], fill="#FFFFFF", outline="#111827", width=2)
    d.polygon([(cx, cy), (cx + 42, cy), (cx, cy + 29), (cx - 42, cy)], fill=hex_col)
    d.text((cx, cy - 11), band.upper(), font=f_diamond, fill="#111827", anchor="mm")
    d.text((lx1 + 16, ly2 - 56), f"Toxicity Band: {band}", font=f_body, fill=hex_col)

    d.text((lx1 + 16, ly2 - 26), "KRISHIKAVACH TEST BOTTLE", font=f_small, fill="#6B7280")

    img.save(out / item["file"])


if __name__ == "__main__":
    for b in BOTTLES:
        draw_bottle(b)
    print("Generated bottle images:", [b["file"] for b in BOTTLES])
