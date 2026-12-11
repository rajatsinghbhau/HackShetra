"""Clearly labelled demonstration reference records for KrishiKavach.

IMPORTANT:
All pre-loaded records are tagged [DEMO REFERENCE RECORD] and `is_demo = 1` for
hackathon demonstration and deterministic testing. In production deployment,
only CIB&RC-verified records imported by authorised agronomist administrators
should populate the live knowledge base.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from .database import get_db


DEMO_SOURCES = [
    {
        "id": "src-cibrc-demo-01",
        "publisher": "CIB&RC Label Reference [DEMO]",
        "document_title": "DEMO Reference: Chlorantraniliprole 18.5% w/w SC Approved Label Leaflet",
        "document_url": "https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides",
        "publication_date": "2026-08-15",
        "checked_at": "2026-12-01",
        "document_version": "DEMO-2026.1",
    },
    {
        "id": "src-cibrc-demo-02",
        "publisher": "CIB&RC Label & Bee Advisory [DEMO]",
        "document_title": "DEMO Reference: Imidacloprid 17.8% SL Major Uses & Pollinator Caution",
        "document_url": "https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides",
        "publication_date": "2026-07-10",
        "checked_at": "2026-12-01",
        "document_version": "DEMO-2026.1",
    },
    {
        "id": "src-cibrc-demo-03",
        "publisher": "Gazette of India / CIB&RC Restriction [DEMO]",
        "document_title": "DEMO Reference: Monocrotophos 36% SL Vegetable Prohibition Order",
        "document_url": "https://ppqs.gov.in/divisions/cib-rc/banned-restricted-pesticides",
        "publication_date": "2026-06-01",
        "checked_at": "2026-12-01",
        "document_version": "DEMO-2026.1",
    },
    {
        "id": "src-cibrc-demo-04",
        "publisher": "SAU / CIB&RC Fungicide Reference [DEMO]",
        "document_title": "DEMO Reference: Mancozeb 75% WP Crop Use Table (Tomato PHI Pending Verification)",
        "document_url": "https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides",
        "publication_date": "2026-09-20",
        "checked_at": "2026-12-01",
        "document_version": "DEMO-2026.1",
    },
]

DEMO_PRODUCTS = [
    {
        "id": "demo-prod-coragen",
        "product_name": "Chlorantraniliprole 18.5% SC",
        "brand_names": ["Coragen", "Cover", "Rynaxypyr Demo"],
        "formulation": "18.5% SC",
        "active_ingredients": ["Chlorantraniliprole"],
        "concentration": "18.5% w/w",
        "manufacturer": "Demo Agro Sciences Pvt Ltd",
        "registration_information": "CIR-DEMO-61204/2009-Chlorantraniliprole (SC)",
        "calibrated_cap_ml": 10.0,
        "source_id": "src-cibrc-demo-01",
        "verified_at": "2026-12-01",
        "record_status": "VERIFIED",
        "is_demo": 1,
    },
    {
        "id": "demo-prod-imidacloprid",
        "product_name": "Imidacloprid 17.8% SL",
        "brand_names": ["Confidor", "Imida", "Media Demo"],
        "formulation": "17.8% SL",
        "active_ingredients": ["Imidacloprid"],
        "concentration": "17.8% w/w",
        "manufacturer": "Demo CropCare India",
        "registration_information": "CIR-DEMO-33418/2000-Imidacloprid (SL)",
        "calibrated_cap_ml": 20.0,
        "source_id": "src-cibrc-demo-02",
        "verified_at": "2026-12-01",
        "record_status": "VERIFIED",
        "is_demo": 1,
    },
    {
        "id": "demo-prod-monocrotophos",
        "product_name": "Monocrotophos 36% SL",
        "brand_names": ["Monocil", "Phoskill Demo"],
        "formulation": "36% SL",
        "active_ingredients": ["Monocrotophos"],
        "concentration": "36.0% w/w",
        "manufacturer": "Demo Chem Industries",
        "registration_information": "CIR-DEMO-00912/1982-Monocrotophos (SL) [RESTRICTED]",
        "calibrated_cap_ml": None,
        "source_id": "src-cibrc-demo-03",
        "verified_at": "2026-12-01",
        "record_status": "VERIFIED",
        "is_demo": 1,
    },
    {
        "id": "demo-prod-mancozeb",
        "product_name": "Mancozeb 75% WP",
        "brand_names": ["Dithane M-45", "Indofil M-45 Demo"],
        "formulation": "75% WP",
        "active_ingredients": ["Mancozeb"],
        "concentration": "75.0% w/w",
        "manufacturer": "Demo Protect Chemicals",
        "registration_information": "CIR-DEMO-11890/1995-Mancozeb (WP)",
        "calibrated_cap_ml": None,
        "source_id": "src-cibrc-demo-04",
        "verified_at": "2026-12-01",
        "record_status": "VERIFIED",
        "is_demo": 1,
    },
]

DEMO_APPROVED_USES = [
    {
        "id": "use-coragen-tomato-borer",
        "product_id": "demo-prod-coragen",
        "crop": "Tomato",
        "crop_kn": "ಟೊಮೆಟೊ",
        "pest": "Fruit Borer",
        "pest_kn": "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು",
        "dosage_value": 0.3,
        "dosage_unit": "ml/L",
        "water_volume_l_per_ha": 500.0,
        "treated_area_required": 0,
        "application_conditions": "Spray evenly at early larval stage; avoid spraying in strong wind.",
        "application_conditions_kn": "ಹುಳು ಕಾಣಿಸಿದ ಆರಂಭದ ಹಂತದಲ್ಲಿ ಸಮವಾಗಿ ಸಿಂಪಡಿಸಿ; ಜೋರು ಗಾಳಿಯಲ್ಲಿ ಸಿಂಪಡಿಸಬೇಡಿ.",
        "phi_days": 3,
        "is_prohibited": 0,
        "prohibition_reason": None,
        "prohibition_reason_kn": None,
        "source_id": "src-cibrc-demo-01",
        "verification_status": "VERIFIED",
        "verified_at": "2026-12-01",
    },
    {
        "id": "use-coragen-paddy-stem-borer",
        "product_id": "demo-prod-coragen",
        "crop": "Paddy",
        "crop_kn": "ಭತ್ತ",
        "pest": "Stem Borer",
        "pest_kn": "ಕಾಂಡ ಕೊರೆಯುವ ಹುಳು",
        "dosage_value": 150.0,
        "dosage_unit": "ml/ha",
        "water_volume_l_per_ha": 500.0,
        "treated_area_required": 1,
        "application_conditions": "Apply per hectare using 500 L/ha spray volume at early tillering.",
        "application_conditions_kn": "ಪ್ರತಿ ಹೆಕ್ಟೇರ್‌ಗೆ 500 ಲೀಟರ್ ನೀರಿನೊಂದಿಗೆ ಸಿಂಪಡಿಸಿ.",
        "phi_days": 14,
        "is_prohibited": 0,
        "prohibition_reason": None,
        "prohibition_reason_kn": None,
        "source_id": "src-cibrc-demo-01",
        "verification_status": "VERIFIED",
        "verified_at": "2026-12-01",
    },
    {
        "id": "use-coragen-chilli-borer",
        "product_id": "demo-prod-coragen",
        "crop": "Chilli",
        "crop_kn": "ಮೆಣಸಿನಕಾಯಿ",
        "pest": "Fruit Borer",
        "pest_kn": "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು",
        "dosage_value": 0.3,
        "dosage_unit": "ml/L",
        "water_volume_l_per_ha": 500.0,
        "treated_area_required": 0,
        "application_conditions": "Spray at early larval stage; follow 3-day waiting period before picking.",
        "application_conditions_kn": "ಹುಳು ಕಾಣಿಸಿದ ಆರಂಭದಲ್ಲಿ ಸಿಂಪಡಿಸಿ; ಕೊಯ್ಲಿಗೆ 3 ದಿನ ಕಾಯಿರಿ.",
        "phi_days": 3,
        "is_prohibited": 0,
        "prohibition_reason": None,
        "prohibition_reason_kn": None,
        "source_id": "src-cibrc-demo-01",
        "verification_status": "VERIFIED",
        "verified_at": "2026-12-01",
    },
    {
        "id": "use-imida-cotton-aphids",
        "product_id": "demo-prod-imidacloprid",
        "crop": "Cotton",
        "crop_kn": "ಹತ್ತಿ",
        "pest": "Aphids and Jassids",
        "pest_kn": "ಹೇನು ಮತ್ತು ಜಿಗಿಹುಳು",
        "dosage_value": 0.4,
        "dosage_unit": "ml/L",
        "water_volume_l_per_ha": 500.0,
        "treated_area_required": 0,
        "application_conditions": "Spray during cool morning/evening hours; avoid flowering pollinator activity.",
        "application_conditions_kn": "ತಂಪಾದ ಬೆಳಗ್ಗೆ ಅಥವಾ ಸಂಜೆ ವೇಳೆ ಸಿಂಪಡಿಸಿ; ಹೂವು ಬಿಡುವ ಸಮಯದಲ್ಲಿ ಜೇನುನೊಣ ರಕ್ಷಿಸಿ.",
        "phi_days": 40,
        "is_prohibited": 0,
        "prohibition_reason": None,
        "prohibition_reason_kn": None,
        "source_id": "src-cibrc-demo-02",
        "verification_status": "VERIFIED",
        "verified_at": "2026-12-01",
    },
    {
        "id": "use-imida-chilli-aphids",
        "product_id": "demo-prod-imidacloprid",
        "crop": "Chilli",
        "crop_kn": "ಮೆಣಸಿನಕಾಯಿ",
        "pest": "Aphids and Jassids",
        "pest_kn": "ಹೇನು ಮತ್ತು ಜಿಗಿಹುಳು",
        "dosage_value": 0.4,
        "dosage_unit": "ml/L",
        "water_volume_l_per_ha": 500.0,
        "treated_area_required": 0,
        "application_conditions": "Spray during cool morning/evening hours; follow 40-day waiting period.",
        "application_conditions_kn": "ತಂಪಾದ ಬೆಳಗ್ಗೆ ಅಥವಾ ಸಂಜೆ ಸಿಂಪಡಿಸಿ; 40 ದಿನ ಕಾಯುವ ಅವಧಿ ಪಾಲಿಸಿ.",
        "phi_days": 40,
        "is_prohibited": 0,
        "prohibition_reason": None,
        "prohibition_reason_kn": None,
        "source_id": "src-cibrc-demo-02",
        "verification_status": "VERIFIED",
        "verified_at": "2026-12-01",
    },
    {
        "id": "use-imida-paddy-flowering-prohibited",
        "product_id": "demo-prod-imidacloprid",
        "crop": "Paddy",
        "crop_kn": "ಭತ್ತ",
        "pest": "Brown Planthopper (Flowering Stage)",
        "pest_kn": "ಕಂದು ಜಿಗಿಹುಳು (ಹೂವು ಬಿಡುವ ಹಂತ)",
        "dosage_value": None,
        "dosage_unit": None,
        "water_volume_l_per_ha": None,
        "treated_area_required": 0,
        "application_conditions": "Prohibited during active flowering.",
        "application_conditions_kn": "ಹೂವು ಬಿಡುವ ಸಮಯದಲ್ಲಿ ಬಳಸಬಾರದು.",
        "phi_days": None,
        "is_prohibited": 1,
        "prohibition_reason": "Not supported during flowering/pollinator foraging due to severe bee toxicity advisory.",
        "prohibition_reason_kn": "ಹೂವು ಬಿಡುವ ಹಂತದಲ್ಲಿ ಜೇನುನೊಣಗಳಿಗೆ ತೀವ್ರ ಹಾನಿ ಇರುವುದರಿಂದ ಈ ಬಳಕೆಗೆ ಅನುಮತಿ ಇಲ್ಲ.",
        "source_id": "src-cibrc-demo-02",
        "verification_status": "VERIFIED",
        "verified_at": "2026-12-01",
    },
    {
        "id": "use-mono-tomato-prohibited",
        "product_id": "demo-prod-monocrotophos",
        "crop": "Tomato",
        "crop_kn": "ಟೊಮೆಟೊ",
        "pest": "Fruit Borer",
        "pest_kn": "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು",
        "dosage_value": None,
        "dosage_unit": None,
        "water_volume_l_per_ha": None,
        "treated_area_required": 0,
        "application_conditions": "PROHIBITED on vegetables in India.",
        "application_conditions_kn": "ತರಕಾರಿ ಬೆಳೆಗಳ ಮೇಲೆ ಬಳಸುವುದು ಸಂಪೂರ್ಣ ನಿಷೇಧಿಸಲಾಗಿದೆ.",
        "phi_days": None,
        "is_prohibited": 1,
        "prohibition_reason": "PROHIBITED on vegetables (including Tomato) under CIB&RC restriction due to extreme toxicity and food residue risk.",
        "prohibition_reason_kn": "ಟೊಮೆಟೊ ಸೇರಿದಂತೆ ತರಕಾರಿ ಬೆಳೆಗಳಲ್ಲಿ ಮೊನೋಕ್ರೋಟೋಫಾಸ್ ಬಳಕೆ ಕಾನೂನುಬದ್ಧವಾಗಿ ನಿಷೇಧಿಸಲಾಗಿದೆ.",
        "source_id": "src-cibrc-demo-03",
        "verification_status": "VERIFIED",
        "verified_at": "2026-12-01",
    },
    {
        "id": "use-mono-all-discontinued",
        "product_id": "demo-prod-monocrotophos",
        "crop": "*",
        "crop_kn": "ಎಲ್ಲಾ ಬೆಳೆಗಳು",
        "pest": "All Uses (S.O. 4294(E) Phase-Out)",
        "pest_kn": "ಎಲ್ಲಾ ಬಳಕೆಗಳು (ರದ್ದುಗೊಳಿಸಿದ ಸೂತ್ರ)",
        "dosage_value": None,
        "dosage_unit": None,
        "water_volume_l_per_ha": None,
        "treated_area_required": 0,
        "application_conditions": "Monocrotophos 36% SL formulation phased out / registrations cancelled under Gazette S.O. 4294(E).",
        "application_conditions_kn": "ಮೊನೋಕ್ರೋಟೋಫಾಸ್ 36% SL ಬಳಕೆ ಮತ್ತು ತಯಾರಿಕೆಯನ್ನು ಸರ್ಕಾರದ ಆದೇಶದಡಿ ರದ್ದುಗೊಳಿಸಲಾಗಿದೆ.",
        "phi_days": None,
        "is_prohibited": 1,
        "prohibition_reason": "PROHIBITED / DISCONTINUED: Monocrotophos 36% SL registrations are cancelled/phased out under Ministry of Agriculture Gazette Order S.O. 4294(E).",
        "prohibition_reason_kn": "ನಿಷೇಧಿತ / ರದ್ದುಗೊಳಿಸಲಾಗಿದೆ: ಮೊನೋಕ್ರೋಟೋಫಾಸ್ 36% SL ಬಳಕೆಯನ್ನು ಸರ್ಕಾರದ ಆದೇಶ (S.O. 4294(E)) ಅಡಿಯಲ್ಲಿ ನಿಲ್ಲಿಸಲಾಗಿದೆ.",
        "source_id": "src-cibrc-demo-03",
        "verification_status": "VERIFIED",
        "verified_at": "2026-12-01",
    },
    {
        "id": "use-mancozeb-tomato-blight",
        "product_id": "demo-prod-mancozeb",
        "crop": "Tomato",
        "crop_kn": "ಟೊಮೆಟೊ",
        "pest": "Early Blight",
        "pest_kn": "ಆರಂಭಿಕ ಅಂಗಮಾರಿ ರೋಗ",
        "dosage_value": 2.5,
        "dosage_unit": "g/L",
        "water_volume_l_per_ha": 500.0,
        "treated_area_required": 0,
        "application_conditions": "Verify pre-harvest waiting interval on physical bottle before spraying near harvest.",
        "application_conditions_kn": "ಕೊಯ್ಲಿಗೆ ಹತ್ತಿರದಲ್ಲಿದ್ದರೆ ಬಾಟಲಿ ಮೇಲಿನ ಕಾಯುವ ದಿನಗಳನ್ನು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.",
        "phi_days": None,
        "is_prohibited": 0,
        "prohibition_reason": None,
        "prohibition_reason_kn": None,
        "source_id": "src-cibrc-demo-04",
        "verification_status": "VERIFIED",
        "verified_at": "2026-12-01",
    },
    {
        "id": "use-mancozeb-potato-blight",
        "product_id": "demo-prod-mancozeb",
        "crop": "Potato",
        "crop_kn": "ಆಲೂಗಡ್ಡೆ",
        "pest": "Late Blight",
        "pest_kn": "ತಡವಾದ ಅಂಗಮಾರಿ ರೋಗ",
        "dosage_value": 2.0,
        "dosage_unit": "g/L",
        "water_volume_l_per_ha": 500.0,
        "treated_area_required": 0,
        "application_conditions": "Mix wettable powder into a smooth paste before filling sprayer tank.",
        "application_conditions_kn": "ಪುಡಿಯನ್ನು ಮೊದಲು ಸ್ವಲ್ಪ ನೀರಿನಲ್ಲಿ ಕಲಸಿ ನಂತರ ಟ್ಯಾಂಕ್‌ಗೆ ಹಾಕಿ.",
        "phi_days": 7,
        "is_prohibited": 0,
        "prohibition_reason": None,
        "prohibition_reason_kn": None,
        "source_id": "src-cibrc-demo-04",
        "verification_status": "VERIFIED",
        "verified_at": "2026-12-01",
    },
    {
        "id": "use-mancozeb-potato-early",
        "product_id": "demo-prod-mancozeb",
        "crop": "Potato",
        "crop_kn": "ಆಲೂಗಡ್ಡೆ",
        "pest": "Early Blight",
        "pest_kn": "ಆರಂಭಿಕ ಅಂಗಮಾರಿ ರೋಗ",
        "dosage_value": 2.0,
        "dosage_unit": "g/L",
        "water_volume_l_per_ha": 500.0,
        "treated_area_required": 0,
        "application_conditions": "Mix wettable powder into a smooth paste before filling sprayer tank.",
        "application_conditions_kn": "ಪುಡಿಯನ್ನು ಮೊದಲು ಸ್ವಲ್ಪ ನೀರಿನಲ್ಲಿ ಕಲಸಿ ನಂತರ ಟ್ಯಾಂಕ್‌ಗೆ ಹಾಕಿ.",
        "phi_days": 7,
        "is_prohibited": 0,
        "prohibition_reason": None,
        "prohibition_reason_kn": None,
        "source_id": "src-cibrc-demo-04",
        "verification_status": "VERIFIED",
        "verified_at": "2026-12-01",
    },
]

DEMO_SAFETY = [
    {
        "id": "safe-coragen",
        "product_id": "demo-prod-coragen",
        "toxicity_band": "Green",
        "label_warnings": [
            "Keep out of reach of children and livestock.",
            "Do not contaminate ponds, wells, or irrigation channels.",
        ],
        "label_warnings_kn": [
            "ಮಕ್ಕಳು ಮತ್ತು ಜಾನುವಾರುಗಳಿಂದ ದೂರವಿಡಿ.",
            "ಕೆರೆ, ಬಾವಿ ಮತ್ತು ನೀರಾವರಿ ಕಾಲುವೆಗಳಿಗೆ ಔಷಧಿ ಸೇರದಂತೆ ನೋಡಿಕೊಳ್ಳಿ.",
        ],
        "ppe": [
            "Long-sleeved shirt and full trousers",
            "Nitrile or rubber chemical-resistant gloves",
            "Washable cloth/protective mask over nose and mouth",
        ],
        "ppe_kn": [
            "ಉದ್ದ ತೋಳಿನ ಅಂಗಿ ಮತ್ತು ಪೂರ್ಣ ಪ್ಯಾಂಟ್ ಧರಿಸಿ",
            "ರಬ್ಬರ್/ನೈಟ್ರೈಲ್ ಕೈಗವಸು (Gloves) ಧರಿಸಿ",
            "ಮೂಗು ಮತ್ತು ಬಾಯಿಗೆ ರಕ್ಷಣಾ ಮಾಸ್ಕ್ ಧರಿಸಿ",
        ],
        "precautions": [
            "Do not eat, drink, or chew tobacco while mixing or spraying.",
            "Spray with wind at your back; bathe and wash clothes after spraying.",
        ],
        "precautions_kn": [
            "ಔಷಧಿ ಕಲಸುವಾಗ ಅಥವಾ ಸಿಂಪಡಿಸುವಾಗ ತಿನ್ನುವುದು, ಕುಡಿಯುವುದು ಮಾಡಬೇಡಿ.",
            "ಗಾಳಿ ಬೀಸುವ ದಿಕ್ಕಿಗೆ ಅನುಗುಣವಾಗಿ ಸಿಂಪಡಿಸಿ; ನಂತರ ಸ್ನಾನ ಮಾಡಿ ಬಟ್ಟೆ ತೊಳೆಯಿರಿ.",
        ],
        "first_aid": [
            "Skin contact: Remove contaminated clothing and wash skin thoroughly with soap and clean water.",
            "Eye contact: Rinse eyes gently with clean water for at least 15 minutes.",
            "If swallowed or feeling unwell: Seek urgent medical attention and take the pesticide bottle/label with you.",
        ],
        "first_aid_kn": [
            "ಚರ್ಮಕ್ಕೆ ತಗುಲಿದರೆ: ಕಲುಷಿತ ಬಟ್ಟೆ ತೆಗೆದು ಸೋಪು ಮತ್ತು ಶುದ್ಧ ನೀರಿನಿಂದ ಚೆನ್ನಾಗಿ ತೊಳೆಯಿರಿ.",
            "ಕಣ್ಣಿಗೆ ಬಿದ್ದರೆ: ಶುದ್ಧ ನೀರಿನಿಂದ ಕನಿಷ್ಠ 15 ನಿಮಿಷ ನಿಧಾನವಾಗಿ ತೊಳೆಯಿರಿ.",
            "ನುಂಗಿದರೆ ಅಥವಾ ಅಸ್ವಸ್ಥತೆ ಕಂಡರೆ: ತಕ್ಷಣ ಆಸ್ಪತ್ರೆಗೆ ಹೋಗಿ ಮತ್ತು ಔಷಧಿ ಬಾಟಲಿಯನ್ನು ಜೊತೆಗೆ ತೆಗೆದುಕೊಂಡು ಹೋಗಿ.",
        ],
        "source_id": "src-cibrc-demo-01",
        "verified_at": "2026-12-01",
    },
    {
        "id": "safe-imidacloprid",
        "product_id": "demo-prod-imidacloprid",
        "toxicity_band": "Yellow",
        "label_warnings": [
            "HIGHLY TOXIC (Yellow Triangle). Toxic to honey bees and aquatic organisms.",
            "Avoid drift onto flowering weeds or neighbouring crops.",
        ],
        "label_warnings_kn": [
            "ಹೆಚ್ಚು ವಿಷಕಾರಿ (ಹಳದಿ ಗುರುತು). ಜೇನುನೊಣ ಮತ್ತು ಜಲಚರಗಳಿಗೆ ಅಪಾಯಕಾರಿ.",
            "ಹೂವು ಬಿಟ್ಟ ಕಳೆ ಅಥವಾ ಪಕ್ಕದ ಬೆಳೆಗಳ ಮೇಲೆ ಗಾಳಿಯಲ್ಲಿ ಹಾರದಂತೆ ಎಚ್ಚರವಹಿಸಿ.",
        ],
        "ppe": [
            "Chemical-resistant gloves",
            "Protective goggles / face shield during mixing",
            "Mask and full-body protective clothing",
            "Closed waterproof boots",
        ],
        "ppe_kn": [
            "ರಾಸಾಯನಿಕ ರಕ್ಷಣಾ ಕೈಗವಸು ಧರಿಸಿ",
            "ಔಷಧಿ ಕಲಸುವಾಗ ಕಣ್ಣಿನ ಕನ್ನಡಕ (Goggles) ಧರಿಸಿ",
            "ಮಾಸ್ಕ್ ಮತ್ತು ಪೂರ್ಣ ದೇಹ ಮುಚ್ಚುವ ಬಟ್ಟೆ ಧರಿಸಿ",
            "ಮುಚ್ಚಿದ ಬೂಟು/ಶೂ ಧರಿಸಿ",
        ],
        "precautions": [
            "Never blow into clogged sprayer nozzles with your mouth.",
            "Triple-rinse empty containers and puncture before safe disposal.",
        ],
        "precautions_kn": [
            "ನಾಸಲ್ (Nozzle) ಕಟ್ಟಿಕೊಂಡರೆ ಬಾಯಿಯಿಂದ ಊದಬೇಡಿ.",
            "ಖಾಲಿ ಬಾಟಲಿಯನ್ನು 3 ಬಾರಿ ತೊಳೆದು ಮರುಬಳಕೆಯಾಗದಂತೆ ಸುರಕ್ಷಿತವಾಗಿ ವಿಲೇವಾರಿ ಮಾಡಿ.",
        ],
        "first_aid": [
            "Inhalation: Move person immediately to fresh air and loosen tight clothing.",
            "Skin/Eye contact: Wash immediately with plenty of clean water and soap.",
            "Emergency: Contact nearest hospital/poison centre immediately; show the bottle label to the doctor.",
        ],
        "first_aid_kn": [
            "ಉಸಿರಾಟದ ತೊಂದರೆ: ತಕ್ಷಣ ಶುದ್ಧ ಗಾಳಿಗೆ ಕರೆದುಕೊಂಡು ಹೋಗಿ ಬಿಗಿಯಾದ ಬಟ್ಟೆ ಸಡಿಲಗೊಳಿಸಿ.",
            "ಚರ್ಮ/ಕಣ್ಣಿಗೆ ತಗುಲಿದರೆ: ತಕ್ಷಣ ಸಾಕಷ್ಟು ಶುದ್ಧ ನೀರು ಮತ್ತು ಸೋಪಿನಿಂದ ತೊಳೆಯಿರಿ.",
            "ತುರ್ತು ಪರಿಸ್ಥಿತಿ: ತಕ್ಷಣ ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆಗೆ ಕರೆದೊಯ್ದು ವೈದ್ಯರಿಗೆ ಬಾಟಲಿ ತೋರಿಸಿ.",
        ],
        "source_id": "src-cibrc-demo-02",
        "verified_at": "2026-12-01",
    },
    {
        "id": "safe-monocrotophos",
        "product_id": "demo-prod-monocrotophos",
        "toxicity_band": "Red",
        "label_warnings": [
            "EXTREMELY TOXIC (Red Triangle — Organophosphate). Prohibited on vegetables.",
            "Fatal if swallowed, inhaled, or absorbed through skin.",
        ],
        "label_warnings_kn": [
            "ಅತ್ಯಂತ ವಿಷಕಾರಿ (ಕೆಂಪು ಗುರುತು). ತರಕಾರಿಗಳ ಮೇಲೆ ಸಂಪೂರ್ಣ ನಿಷೇಧಿತ.",
            "ನುಂಗಿದರೆ, ಉಸಿರಾಡಿದರೆ ಅಥವಾ ಚರ್ಮದ ಮೂಲಕ ಸೇರಿದರೆ ಪ್ರಾಣಾಪಾಯವಾಗಬಹುದು.",
        ],
        "ppe": [
            "Full chemical-resistant apron/coverall",
            "Heavy-duty nitrile gloves and face shield",
            "Approved respirator/cartridge mask",
        ],
        "ppe_kn": [
            "ಸಂಪೂರ್ಣ ರಾಸಾಯನಿಕ ರಕ್ಷಣಾ ಉಡುಪು (Apron/Coverall)",
            "ಗಟ್ಟಿಮುಟ್ಟಾದ ಕೈಗವಸು ಮತ್ತು ಮುಖ ಕವಚ",
            "ರಾಸಾಯನಿಕ ತಡೆ ರೆಸ್ಪಿರೇಟರ್ ಮಾಸ್ಕ್",
        ],
        "precautions": [
            "Do NOT use on vegetables or food crops with short harvest intervals.",
            "Keep locked away from living quarters and food storage.",
        ],
        "precautions_kn": [
            "ತರಕಾರಿ ಬೆಳೆಗಳಿಗೆ ಯಾವುದೇ ಕಾರಣಕ್ಕೂ ಬಳಸಬೇಡಿ.",
            "ಮನೆ ಮತ್ತು ಆಹಾರ ಧಾನ್ಯಗಳಿಂದ ದೂರ ಬೀಗ ಹಾಕಿಡಿ.",
        ],
        "first_aid": [
            "URGENT MEDICAL EMERGENCY: Organophosphate poisoning requires immediate doctor-supervised Atropine / Pralidoxime treatment.",
            "Wash skin/hair immediately with soap and water; remove all contaminated clothes.",
            "Do NOT induce vomiting if unconscious. Rush to hospital immediately with the bottle label.",
        ],
        "first_aid_kn": [
            "ತೀವ್ರ ತುರ್ತು ಪರಿಸ್ಥಿತಿ: ತಕ್ಷಣ ಆಸ್ಪತ್ರೆಗೆ ದಾಖಲಿಸಿ — ವೈದ್ಯರ ಮೇಲ್ವಿಚಾರಣೆಯಲ್ಲಿ ಅಟ್ರೋಪಿನ್ (Atropine) ಚಿಕಿತ್ಸೆ ಅಗತ್ಯವಿರಬಹುದು.",
            "ತಕ್ಷಣ ಬಟ್ಟೆ ತೆಗೆದು ಸೋಪು ನೀರಿನಿಂದ ಸ್ನಾನ ಮಾಡಿಸಿ.",
            "ಪ್ರಜ್ಞೆ ತಪ್ಪಿದ್ದರೆ ವಾಂತಿ ಮಾಡಿಸಬೇಡಿ; ಬಾಟಲಿಯೊಂದಿಗೆ ತಕ್ಷಣ ಆಸ್ಪತ್ರೆಗೆ ಸಾಗಿಸಿ.",
        ],
        "source_id": "src-cibrc-demo-03",
        "verified_at": "2026-12-01",
    },
    {
        "id": "safe-mancozeb",
        "product_id": "demo-prod-mancozeb",
        "toxicity_band": "Blue",
        "label_warnings": [
            "MODERATELY TOXIC (Blue Triangle). Avoid inhaling wettable powder dust during mixing.",
            "Toxic to fish; keep away from water bodies.",
        ],
        "label_warnings_kn": [
            "ಮಧ್ಯಮ ವಿಷಕಾರಿ (ನೀಲಿ ಗುರುತು). ಪುಡಿ ಕಲಸುವಾಗ ಧೂಳು ಉಸಿರಾಡದಂತೆ ಎಚ್ಚರವಹಿಸಿ.",
            "ಮೀನುಗಳಿಗೆ ಹಾನಿಕಾರಕ; ನೀರಿನ ಮೂಲಗಳಿಂದ ದೂರವಿಡಿ.",
        ],
        "ppe": [
            "Dust mask / N95 while opening powder pouch",
            "Rubber gloves and protective eyewear",
            "Long sleeves and trousers",
        ],
        "ppe_kn": [
            "ಪುಡಿ ಕಲಸುವಾಗ ಧೂಳು ತಡೆ ಮಾಸ್ಕ್ ಧರಿಸಿ",
            "ರಬ್ಬರ್ ಕೈಗವಸು ಮತ್ತು ಕನ್ನಡಕ ಧರಿಸಿ",
            "ಉದ್ದ ತೋಳಿನ ಅಂಗಿ ಮತ್ತು ಪ್ಯಾಂಟ್ ಧರಿಸಿ",
        ],
        "precautions": [
            "Mix in a shaded, calm spot so powder does not blow onto face.",
            "Wash hands and face before eating.",
        ],
        "precautions_kn": [
            "ಗಾಳಿ ಇಲ್ಲದ ನೆರಳಿನ ಜಾಗದಲ್ಲಿ ಪುಡಿ ಕಲಸಿ.",
            "ಊಟ ಮಾಡುವ ಮುನ್ನ ಕೈ ಮತ್ತು ಮುಖವನ್ನು ಸೋಪಿನಿಂದ ತೊಳೆಯಿರಿ.",
        ],
        "first_aid": [
            "Skin/Eye irritation: Wash with clean water for 15 minutes.",
            "Inhalation of dust: Move to fresh air; seek medical help if coughing persists.",
        ],
        "first_aid_kn": [
            "ಚರ್ಮ/ಕಣ್ಣು ಉರಿ: 15 ನಿಮಿಷ ಶುದ್ಧ ನೀರಿನಿಂದ ತೊಳೆಯಿರಿ.",
            "ಧೂಳು ಉಸಿರಾಡಿದರೆ: ಶುದ್ಧ ಗಾಳಿಗೆ ಬನ್ನಿ; ಕೆಮ್ಮು ಮುಂದುವರಿದರೆ ವೈದ್ಯರನ್ನು ಸಂಪರ್ಕಿಸಿ.",
        ],
        "source_id": "src-cibrc-demo-04",
        "verified_at": "2026-12-01",
    },
]

DEMO_SPRAY_RECORDS = [
    {
        "id": "demo-spray-01",
        "farmer_alias": "DEMO Plot - Ramanagara",
        "product_id": "demo-prod-coragen",
        "product_name": "Chlorantraniliprole 18.5% SC",
        "formulation": "18.5% SC",
        "active_ingredient": "Chlorantraniliprole",
        "crop": "Tomato",
        "pest": "Fruit Borer",
        "application_date": "2026-12-08",
        "quantity_value": 4.5,
        "quantity_unit": "ml",
        "tank_capacity_l": 15.0,
        "phi_days": 3,
        "phi_source": "CIB&RC Label Reference [DEMO] (checked 2026-12-01)",
        "verification_state": "GREEN",
        "earliest_harvest_date": "2026-12-11",
        "notes": "[DEMO RECORD] Verified 0.3 ml/L x 15 L tank = 4.5 ml.",
        "is_demo": 1,
        "passport_token": "DEMO-PASS-TOMATO-01",
        "created_at": "2026-12-08T09:15:00Z",
    },
    {
        "id": "demo-spray-02",
        "farmer_alias": "DEMO Plot - Mandya",
        "product_id": "demo-prod-mancozeb",
        "product_name": "Mancozeb 75% WP",
        "formulation": "75% WP",
        "active_ingredient": "Mancozeb",
        "crop": "Tomato",
        "pest": "Early Blight",
        "application_date": "2026-12-09",
        "quantity_value": 37.5,
        "quantity_unit": "g",
        "tank_capacity_l": 15.0,
        "phi_days": None,
        "phi_source": None,
        "verification_state": "YELLOW",
        "earliest_harvest_date": None,
        "notes": "[DEMO SCENARIO E] PHI missing in verified dataset — harvest date withheld.",
        "is_demo": 1,
        "passport_token": "DEMO-PASS-TOMATO-02",
        "created_at": "2026-12-09T08:30:00Z",
    },
]


def seed_demo_data(conn: sqlite3.Connection, reset_demo: bool = False) -> dict:
    """Insert or reset clearly labelled demo records without touching live farmer spray records."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if reset_demo:
        conn.execute("DELETE FROM spray_records WHERE is_demo = 1")
        conn.execute("DELETE FROM products WHERE is_demo = 1")
        conn.execute("DELETE FROM sources WHERE id LIKE 'src-cibrc-demo-%'")

    for src in DEMO_SOURCES:
        conn.execute(
            """
            INSERT OR IGNORE INTO sources
            (id, publisher, document_title, document_url, publication_date, checked_at, document_version)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                src["id"],
                src["publisher"],
                src["document_title"],
                src["document_url"],
                src["publication_date"],
                src["checked_at"],
                src["document_version"],
            ),
        )

    for prod in DEMO_PRODUCTS:
        conn.execute(
            """
            INSERT OR IGNORE INTO products
            (id, product_name, brand_names_json, formulation, active_ingredients_json,
             concentration, manufacturer, registration_information, calibrated_cap_ml,
             source_id, verified_at, record_status, is_demo, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                prod["id"],
                prod["product_name"],
                json.dumps(prod["brand_names"]),
                prod["formulation"],
                json.dumps(prod["active_ingredients"]),
                prod["concentration"],
                prod["manufacturer"],
                prod["registration_information"],
                prod["calibrated_cap_ml"],
                prod["source_id"],
                prod["verified_at"],
                prod["record_status"],
                prod["is_demo"],
                now_iso,
                now_iso,
            ),
        )

    for use in DEMO_APPROVED_USES:
        conn.execute(
            """
            INSERT OR IGNORE INTO approved_uses
            (id, product_id, crop, crop_kn, pest, pest_kn, dosage_value, dosage_unit,
             water_volume_l_per_ha, treated_area_required, application_conditions,
             application_conditions_kn, phi_days, is_prohibited, prohibition_reason,
             prohibition_reason_kn, source_id, verification_status, verified_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                use["id"],
                use["product_id"],
                use["crop"],
                use["crop_kn"],
                use["pest"],
                use["pest_kn"],
                use["dosage_value"],
                use["dosage_unit"],
                use["water_volume_l_per_ha"],
                use["treated_area_required"],
                use["application_conditions"],
                use["application_conditions_kn"],
                use["phi_days"],
                use["is_prohibited"],
                use["prohibition_reason"],
                use["prohibition_reason_kn"],
                use["source_id"],
                use["verification_status"],
                use["verified_at"],
            ),
        )

    for safe in DEMO_SAFETY:
        conn.execute(
            """
            INSERT OR IGNORE INTO safety_information
            (id, product_id, toxicity_band, label_warnings_json, label_warnings_kn_json,
             ppe_json, ppe_kn_json, precautions_json, precautions_kn_json,
             first_aid_json, first_aid_kn_json, source_id, verified_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                safe["id"],
                safe["product_id"],
                safe["toxicity_band"],
                json.dumps(safe["label_warnings"]),
                json.dumps(safe["label_warnings_kn"], ensure_ascii=False),
                json.dumps(safe["ppe"]),
                json.dumps(safe["ppe_kn"], ensure_ascii=False),
                json.dumps(safe["precautions"]),
                json.dumps(safe["precautions_kn"], ensure_ascii=False),
                json.dumps(safe["first_aid"]),
                json.dumps(safe["first_aid_kn"], ensure_ascii=False),
                safe["source_id"],
                safe["verified_at"],
            ),
        )

    for rec in DEMO_SPRAY_RECORDS:
        conn.execute(
            """
            INSERT OR IGNORE INTO spray_records
            (id, farmer_alias, product_id, product_name, formulation, active_ingredient,
             crop, pest, application_date, quantity_value, quantity_unit, tank_capacity_l,
             phi_days, phi_source, verification_state, earliest_harvest_date, notes,
             is_demo, passport_token, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rec["id"],
                rec["farmer_alias"],
                rec["product_id"],
                rec["product_name"],
                rec["formulation"],
                rec["active_ingredient"],
                rec["crop"],
                rec["pest"],
                rec["application_date"],
                rec["quantity_value"],
                rec["quantity_unit"],
                rec["tank_capacity_l"],
                rec["phi_days"],
                rec["phi_source"],
                rec["verification_state"],
                rec["earliest_harvest_date"],
                rec["notes"],
                rec["is_demo"],
                rec["passport_token"],
                rec["created_at"],
            ),
        )

    return {
        "sources_seeded": len(DEMO_SOURCES),
        "products_seeded": len(DEMO_PRODUCTS),
        "approved_uses_seeded": len(DEMO_APPROVED_USES),
        "spray_records_seeded": len(DEMO_SPRAY_RECORDS),
    }


def ensure_seeded(db_path: str | None = None) -> None:
    with get_db(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            seed_demo_data(conn, reset_demo=False)
