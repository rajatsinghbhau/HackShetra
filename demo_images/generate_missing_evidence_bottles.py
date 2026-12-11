"""Generate realistic bottle test images for Missing Evidence (YELLOW) scenarios."""

from generate_bottles import draw_bottle, out

MISSING_EVIDENCE_BOTTLES = [
    {
        "file": "bottle_14_missing_evidence_acephate.png",
        "bottle_color": "#F3F4F6",
        "cap_color": "#1D4ED8",
        "accent": "#1E40AF",
        "brand": "ASATAF 75",
        "chem": "Acephate 75% SP",
        "reg": "CIB&RC Insecticide MUP (30.09.2026)",
        "batch": "Batch: AC-2026-14 | Exp: 2028-09",
        "use": "Approved: Cotton, Rice, Safflower ONLY",
        "phi": "Test Tomato / Banana -> Missing Evidence",
        "band": "Blue",
    },
    {
        "file": "bottle_15_missing_evidence_mancozeb_nophi.png",
        "bottle_color": "#EEF2F6",
        "cap_color": "#1D4ED8",
        "accent": "#0369A1",
        "brand": "DITHANE M-45",
        "chem": "Mancozeb 75% WP",
        "reg": "CIB&RC Fungicide MUP (30.09.2026)",
        "batch": "Batch: MZ-2026-15 | Exp: 2028-06",
        "use": "Tomato (Early/Late Blight) • PHI Missing",
        "phi": "PHI: Not Specified (-) -> Blocks GREEN",
        "band": "Blue",
    },
]

if __name__ == "__main__":
    for item in MISSING_EVIDENCE_BOTTLES:
        draw_bottle(item)
    print("Generated missing-evidence test bottle images in:", out)
