"""Generate bottle test images tailored to the 6 multi-crop leaf screenshots in demo_images/."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_bottles import draw_bottle  # noqa: E402

LEAF_MATCH_BOTTLES = [
    {
        "file": "bottle_7_dithane_m45_mancozeb.png",
        "bottle_color": "#F3F4F6",
        "cap_color": "#1D4ED8",
        "accent": "#1E40AF",
        "brand": "DITHANE M-45",
        "chem": "Mancozeb 75% WP",
        "reg": "CIR-DEMO-11890/1995",
        "batch": "Batch: DEMO-MZ-22 | Exp: 2028-08",
        "use": "Potato Late Blight 2 g/L • Tomato Early Blight",
        "phi": "Potato PHI: 7 days | Fungicide (Blue)",
        "band": "Blue",
    },
    {
        "file": "bottle_8_blitox_copper.png",
        "bottle_color": "#ECFEFF",
        "cap_color": "#0284C7",
        "accent": "#0369A1",
        "brand": "BLITOX 50",
        "chem": "Copper Oxychloride 50% WP",
        "reg": "CIR-SAMPLE-BLITOX-WP",
        "batch": "Batch: DEMO-CU-18 | Exp: 2028-11",
        "use": "Banana Sigatoka • Peach Curl • Downy Mildew",
        "phi": "Test Web Lookup / Admin Queue (Blue)",
        "band": "Blue",
    },
    {
        "file": "bottle_9_ridomil_gold.png",
        "bottle_color": "#FEFCE8",
        "cap_color": "#1D4ED8",
        "accent": "#1D4ED8",
        "brand": "RIDOMIL GOLD",
        "chem": "Metalaxyl-M 4% + Mancozeb 64% WP",
        "reg": "CIR-SAMPLE-RG-68WP",
        "batch": "Batch: DEMO-RG-09 | Exp: 2028-10",
        "use": "Cucurbit Downy Mildew • Potato Late Blight",
        "phi": "Test Multi-Crop Web Lookup (Blue)",
        "band": "Blue",
    },
]

if __name__ == "__main__":
    for item in LEAF_MATCH_BOTTLES:
        draw_bottle(item)
    print("Generated leaf-match bottles:", [b["file"] for b in LEAF_MATCH_BOTTLES])
