"""Generate realistic test bottle images specifically for YELLOW / unverified scenarios."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

from generate_bottles import TOX_COLORS, draw_bottle, draw_fitted_text, f_body, f_brand, f_diamond, f_small, out

UNVERIFIED_BOTTLES = [
    {
        "file": "bottle_10_unverified_unknown_brand.png",
        "bottle_color": "#F3F4F6",
        "cap_color": "#D97706",
        "accent": "#92400E",
        "brand": "KISANSHIELD",
        "chem": "UnknownActive 25% XW",
        "reg": "UNLISTED / NO-CIR-RECORD",
        "batch": "Batch: UNV-2026-01 | Exp: 2028-03",
        "use": "Unlisted formulation — check verification",
        "phi": "Dosage & PHI unverified in DB",
        "band": "Yellow",
    },
    {
        "file": "bottle_11_unverified_formulation_mismatch.png",
        "bottle_color": "#EEF2F6",
        "cap_color": "#174D35",
        "accent": "#B45309",
        "brand": "CORAGEN PRO",
        "chem": "Chlorantraniliprole 12.5% XW",
        "reg": "MISMATCH-TEST-12.5XW",
        "batch": "Batch: MIS-2026-44 | Exp: 2027-11",
        "use": "Tomato (Fruit Borer) • Wrong % Form",
        "phi": "Must block GREEN due to mismatch",
        "band": "Green",
    },
    {
        "file": "bottle_12_unverified_missing_phi_wheat.png",
        "bottle_color": "#F5F5F4",
        "cap_color": "#1D4ED8",
        "accent": "#1E40AF",
        "brand": "BAYCOR 25",
        "chem": "Bitertanol 25% WP",
        "reg": "CIB&RC Fungicide MUP (30.09.2026)",
        "batch": "Batch: BT-2026-09 | Exp: 2028-01",
        "use": "Wheat (Karnal bunt) • PHI: - (Missing)",
        "phi": "Test Wheat Karnal bunt -> Missing PHI",
        "band": "Blue",
    },
]


def draw_blurry_damaged_bottle(filename: str) -> None:
    """Create a smudged, blurry, water-damaged partial label bottle image."""
    spec = {
        "file": filename,
        "bottle_color": "#E5E7EB",
        "cap_color": "#6B7280",
        "accent": "#4B5563",
        "brand": "AGRO ???",
        "chem": "Active Ingredient Illegible / Torn",
        "reg": "Smudged / Unreadable",
        "batch": "Batch: ??? | Exp: Faded",
        "use": "Partial water-damaged label",
        "phi": "Uncertainty stops approval",
        "band": "Yellow",
    }
    draw_bottle(spec)
    path = out / filename
    img = Image.open(path).convert("RGB")
    d = ImageDraw.Draw(img)
    # Add realistic stain / scuff smudges across label text
    d.ellipse([240, 345, 515, 455], fill="#D6D3D1")
    d.ellipse([265, 440, 480, 520], fill="#E7E5E4")
    draw_fitted_text(d, (230, 375), "LABEL TORN / FADED", 20, True, 280, "#6B7280")
    img = img.filter(ImageFilter.GaussianBlur(radius=2.2))
    img.save(path)


if __name__ == "__main__":
    for item in UNVERIFIED_BOTTLES:
        draw_bottle(item)
    draw_blurry_damaged_bottle("bottle_13_unverified_blurry_damaged.png")
    print("Generated 4 unverified test bottle images in:", out)
