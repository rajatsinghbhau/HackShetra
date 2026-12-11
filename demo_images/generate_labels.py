from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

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


f_brand = get_font(44, True)
f_chem = get_font(26, True)
f_body = get_font(21, False)
f_small = get_font(17, False)

TOX_COLORS = {
    "Green": ("#15803D", "SLIGHTLY TOXIC"),
    "Yellow": ("#D97706", "HIGHLY TOXIC"),
    "Blue": ("#1D4ED8", "MODERATELY TOXIC"),
    "Red": ("#B91C1C", "EXTREMELY TOXIC"),
}

LABELS = [
    {
        "file": "1_coragen_green_scenario_A_D.png",
        "brand": "CORAGEN",
        "chem": "Chlorantraniliprole 18.5% w/w SC",
        "formulation": "Formulation: 18.5% SC",
        "mfg": "Demo Agro Sciences Pvt Ltd",
        "reg": "Reg. No: CIR-DEMO-61204/2009-Chlorantraniliprole(SC)",
        "batch": "Batch: DEMO-B2026-11   Mfg: 2026-08   Exp: 2028-07",
        "band": "Green",
        "lines": [
            "Approved Demo Crops: Tomato (Fruit Borer), Chilli (Fruit Borer), Paddy (Stem Borer)",
            "Dosage: 0.3 ml/L water (Tomato/Chilli) | 150 ml/ha (Paddy)",
            "Pre-Harvest Interval (PHI): 3 days (Tomato/Chilli) | 14 days (Paddy)",
            "PPE: Long-sleeved shirt, nitrile gloves, protective mask",
            "First Aid: Wash skin with soap & water. Seek medical help if swallowed.",
        ],
    },
    {
        "file": "2_confidor_yellow_band.png",
        "brand": "CONFIDOR",
        "chem": "Imidacloprid 17.8% w/w SL",
        "formulation": "Formulation: 17.8% SL",
        "mfg": "Demo CropCare India",
        "reg": "Reg. No: CIR-DEMO-33418/2000-Imidacloprid(SL)",
        "batch": "Batch: DEMO-IM-04   Mfg: 2026-07   Exp: 2028-07",
        "band": "Yellow",
        "lines": [
            "Approved Demo Crops: Cotton (Aphids & Jassids), Chilli (Aphids & Jassids)",
            "Caution: Do NOT spray on Paddy during flowering (Bee hazard)",
            "Dosage: 0.4 ml/L water   |   PHI: 40 days",
            "PPE: Chemical gloves, goggles, mask, closed waterproof boots",
            "First Aid: Move to fresh air; wash eyes/skin immediately with clean water.",
        ],
    },
    {
        "file": "3_monocrotophos_red_prohibited_B.png",
        "brand": "MONOCIL (RESTRICTED)",
        "chem": "Monocrotophos 36% w/w SL",
        "formulation": "Formulation: 36% SL",
        "mfg": "Demo Chem Industries",
        "reg": "Reg. No: CIR-DEMO-00912/1982-Monocrotophos(SL)",
        "batch": "Batch: DEMO-MC-99   Mfg: 2026-05   Exp: 2027-04",
        "band": "Red",
        "lines": [
            "WARNING: PROHIBITED ON VEGETABLES IN INDIA (CIB&RC Gazette)",
            "WARNING: Formulation 36% SL phased out / discontinued (S.O. 4294(E))",
            "Toxicity: Organophosphate - Fatal if swallowed or absorbed through skin",
            "PPE: Full chemical apron, heavy nitrile gloves, cartridge respirator",
            "First Aid: MEDICAL EMERGENCY - Atropine / Pralidoxime under doctor care.",
        ],
    },
    {
        "file": "4_mancozeb_blue_missing_phi_E.png",
        "brand": "DITHANE M-45",
        "chem": "Mancozeb 75% w/w WP",
        "formulation": "Formulation: 75% WP",
        "mfg": "Demo Protect Chemicals",
        "reg": "Reg. No: CIR-DEMO-11890/1995-Mancozeb(WP)",
        "batch": "Batch: DEMO-MZ-22   Mfg: 2026-09   Exp: 2028-08",
        "band": "Blue",
        "lines": [
            "Demo Crops: Potato (Early & Late Blight - 2.0 g/L, PHI 7 days)",
            "Demo Crop: Tomato (Early Blight - 2.5 g/L, PHI not printed on bottle)",
            "PPE: Dust mask / N95 while mixing powder, rubber gloves, eyewear",
            "Precaution: Mix powder into smooth paste in shade; toxic to fish.",
            "First Aid: Rinse eyes and skin with clean water for 15 minutes.",
        ],
    },
    {
        "file": "6_cover_duplicate_resistance_guard.png",
        "brand": "COVER",
        "chem": "Chlorantraniliprole 18.5% w/w SC",
        "formulation": "Formulation: 18.5% SC",
        "mfg": "Demo Alternate Brand CropCare",
        "reg": "Reg. No: CIR-DEMO-61204/2009-Chlorantraniliprole(SC)",
        "batch": "Batch: DEMO-CV-09   Mfg: 2026-09   Exp: 2028-08",
        "band": "Green",
        "lines": [
            "Same Active Ingredient as Coragen (Tests Duplicate Active-Ingredient Guard)",
            "Test on Tomato -> Fruit Borer (already sprayed with Coragen 3 days ago!)",
            "Dosage: 0.3 ml/L water (Tomato/Chilli) | PHI: 3 days",
            "PPE: Long-sleeved shirt, nitrile gloves, protective mask",
            "First Aid: Wash skin with soap & water. Seek medical help if swallowed.",
        ],
    },
    {
        "file": "7_saaf_unverified_web_lookup.png",
        "brand": "SAAF",
        "chem": "Carbendazim 12% + Mancozeb 63% WP",
        "formulation": "Formulation: 12% + 63% WP",
        "mfg": "Demo Fungicide Formulators",
        "reg": "Reg. No: CIR-SAMPLE-SAAF-WP",
        "batch": "Batch: DEMO-SF-14   Mfg: 2026-08   Exp: 2028-07",
        "band": "Blue",
        "lines": [
            "NOT IN LOCAL DB (Tests YELLOW -> Official CIB&RC Web Lookup & Admin Queue)",
            "Systemic + Contact Fungicide label sample for Early Blight / Leaf Spot",
            "Read by Gemini Vision OCR -> Confirm Product -> Verify -> Search Web References",
            "PPE: Dust mask, protective gloves, full-sleeve clothing",
            "First Aid: Rinse eyes/skin with clean water; consult doctor if irritation persists.",
        ],
    },
    {
        "file": "8_actara_unverified_web_lookup.png",
        "brand": "ACTARA",
        "chem": "Thiamethoxam 25% WG",
        "formulation": "Formulation: 25% WG",
        "mfg": "Demo Crop Science India",
        "reg": "Reg. No: CIR-SAMPLE-ACTARA-WG",
        "batch": "Batch: DEMO-AC-21   Mfg: 2026-09   Exp: 2028-08",
        "band": "Blue",
        "lines": [
            "NOT IN LOCAL DB (Tests YELLOW -> Live Web Lookup -> Admin 1-Click Verify)",
            "Granular systemic insecticide sample for sucking pests (Aphids / Jassids)",
            "Pair with Live Spray-Weather Guard (Mandya / Bengaluru / Hubballi-Dharwad)",
            "PPE: Gloves, protective mask, goggles while dissolving granules",
            "First Aid: Move to fresh air; wash skin with soap and water.",
        ],
    },
]

for item in LABELS:
    img = Image.new("RGB", (960, 620), "#F8FAFC")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([24, 24, 936, 596], radius=24, fill="#FFFFFF", outline="#14532D", width=5)
    d.rounded_rectangle([24, 24, 936, 130], radius=24, fill="#14532D")
    d.rectangle([24, 95, 936, 130], fill="#14532D")
    d.text((52, 42), item["brand"], font=f_brand, fill="#FFFFFF")
    d.text((690, 56), "[DEMO TEST LABEL]", font=f_small, fill="#A7F3D0")

    d.text((52, 152), item["chem"], font=f_chem, fill="#111827")
    d.text((52, 190), item["formulation"] + "   |   " + item["mfg"], font=f_body, fill="#374151")
    d.text((52, 224), item["reg"], font=f_small, fill="#4B5563")
    d.text((52, 252), item["batch"], font=f_small, fill="#4B5563")

    d.line([(52, 286), (908, 286)], fill="#D1D5DB", width=2)

    y = 304
    for ln in item["lines"]:
        d.text((52, y), ln, font=f_small, fill="#1F2937")
        y += 34

    band = item["band"]
    hex_col, tox_label = TOX_COLORS[band]
    d.polygon([(810, 480), (900, 525), (810, 570), (720, 525)], fill="#FFFFFF", outline="#111827", width=3)
    d.polygon([(810, 525), (892, 525), (810, 566), (728, 525)], fill=hex_col)
    d.text((768, 494), band.upper(), font=f_small, fill="#111827")
    d.text((52, 535), f"Toxicity Band: {band} ({tox_label})", font=f_body, fill=hex_col)

    img.save(out / item["file"])

unk = Image.new("RGB", (960, 620), "#E5E7EB")
du = ImageDraw.Draw(unk)
du.rounded_rectangle([80, 60, 880, 560], radius=24, fill="#F3F4F6", outline="#9CA3AF", width=4)
du.text((140, 180), "AGRO SPRAY ???", font=f_brand, fill="#6B7280")
du.text((140, 260), "Concentrate ... % ...", font=f_chem, fill="#9CA3AF")
du.text((140, 320), "Label damaged / wet / unreadable", font=f_body, fill="#9CA3AF")
unk = unk.filter(ImageFilter.GaussianBlur(radius=5))
unk.save(out / "5_unknown_blurry_bottle_C.png")

print("Generated:", [p.name for p in sorted(out.glob("*.png"))])
