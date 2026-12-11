"""Crop & plant leaf/pest visual assistance service for KrishiKavach 2.0.

Supports all plant species (vegetables, cereals, fruits, cash crops, pulses,
and garden/ornamental plants) via Gemini Vision multimodal analysis, grounded
with PlantVillage, PlantDoc, and Karnataka Chilli Dataset benchmark context.

Core safety rules:
1. AI suggestions are NEVER treated as confirmed agronomic diagnoses.
2. Uncertain, blurry, dark, healthy, or non-plant photos MUST return
   `UNABLE_TO_IDENTIFY` instead of guessing confidently.
3. Field accuracy is explicitly disclaimed as requiring KVK expert validation
   due to lab-vs-field generalization gaps.
"""

from __future__ import annotations

import base64
import json
from typing import Optional

from .config import get_settings


BENCHMARK_METADATA = {
    "prototype_crops": [
        "All Plants & Crops (Open-Vocabulary Vision)",
        "Chilli",
        "Tomato",
        "Paddy",
        "Cotton",
        "Potato",
        "Banana",
        "Mango",
    ],
    "candidate_edge_models": ["MobileNetV3-Large (Transfer Learning)", "EfficientNet-B0 (Transfer Learning)"],
    "datasets_referenced": [
        {
            "name": "PlantVillage",
            "scale": "~54,000 images • 14 crops • 38 classes",
            "role": "Initial transfer-learning pretraining (controlled backgrounds)",
            "url": "https://plantvillage.psu.edu/",
        },
        {
            "name": "PlantDoc",
            "scale": "~2,598 field images • 13 species • 27 classes",
            "role": "Real-field lighting & background stress evaluation",
            "url": "https://github.com/pratikkayal/PlantDoc-Dataset",
        },
        {
            "name": "Karnataka Chilli Leaf Dataset (Feb 2026)",
            "scale": "Collected in Bellary & Raichur, Karnataka",
            "role": "Regional Chilli leaf disease experimentation",
            "url": "https://data.mendeley.com/datasets/ymt8k9bjkn",
        },
    ],
    "field_gap_warning_en": (
        "Lab benchmarks (~99.35% on PlantVillage) can drop to ~31% on unconstrained web/field photos. "
        "Farmer confirmation & Mysuru KVK field validation are mandatory before treating predictions as field-ready."
    ),
    "field_gap_warning_kn": (
        "ಪ್ರಯೋಗಾಲಯದ ಚಿತ್ರಗಳ ನಿಖರತೆ ನಿಜವಾದ ಹೊಲದ ಫೋಟೋಗಳಲ್ಲಿ ಕಡಿಮೆಯಾಗಬಹುದು. "
        "ದಯವಿಟ್ಟು ಬೆಳೆ ಮತ್ತು ರೋಗಲಕ್ಷಣಗಳನ್ನು ನೀವೇ ಖಚಿತಪಡಿಸಿ ಅಥವಾ KVK ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ."
    ),
}

DEMO_LEAF_FIXTURES: dict[str, dict] = {
    "chilli_cercospora": {
        "identifiable": True,
        "crop_guess": "Chilli",
        "crop_guess_kn": "ಮೆಣಸಿನಕಾಯಿ",
        "affected_part_observed": "Lower & middle chilli leaves",
        "candidates": [
            {
                "disease_name": "Cercospora Leaf Spot",
                "disease_name_kn": "ಸರ್ಕೋಸ್ಪೋರಾ ಎಲೆ ಚುಕ್ಕೆ ರೋಗ",
                "canonical_pest_match": "Cercospora Leaf Spot",
                "target_category": "Fungal",
                "likelihood_label": "Possible Match A (Fungal)",
                "visual_cues_en": "Circular brown spots with pale light-grey centers and dark margins ('frog-eye' pattern).",
                "visual_cues_kn": "ಬೂದು ಬಣ್ಣದ ಮಧ್ಯಭಾಗ ಮತ್ತು ಕಂದು ಅಂಚಿರುವ ವೃತ್ತಾಕಾರದ ಎಲೆ ಚುಕ್ಕೆಗಳು ('ಕಪ್ಪೆ ಕಣ್ಣು' ಮಾದರಿ).",
            },
            {
                "disease_name": "Alternaria / Bacterial Leaf Spot",
                "disease_name_kn": "ಆಲ್ಟರ್ನೇರಿಯಾ / ಬ್ಯಾಕ್ಟೀರಿಯಾ ಚುಕ್ಕೆ",
                "canonical_pest_match": "Leaf Spot",
                "target_category": "Fungal / Bacterial",
                "likelihood_label": "Possible Match B (Differential)",
                "visual_cues_en": "Irregular water-soaked or dark necrotic blotches; check whether spots appear water-soaked after rain.",
                "visual_cues_kn": "ಮಳೆಯ ನಂತರ ನೀರು ತುಂಬಿದಂತೆ ಕಾಣುವ ಕಪ್ಪು ಕಲೆಗಳು; ಇವೆರಡರ ನಡುವೆ ವ್ಯತ್ಯಾಸ ಗಮನಿಸಿ.",
            },
        ],
        "confirmation_questions": [
            {
                "id": "part",
                "question_en": "Did the spots start on older lower leaves first?",
                "question_kn": "ಚುಕ್ಕೆಗಳು ಮೊದಲು ಕೆಳಭಾಗದ ಹಳೆಯ ಎಲೆಗಳಲ್ಲಿ ಕಾಣಿಸಿಕೊಂಡಿವೆಯೇ?",
            },
            {
                "id": "margin",
                "question_en": "Do the spots have a whitish/grey center with dark brown edges?",
                "question_kn": "ಚುಕ್ಕೆಗಳ ಮಧ್ಯಭಾಗ ಬಿಳಿ/ಬೂದು ಬಣ್ಣದಲ್ಲಿ ಮತ್ತು ಅಂಚು ಕಂದು ಬಣ್ಣದಲ್ಲಿ ಇದೆಯೇ?",
            },
            {
                "id": "pests",
                "question_en": "Did you check the underside of the leaf for mites or thrips curling?",
                "question_kn": "ಎಲೆಯ ಕೆಳಭಾಗದಲ್ಲಿ ಮುದುಡುವಿಕೆ ಅಥವಾ ನುಸಿ ಹುಳುಗಳು ಇವೆಯೇ ಎಂದು ನೋಡಿದ್ದೀರಾ?",
            },
        ],
        "uncertainty_reason_en": None,
        "uncertainty_reason_kn": None,
    },
    "tomato_early_blight": {
        "identifiable": True,
        "crop_guess": "Tomato",
        "crop_guess_kn": "ಟೊಮೆಟೊ",
        "affected_part_observed": "Mature tomato leaflets",
        "candidates": [
            {
                "disease_name": "Early Blight",
                "disease_name_kn": "ಆರಂಭಿಕ ಅಂಗಮಾರಿ ರೋಗ",
                "canonical_pest_match": "Early Blight",
                "target_category": "Fungal",
                "likelihood_label": "Possible Match A (Fungal)",
                "visual_cues_en": "Dark brown lesions with concentric target-board rings surrounded by yellow halo.",
                "visual_cues_kn": "ಹಳದಿ ಅಂಚು ಮತ್ತು ವೃತ್ತಾಕಾರದ ಉಂಗುರದಂತಿರುವ ಕಂದು ಬಣ್ಣದ ಕಲೆಗಳು.",
            },
            {
                "disease_name": "Septoria Leaf Spot",
                "disease_name_kn": "ಸೆಪ್ಟೋರಿಯಾ ಎಲೆ ಚುಕ್ಕೆ",
                "canonical_pest_match": "Septoria Leaf Spot",
                "target_category": "Fungal",
                "likelihood_label": "Possible Match B (Differential)",
                "visual_cues_en": "Numerous small pinpoint spots without concentric rings.",
                "visual_cues_kn": "ಉಂಗುರದಂತಿಲ್ಲದ ಸಣ್ಣ ಸಣ್ಣ ಕಂದು ಚುಕ್ಕೆಗಳು.",
            },
        ],
        "confirmation_questions": [
            {
                "id": "rings",
                "question_en": "Can you see concentric ring circles inside the dark spots?",
                "question_kn": "ಕಪ್ಪು ಕಲೆಗಳ ಒಳಗೆ ವೃತ್ತಾಕಾರದ ಗೆರೆಗಳು ಕಾಣಿಸುತ್ತಿವೆಯೇ?",
            },
            {
                "id": "progression",
                "question_en": "Is yellowing spreading upward from the bottom leaves?",
                "question_kn": "ಎಲೆಗಳು ಹಳದಿಯಾಗುವುದು ಕೆಳಗಿನಿಂದ ಮೇಲಕ್ಕೆ ಹರಡುತ್ತಿದೆಯೇ?",
            },
        ],
        "uncertainty_reason_en": None,
        "uncertainty_reason_kn": None,
    },
    "tomato_fruit_borer": {
        "identifiable": True,
        "crop_guess": "Tomato",
        "crop_guess_kn": "ಟೊಮೆಟೊ",
        "affected_part_observed": "Developing tomato fruit & calyx",
        "candidates": [
            {
                "disease_name": "Fruit Borer",
                "disease_name_kn": "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು",
                "canonical_pest_match": "Fruit Borer",
                "target_category": "Insect Pest",
                "likelihood_label": "Possible Match A (Insect Pest)",
                "visual_cues_en": "Circular entry holes bored into green/ripening fruit with visible larval feeding damage.",
                "visual_cues_kn": "ಕಾಯಿಯಲ್ಲಿ ಹುಳು ಕೊರೆದ ದುಂಡಗಿನ ರಂಧ್ರಗಳು ಮತ್ತು ಒಳಭಾಗದಲ್ಲಿ ಹಾನಿ ಕಾಣಿಸುತ್ತಿದೆ.",
            },
            {
                "disease_name": "Blossom End Rot (Non-Pest Abiotic)",
                "disease_name_kn": "ಕ್ಯಾಲ್ಸಿಯಂ ಕೊರತೆ ಕೊಳೆ (ಕೀಟವಲ್ಲ)",
                "canonical_pest_match": "Blossom End Rot",
                "target_category": "Abiotic / Nutrient",
                "likelihood_label": "Possible Match B (Do Not Spray Insecticide)",
                "visual_cues_en": "Sunken dark leathery patch at bottom tip of fruit without bore hole or caterpillar.",
                "visual_cues_kn": "ರಂಧ್ರವಿಲ್ಲದೆ ಕಾಯಿಯ ತಳಭಾಗ ಮಾತ್ರ ಕಪ್ಪಾಗಿ ಕೊಳೆಯುವುದು (ಪೋಷಕಾಂಶ ಕೊರತೆ).",
            },
        ],
        "confirmation_questions": [
            {
                "id": "hole",
                "question_en": "Are there circular entry holes or caterpillar excreta on the fruit?",
                "question_kn": "ಕಾಯಿಯ ಮೇಲೆ ಹುಳು ಕೊರೆದ ರಂಧ್ರ ಅಥವಾ ಹಿಕ್ಕೆ ಕಾಣಿಸುತ್ತಿದೆಯೇ?",
            },
            {
                "id": "eggs",
                "question_en": "Have you noticed young larvae feeding on tender shoots/flowers?",
                "question_kn": "ಎಳೆಯ ಚಿಗುರು ಅಥವಾ ಹೂವುಗಳ ಮೇಲೆ ಸಣ್ಣ ಹುಳುಗಳು ಕಾಣಿಸಿವೆಯೇ?",
            },
        ],
        "uncertainty_reason_en": None,
        "uncertainty_reason_kn": None,
    },
    "paddy_blast": {
        "identifiable": True,
        "crop_guess": "Paddy",
        "crop_guess_kn": "ಭತ್ತ",
        "affected_part_observed": "Paddy leaf blades",
        "candidates": [
            {
                "disease_name": "Paddy Leaf Blast",
                "disease_name_kn": "ಭತ್ತದ ಬೆಂಕಿ ರೋಗ (ಬ್ಲಾಸ್ಟ್)",
                "canonical_pest_match": "Leaf Blast",
                "target_category": "Fungal",
                "likelihood_label": "Possible Match A (Fungal)",
                "visual_cues_en": "Spindle/diamond-shaped spots with grey-white centers and dark brown pointed margins.",
                "visual_cues_kn": "ಮಧ್ಯದಲ್ಲಿ ಬೂದು-ಬಿಳಿ ಮತ್ತು ಎರಡು ತುದಿಗಳು ಚೂಪಾದ ಕಂದು ಅಂಚಿರುವ ಕಣ್ಣಿನಾಕಾರದ ಚುಕ್ಕೆಗಳು.",
            },
            {
                "disease_name": "Brown Spot of Rice",
                "disease_name_kn": "ಭತ್ತದ ಕಂದು ಚುಕ್ಕೆ ರೋಗ",
                "canonical_pest_match": "Brown Spot",
                "target_category": "Fungal",
                "likelihood_label": "Possible Match B (Differential)",
                "visual_cues_en": "Oval to circular dark brown spots without elongated spindle tips.",
                "visual_cues_kn": "ಚೂಪಾದ ತುದಿಗಳಿಲ್ಲದ ದುಂಡಗಿನ ಅಥವಾ ಅಂಡಾಕಾರದ ಕಂದು ಕಲೆಗಳು.",
            },
        ],
        "confirmation_questions": [
            {
                "id": "diamond",
                "question_en": "Are the leaf spots diamond/spindle shaped with pointed ends?",
                "question_kn": "ಎಲೆಯ ಮೇಲಿನ ಕಲೆಗಳು ವಜ್ರದ/ಕಣ್ಣಿನ ಆಕಾರದಲ್ಲಿ ಚೂಪಾದ ತುದಿಗಳನ್ನು ಹೊಂದಿವೆಯೇ?",
            },
            {
                "id": "neck",
                "question_en": "Did you notice similar dark lesions on leaf collars or panicle necks?",
                "question_kn": "ಎಲೆಯ ಬುಡ ಅಥವಾ ತೆನೆಯ ಕುತ್ತಿಗೆಯ ಭಾಗದಲ್ಲಿ ಕಪ್ಪು ಕಲೆಗಳು ಕಾಣಿಸಿವೆಯೇ?",
            },
        ],
        "uncertainty_reason_en": None,
        "uncertainty_reason_kn": None,
    },
    "cotton_aphids": {
        "identifiable": True,
        "crop_guess": "Cotton",
        "crop_guess_kn": "ಹತ್ತಿ",
        "affected_part_observed": "Tender cotton shoot & underside of leaves",
        "candidates": [
            {
                "disease_name": "Aphids and Jassids",
                "disease_name_kn": "ಹೇನು ಮತ್ತು ಜಿಗಿಹುಳು",
                "canonical_pest_match": "Aphids and Jassids",
                "target_category": "Insect Pest",
                "likelihood_label": "Possible Match A (Sucking Pest)",
                "visual_cues_en": "Upward/downward leaf curling, sticky honeydew glaze, or small sap-sucking insects underneath.",
                "visual_cues_kn": "ಎಲೆಗಳು ಮುದುಡುವುದು, ಅಂಟು ದ್ರವ ಕಾಣಿಸುವುದು ಅಥವಾ ಎಲೆಯ ಕೆಳಗೆ ಸಣ್ಣ ರಸ ಹೀರುವ ಕೀಟಗಳು.",
            },
            {
                "disease_name": "Cotton Leaf Curl / Whitefly Stress",
                "disease_name_kn": "ಎಲೆ ಸುರುಳಿ / ಬಿಳಿ ನೊಣ ಹಾನಿ",
                "canonical_pest_match": "Whitefly",
                "target_category": "Viral / Insect Pest",
                "likelihood_label": "Possible Match B (Differential)",
                "visual_cues_en": "Thickened dark veins with cupped leaves; examine whiteflies flying when plant is shaken.",
                "visual_cues_kn": "ಎಲೆಯ ನರಗಳು ದಪ್ಪವಾಗಿ ಬಟ್ಟಲಿನಂತೆ ತಿರುಗುವುದು; ಗಿಡ ಅಲುಗಾಡಿಸಿದಾಗ ಬಿಳಿ ನೊಣ ಹಾರುತ್ತದೆಯೇ ನೋಡಿ.",
            },
        ],
        "confirmation_questions": [
            {
                "id": "underside",
                "question_en": "Are soft tiny green/yellow insects or sticky honeydew visible under curled leaves?",
                "question_kn": "ಮುದುಡಿದ ಎಲೆಯ ಕೆಳಭಾಗದಲ್ಲಿ ಸಣ್ಣ ಹಸಿರು/ಹಳದಿ ಹುಳುಗಳು ಅಥವಾ ಅಂಟು ಕಾಣಿಸುತ್ತಿದೆಯೇ?",
            },
        ],
        "uncertainty_reason_en": None,
        "uncertainty_reason_kn": None,
    },
    "unclear_leaf": {
        "identifiable": False,
        "crop_guess": None,
        "crop_guess_kn": None,
        "affected_part_observed": "Unclear / low contrast region",
        "candidates": [],
        "confirmation_questions": [
            {
                "id": "lighting",
                "question_en": "Can you retake the photo in daylight holding one affected leaf flat?",
                "question_kn": "ಬೆಳಕಿನಲ್ಲಿ ರೋಗ ಪೀಡಿತ ಒಂದೇ ಎಲೆಯನ್ನು ಸ್ಪಷ್ಟವಾಗಿ ಫೋಟೋ ತೆಗೆಯಬಹುದೇ?",
            },
        ],
        "uncertainty_reason_en": "Unable to identify leaf disease reliably due to blur, shadow, or unclear symptom area. KrishiKavach stops rather than guessing.",
        "uncertainty_reason_kn": "ಚಿತ್ರ ಅಸ್ಪಷ್ಟವಾಗಿರುವುದರಿಂದ ಅಥವಾ ರೋಗಲಕ್ಷಣ ಕಾಣಿಸದ ಕಾರಣ ರೋಗವನ್ನು ಖಚಿತವಾಗಿ ಗುರುತಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಊಹೆಯಿಂದ ಸಲಹೆ ನೀಡುವುದಿಲ್ಲ.",
    },
}


async def _call_gemini_leaf_analyzer(
    image_bytes: bytes,
    content_type: Optional[str] = None,
    crop_hint: Optional[str] = None,
) -> Optional[dict]:
    """Use Gemini Vision for assistive crop/symptom candidate suggestions with strict uncertainty gate."""
    settings = get_settings()
    if settings.ocr_provider != "gemini_vision" or not settings.ocr_api_key:
        return None

    from .ai_engine import _get_http_client  # reuse pooled client cleanly

    mime = content_type if content_type in {"image/jpeg", "image/png", "image/webp"} else "image/jpeg"
    b64 = base64.b64encode(image_bytes).decode("ascii")
    hint_text = crop_hint if (crop_hint and crop_hint.lower() not in {"auto", "auto-detect", "other", "unspecified"}) else "auto-detect from image"
    prompt = (
        "You are an expert agricultural plant-problem assistive classifier supporting ALL types of plants and crops "
        "(cereals like Paddy/Wheat/Maize, vegetables like Tomato/Chilli/Brinjal/Potato/Okra/Onion, fruits like Mango/Banana/Grapes/Citrus, "
        "cash crops like Cotton/Sugarcane/Coffee, pulses, flowers, and garden/ornamental plants).\n"
        f"Farmer crop/plant hint: {hint_text}.\n"
        "Carefully inspect this plant/leaf/stem/fruit photo. Identify the plant/crop species in English and Kannada, "
        "and suggest up to 2 probable diseases, insect pests, mites, viral infections, or nutrient/abiotic disorders.\n"
        "CRITICAL SAFETY RULES:\n"
        "1. NEVER claim a confirmed medical/agronomic diagnosis. Provide up to 2 candidate possibilities.\n"
        "2. Return crop_guess as a single concise common crop name (e.g. 'Cucumber', 'Tomato', 'Potato', 'Chilli', 'Banana', 'Peach', 'Maple', 'Paddy', 'Cotton') without slashes or 'family'.\n"
        "3. Do NOT reject an image just because it is not Chilli or Tomato — analyze ANY recognizable plant or crop.\n"
        "4. Set identifiable=false, candidates=[] ONLY if the image is blurry, too dark, completely healthy with no visible disorder, "
        "or does not show a plant/leaf/crop at all, explaining clearly in uncertainty_reason_en and uncertainty_reason_kn.\n"
        "5. Return ONLY valid JSON with exact keys:\n"
        "{\n"
        '  "identifiable": boolean,\n'
        '  "crop_guess": string|null,\n'
        '  "crop_guess_kn": string|null,\n'
        '  "affected_part_observed": string,\n'
        '  "candidates": [\n'
        '    {"disease_name": string, "disease_name_kn": string, "canonical_pest_match": string, '
        '"target_category": "Fungal"|"Insect Pest"|"Bacterial"|"Viral"|"Abiotic", '
        '"likelihood_label": string, "visual_cues_en": string, "visual_cues_kn": string}\n'
        "  ],\n"
        '  "confirmation_questions": [{"id": string, "question_en": string, "question_kn": string}],\n'
        '  "uncertainty_reason_en": string|null,\n'
        '  "uncertainty_reason_kn": string|null\n'
        "}"
    )
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inlineData": {"mimeType": mime, "data": b64}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.ocr_model}:generateContent"
    try:
        client = _get_http_client()
        resp = await client.post(url, params={"key": settings.ocr_api_key}, json=payload, timeout=20.0)
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        if not isinstance(parsed, dict) or "identifiable" not in parsed:
            return None
        return parsed
    except Exception:
        return None


async def analyze_crop_problem(
    sample_key: Optional[str] = None,
    filename: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
    content_type: Optional[str] = None,
    crop_hint: Optional[str] = None,
    symptom_notes: Optional[str] = None,
) -> dict:
    """Identify candidate crop disease/pest possibilities + confirming questions. Never auto-approves pesticides."""
    provider = "deterministic-calibrated-demo"
    raw: Optional[dict] = None
    is_demo_sample = False

    if sample_key and sample_key.lower() in DEMO_LEAF_FIXTURES:
        raw = dict(DEMO_LEAF_FIXTURES[sample_key.lower()])
        is_demo_sample = True
        provider = "demo-calibrated-leaf-fixture"
    elif image_bytes is not None:
        raw = await _call_gemini_leaf_analyzer(image_bytes, content_type, crop_hint=crop_hint)
        if raw is not None:
            provider = f"gemini_vision:{get_settings().ocr_model}"
        else:
            fname = (filename or "").lower()
            if "chilli" in fname or "cercospora" in fname:
                raw = dict(DEMO_LEAF_FIXTURES["chilli_cercospora"])
                provider = "offline-leaf-fixture-fallback"
            elif "paddy" in fname or "rice" in fname or "blast" in fname:
                raw = dict(DEMO_LEAF_FIXTURES["paddy_blast"])
                provider = "offline-leaf-fixture-fallback"
            elif "cotton" in fname or "aphid" in fname:
                raw = dict(DEMO_LEAF_FIXTURES["cotton_aphids"])
                provider = "offline-leaf-fixture-fallback"
            elif "early_blight" in fname or "blight" in fname:
                raw = dict(DEMO_LEAF_FIXTURES["tomato_early_blight"])
                provider = "offline-leaf-fixture-fallback"
            elif "borer" in fname:
                raw = dict(DEMO_LEAF_FIXTURES["tomato_fruit_borer"])
                provider = "offline-leaf-fixture-fallback"
            else:
                raw = dict(DEMO_LEAF_FIXTURES["unclear_leaf"])
                provider = "uncertainty-safe-fallback"
    elif symptom_notes:
        text = symptom_notes.lower()
        if "paddy" in text or "rice" in text or "blast" in text or "ಭತ್ತ" in text:
            raw = dict(DEMO_LEAF_FIXTURES["paddy_blast"])
        elif "cotton" in text or "aphid" in text or "jassid" in text or "curl" in text or "ಹತ್ತಿ" in text or "ಹೇನು" in text:
            raw = dict(DEMO_LEAF_FIXTURES["cotton_aphids"])
        elif "chilli" in text or "ಮೆಣಸಿನ" in text or "cercospora" in text or "spot" in text or "ಚುಕ್ಕೆ" in text:
            raw = dict(DEMO_LEAF_FIXTURES["chilli_cercospora"])
        elif "blight" in text or "ಅಂಗಮಾರಿ" in text or "ring" in text:
            raw = dict(DEMO_LEAF_FIXTURES["tomato_early_blight"])
        elif "borer" in text or "hole" in text or "ಹುಳು" in text:
            raw = dict(DEMO_LEAF_FIXTURES["tomato_fruit_borer"])
        else:
            raw = dict(DEMO_LEAF_FIXTURES["unclear_leaf"])
        provider = "symptom-text-assistant"
    else:
        raw = dict(DEMO_LEAF_FIXTURES["unclear_leaf"])

    identifiable = bool(raw.get("identifiable")) and bool(raw.get("candidates"))
    status = "CANDIDATES_FOUND" if identifiable else "UNABLE_TO_IDENTIFY"

    cleaned_hint = None if (crop_hint or "").lower() in {"", "auto", "auto-detect", "other"} else crop_hint
    kn_map = {
        "chilli": "ಮೆಣಸಿನಕಾಯಿ",
        "tomato": "ಟೊಮೆಟೊ",
        "paddy": "ಭತ್ತ",
        "cotton": "ಹತ್ತಿ",
        "potato": "ಆಲೂಗಡ್ಡೆ",
        "banana": "ಬಾಳೆ",
        "mango": "ಮಾವು",
    }
    return {
        "status": status,
        "provider": provider,
        "is_demo_sample": is_demo_sample,
        "is_assistive_only": True,
        "crop_guess": raw.get("crop_guess") or cleaned_hint,
        "crop_guess_kn": raw.get("crop_guess_kn") or (kn_map.get((cleaned_hint or "").lower()) if cleaned_hint else None),
        "affected_part_observed": raw.get("affected_part_observed") or "Leaf / Plant tissue",
        "candidates": raw.get("candidates", [])[:2],
        "confirmation_questions": raw.get("confirmation_questions", []),
        "uncertainty_reason_en": raw.get("uncertainty_reason_en"),
        "uncertainty_reason_kn": raw.get("uncertainty_reason_kn"),
        "disclaimer_en": (
            "AI assistive check only — NOT a confirmed diagnosis. Confirm crop, affected plant parts, "
            "and check exact pesticide formulation against verified CIB&RC records next."
        ),
        "disclaimer_kn": (
            "ಇದು AI ಸಹಾಯಕ ಸೂಚನೆ ಮಾತ್ರ — ಅಂತಿಮ ರೋಗನಿರ್ಣಯವಲ್ಲ. ಬೆಳೆ ಮತ್ತು ಲಕ್ಷಣಗಳನ್ನು ದೃಢೀಕರಿಸಿ "
            "ನಂತರ ನಿಖರವಾದ ಔಷಧಿ ಸೂತ್ರವನ್ನು ಪರಿಶೀಲಿಸಿ."
        ),
        "benchmark_context": BENCHMARK_METADATA,
    }


def evaluate_target_class_mismatch(
    target_category: Optional[str],
    active_ingredients: list[str],
    product_name: str,
) -> Optional[dict]:
    """Flag obvious chemical-class vs target mismatches (e.g. Insecticide bottle scanned for Fungal Leaf Spot)."""
    if not target_category:
        return None
    cat = target_category.lower()
    joined = f"{product_name} {' '.join(active_ingredients)}".lower()

    is_insecticide = any(k in joined for k in ("chlorantraniliprole", "coragen", "imidacloprid", "confidor", "monocrotophos", "emamectin", "thiamethoxam", "actara"))
    is_fungicide = any(k in joined for k in ("mancozeb", "dithane", "carbendazim", "saaf", "azoxystrobin", "copper", "blitox", "metalaxyl", "ridomil"))

    if "fungal" in cat and is_insecticide:
        return {
            "mismatch": True,
            "severity": "HIGH",
            "title_en": "Target Type Mismatch: Fungal Leaf Problem vs Insecticide Bottle",
            "title_kn": "ಗುರಿ ಹೊಂದಾಣಿಕೆ ತಪ್ಪು: ಶಿಲೀಂಧ್ರ ರೋಗಕ್ಕೆ ಕೀಟನಾಶಕ ಬಾಟಲಿ",
            "message_en": (
                f"Your leaf check points to a Fungal disease ({target_category}), whereas {product_name} is an Insecticide. "
                "Spraying an insecticide will not cure a fungal leaf spot."
            ),
            "message_kn": (
                f"ಎಲೆಯ ಪರೀಕ್ಷೆಯು ಶಿಲೀಂಧ್ರ ರೋಗವನ್ನು ಸೂಚಿಸುತ್ತಿದೆ, ಆದರೆ {product_name} ಕೀಟನಾಶಕವಾಗಿದೆ. "
                "ಇದನ್ನು ಸಿಂಪಡಿಸುವುದರಿಂದ ಶಿಲೀಂಧ್ರ ರೋಗ ವಾಸಿಯಾಗುವುದಿಲ್ಲ."
            ),
        }

    if "insect" in cat and is_fungicide:
        return {
            "mismatch": True,
            "severity": "HIGH",
            "title_en": "Target Type Mismatch: Insect Pest vs Fungicide Bottle",
            "title_kn": "ಗುರಿ ಹೊಂದಾಣಿಕೆ ತಪ್ಪು: ಕೀಟದ ಹಾನಿಗೆ ಶಿಲೀಂಧ್ರನಾಶಕ ಬಾಟಲಿ",
            "message_en": (
                f"Your crop check points to an Insect Pest ({target_category}), whereas {product_name} is a Fungicide. "
                "Verify an approved insecticide instead."
            ),
            "message_kn": (
                f"ಬೆಳೆ ಪರೀಕ್ಷೆಯು ಕೀಟದ ಹಾನಿಯನ್ನು ಸೂಚಿಸುತ್ತಿದೆ, ಆದರೆ {product_name} ಶಿಲೀಂಧ್ರನಾಶಕವಾಗಿದೆ. "
                "ದಯವಿಟ್ಟು ಸೂಕ್ತ ಕೀಟನಾಶಕವನ್ನು ಪರಿಶೀಲಿಸಿ."
            ),
        }

    if "abiotic" in cat or "nutrient" in cat:
        return {
            "mismatch": True,
            "severity": "MEDIUM",
            "title_en": "Possible Non-Pest / Nutrient Problem — Pesticide May Not Be Needed",
            "title_kn": "ಕೀಟವಲ್ಲದ / ಪೋಷಕಾಂಶದ ಸಮಸ್ಯೆ ಇರಬಹುದು — ಔಷಧಿ ಅಗತ್ಯವಿಲ್ಲದಿರಬಹುದು",
            "message_en": "If symptoms match nutrient deficiency or abiotic stress, avoid unnecessary pesticide spraying and consult KVK.",
            "message_kn": "ಇದು ಪೋಷಕಾಂಶ ಕೊರತೆಯಾಗಿದ್ದರೆ ಅನಗತ್ಯ ಔಷಧಿ ಸಿಂಪಡಿಸದೆ KVK ಸಲಹೆ ಪಡೆಯಿರಿ.",
        }

    return None
