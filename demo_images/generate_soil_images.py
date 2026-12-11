"""Generate realistic bare-soil test images for Soil & Location Advisor testing."""

import random
from pathlib import Path
from PIL import Image, ImageDraw

out = Path(__file__).resolve().parent


def make_soil_photo(filename: str, base_rgb: tuple[int, int, int], style: str) -> None:
    rng = random.Random(filename)
    W, H = 640, 480
    img = Image.new("RGB", (W, H), base_rgb)
    d = ImageDraw.Draw(img)

    # Granular clods & soil texture speckle
    for _ in range(2800):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        r = rng.randint(1, 7)
        delta = rng.randint(-28, 24)
        col = tuple(max(0, min(255, c + delta)) for c in base_rgb)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    if style == "cracks":
        # Shrinkage cracks on dry black cotton soil
        for start_x in (90, 230, 390, 520):
            pts = [(start_x, 0)]
            cx = start_x
            for y in range(40, H + 20, 40):
                cx += rng.randint(-22, 22)
                pts.append((cx, y))
            d.line(pts, fill=(18, 16, 15), width=5)
    elif style == "waterlogged":
        # Standing muddy water puddles with subtle sky sheen
        d.ellipse([70, 120, 340, 290], fill=(92, 108, 118))
        d.ellipse([260, 210, 580, 410], fill=(84, 102, 114))
        d.arc([100, 145, 300, 250], start=190, end=330, fill=(210, 226, 236), width=3)
    else:
        # Red loam pebbles & dry furrows
        for _ in range(40):
            px, py = rng.randint(20, W - 20), rng.randint(20, H - 20)
            pr = rng.randint(4, 11)
            d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(176, 122, 92))

    img.save(out / filename)


if __name__ == "__main__":
    make_soil_photo("soil_1_red_loam.png", (148, 76, 48), "loam")
    make_soil_photo("soil_2_black_clay.png", (56, 52, 48), "cracks")
    make_soil_photo("soil_3_wet_waterlogged.png", (76, 68, 56), "waterlogged")
    print("Generated 3 soil test images in:", out)
