"""Generate KrishiKavach 2.0 crop-leaf & QR-traceability bottle test images."""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

out = Path(__file__).resolve().parent
repo_root = out.parent


def get_font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/seguisb.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _make_qr_matrix(text: str) -> list[list[bool]]:
    js = (
        "const QR=require('./frontend/node_modules/qrcode');"
        "const m=QR.create(process.argv[1],{errorCorrectionLevel:'M'});"
        "const sz=m.modules.size; const rows=[];"
        "for(let r=0;r<sz;r++){const row=[];for(let c=0;c<sz;c++){row.push(Boolean(m.modules.get(r,c)));}rows.push(row);}"
        "console.log(JSON.stringify(rows));"
    )
    proc = subprocess.run(
        ["node", "-e", js, text],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout.strip())


def draw_leaf_chilli_cercospora() -> None:
    W, H = 720, 620
    img = Image.new("RGB", (W, H), "#C7D8B6")
    d = ImageDraw.Draw(img)
    # Soil / blurred garden background
    d.rectangle([0, 0, W, H], fill="#D9E4CC")
    # Chilli lanceolate leaf silhouette
    pts = [(120, 320), (220, 180), (410, 150), (610, 290), (420, 460), (210, 440)]
    d.polygon(pts, fill="#3D7A37", outline="#285424")
    # Midrib & veins
    d.line([(130, 315), (590, 292)], fill="#7CB369", width=5)
    for vx, vy, tx, ty in [(240, 305, 310, 200), (350, 300, 430, 195), (260, 315, 340, 415), (380, 305, 455, 405)]:
        d.line([(vx, vy), (tx, ty)], fill="#6EA65B", width=3)
    # Frog-eye Cercospora spots: yellow halo -> dark brown ring -> light grey center
    spots = [(290, 255, 22), (385, 225, 26), (455, 295, 20), (330, 365, 24), (490, 340, 18), (240, 340, 16)]
    for cx, cy, r in spots:
        d.ellipse([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6], fill="#D4C14A")
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#5C3317")
        inner = max(5, r // 2)
        d.ellipse([cx - inner, cy - inner, cx + inner, cy + inner], fill="#E5E7EB")

    d.rectangle([0, H - 56, W, H], fill="#174D35")
    d.text((22, H - 38), "KRISHIKAVACH 2.0 TEST LEAF • Chilli Cercospora Leaf Spot (Fungal)", font=get_font(17, True), fill="#FFFFFF")
    img.save(out / "leaf_1_chilli_cercospora.png")


def draw_leaf_tomato_early_blight() -> None:
    W, H = 720, 620
    img = Image.new("RGB", (W, H), "#D6E2C8")
    d = ImageDraw.Draw(img)
    # Compound tomato leaflet
    pts = [(110, 310), (230, 165), (430, 160), (595, 305), (435, 465), (225, 450)]
    d.polygon(pts, fill="#45823E", outline="#265022")
    d.line([(115, 310), (585, 305)], fill="#88BE74", width=5)
    # Concentric target-board Early Blight lesions
    lesions = [(310, 250, 34), (435, 340, 38), (245, 355, 28), (470, 235, 26)]
    for cx, cy, r in lesions:
        d.ellipse([cx - r - 8, cy - r - 8, cx + r + 8, cy + r + 8], fill="#EAB308")
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#451A03")
        d.ellipse([cx - int(r * 0.72), cy - int(r * 0.72), cx + int(r * 0.72), cy + int(r * 0.72)], outline="#78350F", width=3)
        d.ellipse([cx - int(r * 0.42), cy - int(r * 0.42), cx + int(r * 0.42), cy + int(r * 0.42)], outline="#92400E", width=3)

    d.rectangle([0, H - 56, W, H], fill="#174D35")
    d.text((22, H - 38), "KRISHIKAVACH 2.0 TEST LEAF • Tomato Early Blight (Concentric Rings)", font=get_font(17, True), fill="#FFFFFF")
    img.save(out / "leaf_2_tomato_early_blight.png")


def draw_tomato_fruit_borer() -> None:
    W, H = 720, 620
    img = Image.new("RGB", (W, H), "#DCE6D0")
    d = ImageDraw.Draw(img)
    # Tomato fruit body
    d.ellipse([190, 125, 530, 475], fill="#DC2626", outline="#991B1B", width=4)
    d.ellipse([235, 165, 310, 240], fill="#F87171")
    # Calyx star
    d.polygon([(360, 105), (385, 148), (435, 145), (382, 170), (360, 200), (338, 170), (285, 145), (335, 148)], fill="#15803D")
    # Circular borer entry hole & larval frass dots
    hx, hy = 405, 315
    d.ellipse([hx - 28, hy - 28, hx + 28, hy + 28], fill="#451A03", outline="#78350F", width=4)
    d.ellipse([hx - 14, hy - 14, hx + 14, hy + 14], fill="#1C1917")
    for dx, dy in [(-22, 34), (-8, 42), (10, 38), (24, 30), (0, 48)]:
        d.ellipse([hx + dx - 4, hy + dy - 4, hx + dx + 4, hy + dy + 4], fill="#713F12")

    d.rectangle([0, H - 56, W, H], fill="#174D35")
    d.text((22, H - 38), "KRISHIKAVACH 2.0 TEST FRUIT • Tomato Fruit Borer Entry Hole", font=get_font(17, True), fill="#FFFFFF")
    img.save(out / "leaf_3_tomato_fruit_borer.png")


def draw_unclear_blurry_leaf() -> None:
    W, H = 720, 620
    img = Image.new("RGB", (W, H), "#7F8C72")
    d = ImageDraw.Draw(img)
    d.polygon([(180, 340), (320, 210), (520, 260), (420, 430)], fill="#556B47")
    img = img.filter(ImageFilter.GaussianBlur(radius=14))
    d2 = ImageDraw.Draw(img)
    d2.rectangle([0, H - 56, W, H], fill="#92400E")
    d2.text((22, H - 38), "KRISHIKAVACH 2.0 TEST • Blurry / Low-Light Leaf (Uncertainty Gate)", font=get_font(16, True), fill="#FFFFFF")
    img.save(out / "leaf_4_unclear_blurry.png")


def draw_coragen_bottle_with_qr() -> None:
    qr_url = "https://demo-mfg.krishikavach.in/01/08901234560012/10/DEMO-B2026-11/21/KK-COR-2026-8841?exp=2028-07"
    qr_matrix = _make_qr_matrix(qr_url)

    W, H = 760, 820
    img = Image.new("RGB", (W, H), "#DDE6D5")
    d = ImageDraw.Draw(img)
    for y in range(H):
        if y < 610:
            t = y / 610
            d.line([(0, y), (W, y)], fill=(int(226 - 20 * t), int(238 - 14 * t), int(220 - 22 * t)))
        else:
            t = (y - 610) / (H - 610)
            d.line([(0, y), (W, y)], fill=(int(176 - 26 * t), int(142 - 22 * t), int(108 - 18 * t)))

    d.ellipse([195, 695, 565, 745], fill="#7B6249")
    bx1, by1, bx2, by2 = 190, 210, 570, 715
    d.rounded_rectangle([bx1, by1, bx2, by2], radius=48, fill="#F3F4F6", outline="#9CA3AF", width=3)
    d.polygon([(265, 212), (495, 212), (440, 150), (320, 150)], fill="#F3F4F6", outline="#9CA3AF")
    d.rectangle([315, 118, 445, 154], fill="#E5E7EB", outline="#9CA3AF", width=2)
    d.rounded_rectangle([302, 58, 458, 122], radius=14, fill="#174D35", outline="#111827", width=2)
    for rx in range(314, 450, 14):
        d.line([(rx, 64), (rx, 116)], fill="#FFFFFF", width=2)

    lx1, ly1, lx2, ly2 = 204, 268, 556, 650
    d.rounded_rectangle([lx1, ly1, lx2, ly2], radius=14, fill="#FFFFFF", outline="#174D35", width=3)
    d.rectangle([lx1 + 2, ly1 + 2, lx2 - 2, ly1 + 64], fill="#174D35")
    d.text((lx1 + 18, ly1 + 14), "CORAGEN", font=get_font(32, True), fill="#FFFFFF")
    d.text((lx2 - 102, ly1 + 22), "GS1 QR DEMO", font=get_font(12, True), fill="#D1FAE5")

    d.text((lx1 + 16, ly1 + 78), "Chlorantraniliprole 18.5% SC", font=get_font(18, True), fill="#111827")
    d.text((lx1 + 16, ly1 + 106), "Reg: CIR-DEMO-61204/2009", font=get_font(12, False), fill="#4B5563")
    d.text((lx1 + 16, ly1 + 126), "Batch: DEMO-B2026-11", font=get_font(13, True), fill="#1F2937")
    d.text((lx1 + 16, ly1 + 146), "Mfg: 2026-08 | Exp: 2028-07", font=get_font(12, False), fill="#4B5563")
    d.text((lx1 + 16, ly1 + 170), "UID: KK-COR-2026-8841", font=get_font(12, True), fill="#174D35")
    d.text((lx1 + 16, ly1 + 194), "Tomato (Fruit Borer) 0.3 ml/L", font=get_font(13, False), fill="#18221D")

    # Draw crisp real scannable QR code on bottom-right of bottle label
    sz = len(qr_matrix)
    cell = max(3, 128 // sz)
    qpx = lx2 - (sz * cell) - 18
    qpy = ly1 + 188
    d.rectangle([qpx - 6, qpy - 6, qpx + sz * cell + 6, qpy + sz * cell + 6], fill="#FFFFFF", outline="#D1D5DB", width=1)
    for r, row in enumerate(qr_matrix):
        for c, val in enumerate(row):
            if val:
                d.rectangle([qpx + c * cell, qpy + r * cell, qpx + (c + 1) * cell - 1, qpy + (r + 1) * cell - 1], fill="#111827")

    # Green toxicity diamond on bottom-left
    cx, cy = lx1 + 66, ly2 - 58
    d.polygon([(cx, cy - 28), (cx + 42, cy), (cx, cy + 28), (cx - 42, cy)], fill="#FFFFFF", outline="#111827", width=2)
    d.polygon([(cx, cy), (cx + 38, cy), (cx, cy + 25), (cx - 38, cy)], fill="#15803D")
    d.text((cx, cy - 10), "GREEN", font=get_font(10, True), fill="#111827", anchor="mm")
    d.text((lx1 + 16, ly2 - 22), "KRISHIKAVACH 2.0 QR TRACEABILITY TEST", font=get_font(11, False), fill="#6B7280")

    img.save(out / "bottle_6_coragen_with_qr.png")


if __name__ == "__main__":
    draw_leaf_chilli_cercospora()
    draw_leaf_tomato_early_blight()
    draw_tomato_fruit_borer()
    draw_unclear_blurry_leaf()
    draw_coragen_bottle_with_qr()
    print("Generated KrishiKavach 2.0 assets successfully.")
