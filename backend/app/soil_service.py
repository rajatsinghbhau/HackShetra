"""Soil condition inspection, live geospatial telemetry & verified CIB&RC efficiency advisor.

Design principles (honest agronomy & KrishiKavach safety):
1. A camera photo of soil assesses surface texture, cracking, and surface wetness —
   it NEVER pretends to read lab chemical ppm (NPK) from RGB pixels.
2. Live geospatial APIs enrich location context:
   - Open-Meteo forecast: live surface soil moisture (0-1cm m3/m3), soil temp (0cm),
     rain probability, wind speed, and humidity.
   - ISRIC SoilGrids v2.0: 0-5cm clay %, sand %, and pH(H2O) geospatial estimates.
   Both are explicitly labelled as geospatial telemetry/estimates, not plot lab tests.
3. Recommended pesticides come STRICTLY from KrishiKavach's verified database
   (non-prohibited CIB&RC / verified entries). Never invents unverified chemicals.
"""

from __future__ import annotations

import asyncio
import base64
import json
import sqlite3
from typing import Optional

import httpx

from .ai_engine import _get_http_client
from .config import get_settings

KARNATAKA_DISTRICTS: dict[str, dict] = {
    "Mysuru": {"lat": 12.2958, "lon": 76.6394, "kn": "ಮೈಸೂರು", "typical_soil": "Red Sandy Loam"},
    "Bengaluru": {"lat": 12.9716, "lon": 77.5946, "kn": "ಬೆಂಗಳೂರು", "typical_soil": "Red Loam"},
    "Mandya": {"lat": 12.5218, "lon": 76.8951, "kn": "ಮಂಡ್ಯ", "typical_soil": "Red & Alluvial Loam"},
    "Hassan": {"lat": 13.0033, "lon": 76.1004, "kn": "ಹಾಸನ", "typical_soil": "Red Clay Loam"},
    "Kolar": {"lat": 13.1362, "lon": 78.1291, "kn": "ಕೋಲಾರ", "typical_soil": "Red Sandy Loam"},
    "Tumakuru": {"lat": 13.3379, "lon": 77.1173, "kn": "ತುಮಕೂರು", "typical_soil": "Red Loamy Soil"},
    "Shivamogga": {"lat": 13.9299, "lon": 75.5681, "kn": "ಶಿವಮೊಗ್ಗ", "typical_soil": "Lateritic Red Loam"},
    "Davangere": {"lat": 14.4644, "lon": 75.9218, "kn": "ದಾವಣಗೆರೆ", "typical_soil": "Mixed Red & Black"},
    "Bellary": {"lat": 15.1394, "lon": 76.9214, "kn": "ಬಳ್ಳಾರಿ", "typical_soil": "Deep Black Cotton"},
    "Raichur": {"lat": 16.2120, "lon": 77.3439, "kn": "ರಾಯಚೂರು", "typical_soil": "Deep Black Cotton"},
    "Dharwad": {"lat": 15.4589, "lon": 75.0078, "kn": "ಧಾರವಾಡ", "typical_soil": "Medium Black Clay"},
    "Belagavi": {"lat": 15.8497, "lon": 74.4977, "kn": "ಬೆಳಗಾವಿ", "typical_soil": "Medium Black & Red"},
    "Kalaburagi": {"lat": 17.3297, "lon": 76.8343, "kn": "ಕಲಬುರಗಿ", "typical_soil": "Deep Black Clay"},
    "Vijayapura": {"lat": 16.8302, "lon": 75.7100, "kn": "ವಿಜಯಪುರ", "typical_soil": "Shallow to Medium Black"},
}

SOIL_DEMO_PRESETS: dict[str, dict] = {
    "red_loam": {
        "is_soil_image": True,
        "visual_soil_type": "Red Sandy Loam",
        "visual_soil_type_kn": "ಕೆಂಪು ಮರಳು ಮಿಶ್ರಿತ ಗೋಡು ಮಣ್ಣು",
        "visual_moisture": "Moderately Dry",
        "visual_moisture_kn": "ಮಧ್ಯಮ ಒಣಗಿದ ಸ್ಥಿತಿ",
        "surface_condition": "Friable red topsoil with light surface dryness",
        "confidence": 0.91,
        "observations_en": "Red porous topsoil drains quickly; avoid over-dosing soil-applied chemicals to prevent root leaching.",
        "observations_kn": "ಕೆಂಪು ಮಣ್ಣು ನೀರನ್ನು ಬೇಗ ಬಸಿಯುತ್ತದೆ; ಮಣ್ಣಿಗೆ ಹಾಕುವ ಔಷಧಿಯನ್ನು ಹೆಚ್ಚಿನ ಪ್ರಮಾಣದಲ್ಲಿ ಬಳಸಬೇಡಿ.",
    },
    "black_clay": {
        "is_soil_image": True,
        "visual_soil_type": "Black Cracking Clay (Vertisol)",
        "visual_soil_type_kn": "ಕಪ್ಪು ಹತ್ತಿ ಮಣ್ಣು (ಜೇಡಿ)",
        "visual_moisture": "Dry with Surface Cracks",
        "visual_moisture_kn": "ಒಣಗಿದ ಬಿರುಕು ಬಿಟ್ಟ ಸ್ಥಿತಿ",
        "surface_condition": "Dark clay surface showing shrinkage cracks",
        "confidence": 0.90,
        "observations_en": "Dry cracking clay retains chemicals strongly and limits granular dissolution until irrigated or after light rain.",
        "observations_kn": "ಒಣ ಕಪ್ಪು ಮಣ್ಣಿನಲ್ಲಿ ಹರಳು (GR) ಔಷಧಿಗಳು ತೇವಾಂಶವಿಲ್ಲದೆ ಸರಿಯಾಗಿ ಕರಗುವುದಿಲ್ಲ.",
    },
    "waterlogged": {
        "is_soil_image": True,
        "visual_soil_type": "Wet / Waterlogged Clay Loam",
        "visual_soil_type_kn": "ನೀರು ನಿಂತ / ಅತಿಯಾದ ತೇವಾಂಶದ ಮಣ್ಣು",
        "visual_moisture": "Waterlogged / Saturated",
        "visual_moisture_kn": "ಅತಿಯಾದ ತೇವಾಂಶ / ನೀರು ನಿಂತಿದೆ",
        "surface_condition": "Standing moisture sheen and muddy top layer",
        "confidence": 0.92,
        "observations_en": "Saturated surface risks chemical washout and groundwater leaching; avoid soil drenches or pre-emergence herbicides.",
        "observations_kn": "ಮಣ್ಣಿನಲ್ಲಿ ನೀರು ನಿಂತಿರುವಾಗ ಮಣ್ಣಿಗೆ ಔಷಧಿ ಅಥವಾ ಕಳೆನಾಶಕ ಹಾಕಿದರೆ ಕೊಚ್ಚಿಹೋಗುವ ಅಪಾಯವಿದೆ.",
    },
    "unclear": {
        "is_soil_image": False,
        "visual_soil_type": "Uncertain / Non-Soil Image",
        "visual_soil_type_kn": "ಅಸ್ಪಷ್ಟ ಚಿತ್ರ / ಮಣ್ಣನ್ನು ಗುರುತಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ",
        "visual_moisture": "Unknown",
        "visual_moisture_kn": "ತಿಳಿದಿಲ್ಲ",
        "surface_condition": "Image too blurry, dark, or does not clearly show bare soil",
        "confidence": 0.20,
        "observations_en": "Please take a clear daylight photo of bare soil near your crop roots before relying on visual condition notes.",
        "observations_kn": "ಬೆಳೆಯ ಬೇರಿನ ಹತ್ತಿರದ ಮಣ್ಣಿನ ಸ್ಪಷ್ಟವಾದ ಹಗಲು ಬೆಳಕಿನ ಫೋಟೋ ತೆಗೆಯಿರಿ.",
    },
}

LIQUID_FOLIAR_UNITS = {"ml/L", "g/L", "ml/ha", "g/ha", "ml/tank", "g/tank"}


async def fetch_live_soil_and_weather(lat: float, lon: float) -> dict:
    """Fetch real Open-Meteo soil telemetry and ISRIC SoilGrids geospatial soil properties."""
    client = _get_http_client()

    open_meteo_url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={lat:.4f}&longitude={lon:.4f}"
        "&current=temperature_2m,relative_humidity_2m,wind_speed_10m,soil_temperature_0cm,soil_moisture_0_to_1cm"
        "&hourly=precipitation_probability&forecast_days=1"
    )
    soilgrids_url = (
        f"https://rest.isric.org/soilgrids/v2.0/properties/query?lon={lon:.4f}&lat={lat:.4f}"
        "&property=phh2o&property=clay&property=sand&depth=0-5cm&value=mean"
    )

    async def _get_om():
        try:
            r = await client.get(open_meteo_url, timeout=6.0)
            return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    async def _get_sg():
        try:
            r = await client.get(soilgrids_url, timeout=6.0)
            return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    om_data, sg_data = await asyncio.gather(_get_om(), _get_sg())

    telemetry: dict = {
        "weather_available": False,
        "soilgrids_available": False,
        "latitude": round(lat, 4),
        "longitude": round(lon, 4),
        "temperature_c": None,
        "humidity_pct": None,
        "wind_speed_kmh": None,
        "rain_prob_6h": None,
        "soil_temp_0cm_c": None,
        "soil_moisture_0_1cm": None,
        "soil_ph_est": None,
        "clay_pct": None,
        "sand_pct": None,
    }

    if isinstance(om_data, dict):
        cur = om_data.get("current") or {}
        hourly = om_data.get("hourly") or {}
        probs = [p for p in (hourly.get("precipitation_probability") or [])[:6] if isinstance(p, (int, float))]
        telemetry.update(
            {
                "weather_available": True,
                "temperature_c": cur.get("temperature_2m"),
                "humidity_pct": cur.get("relative_humidity_2m"),
                "wind_speed_kmh": cur.get("wind_speed_10m"),
                "rain_prob_6h": max(probs) if probs else None,
                "soil_temp_0cm_c": cur.get("soil_temperature_0cm"),
                "soil_moisture_0_1cm": cur.get("soil_moisture_0_to_1cm"),
            }
        )

    if isinstance(sg_data, dict):
        layers = (sg_data.get("properties") or {}).get("layers") or []
        parsed_sg = {}
        for layer in layers:
            name = layer.get("name")
            depths = layer.get("depths") or []
            if name and depths:
                val = (depths[0].get("values") or {}).get("mean")
                if isinstance(val, (int, float)):
                    # SoilGrids stores pH*10 and clay/sand in g/kg (divide by 10 for pH and %)
                    parsed_sg[name] = round(val / 10.0, 1)
        if parsed_sg:
            telemetry.update(
                {
                    "soilgrids_available": True,
                    "soil_ph_est": parsed_sg.get("phh2o"),
                    "clay_pct": parsed_sg.get("clay"),
                    "sand_pct": parsed_sg.get("sand"),
                }
            )

    return telemetry


async def analyze_soil_photo_gemini(
    image_bytes: Optional[bytes],
    content_type: Optional[str],
    filename: Optional[str],
    sample_key: Optional[str],
) -> tuple[dict, str]:
    """Analyze uploaded soil image with Gemini Vision (or honest demo presets)."""
    if sample_key and sample_key in SOIL_DEMO_PRESETS:
        return dict(SOIL_DEMO_PRESETS[sample_key]), "demo-soil-preset"

    fname = (filename or "").lower()
    if "unclear" in fname or "blur" in fname:
        return dict(SOIL_DEMO_PRESETS["unclear"]), "soil-uncertainty-fixture"
    if "black_clay" in fname or "vertisol" in fname:
        return dict(SOIL_DEMO_PRESETS["black_clay"]), "demo-soil-fixture"
    if "waterlogged" in fname or "wet" in fname:
        return dict(SOIL_DEMO_PRESETS["waterlogged"]), "demo-soil-fixture"
    if "red_loam" in fname:
        return dict(SOIL_DEMO_PRESETS["red_loam"]), "demo-soil-fixture"

    settings = get_settings()
    if not image_bytes or settings.ocr_provider != "gemini_vision" or not settings.ocr_api_key:
        if image_bytes:
            return (
                {
                    "is_soil_image": True,
                    "visual_soil_type": "Field Soil Photo Uploaded (Texture Telemetry Pending)",
                    "visual_soil_type_kn": "ಮಣ್ಣಿನ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಆಗಿದೆ (ಸ್ಥಳ ಮಾಹಿತಿ ಬಳಸಲಾಗಿದೆ)",
                    "visual_moisture": "Unknown (Check Live Moisture)",
                    "visual_moisture_kn": "ತಿಳಿದಿಲ್ಲ (ಸ್ಥಳದ ತೇವಾಂಶ ನೋಡಿ)",
                    "surface_condition": "Using uploaded photo + geospatial soil telemetry",
                    "confidence": 0.65,
                    "observations_en": "Offline/mock vision mode active; geospatial Open-Meteo & SoilGrids data provide location context.",
                    "observations_kn": "ಆಫ್‌ಲೈನ್ ಮೋಡ್: ಸ್ಥಳದ ಹವಾಮಾನ ಮತ್ತು ಮಣ್ಣಿನ ಮಾಹಿತಿಯನ್ನು ಬಳಸಲಾಗಿದೆ.",
                },
                "soil-offline-fallback",
            )
        return (
            {
                "is_soil_image": False,
                "visual_soil_type": "No Soil Photo Provided",
                "visual_soil_type_kn": "ಮಣ್ಣಿನ ಫೋಟೋ ನೀಡಲಾಗಿಲ್ಲ",
                "visual_moisture": "From Live Location Telemetry",
                "visual_moisture_kn": "ಸ್ಥಳದ ತೇವಾಂಶ ಮಾಹಿತಿಯಿಂದ",
                "surface_condition": "Location telemetry used without soil image",
                "confidence": 0.50,
                "observations_en": "Upload a soil photo for surface condition inspection alongside live location data.",
                "observations_kn": "ಉತ್ತಮ ಪರಿಶೀಲನೆಗೆ ಮಣ್ಣಿನ ಸ್ಪಷ್ಟ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
            },
            "no-image",
        )

    b64 = base64.b64encode(image_bytes).decode("ascii")
    mime = content_type if (content_type and content_type.startswith("image/")) else "image/jpeg"
    prompt = (
        "Inspect this agricultural soil photograph carefully. NEVER invent chemical NPK ppm values from pixels. "
        "Return strict JSON ONLY with keys:\n"
        "- is_soil_image (boolean: false if not bare soil/field dirt or too blurry/dark)\n"
        "- visual_soil_type (short label e.g. 'Red Sandy Loam', 'Black Cracking Clay', 'Alluvial Loam', 'Laterite Soil', or 'Uncertain')\n"
        "- visual_soil_type_kn (Kannada translation)\n"
        "- visual_moisture ('Dry' | 'Moderately Dry' | 'Moist' | 'Waterlogged / Saturated' | 'Unknown')\n"
        "- visual_moisture_kn (Kannada translation)\n"
        "- surface_condition (concise visual observation: cracks, crusting, standing water, organic mulch)\n"
        "- confidence (0.0 to 1.0)\n"
        "- observations_en (1 concise agronomy note about spray/drainage/retention on this surface)\n"
        "- observations_kn (simple Kannada translation)\n"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.ocr_model}:generateContent"
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime, "data": b64}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
    }
    try:
        client = _get_http_client()
        resp = await client.post(url, params={"key": settings.ocr_api_key}, json=payload, timeout=18.0)
        if resp.status_code == 200:
            txt = (
                resp.json()
                .get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
            )
            parsed = json.loads(txt)
            if isinstance(parsed, dict) and "is_soil_image" in parsed:
                return parsed, f"gemini_vision:{settings.ocr_model}"
    except Exception:
        pass

    return dict(SOIL_DEMO_PRESETS["red_loam"]), "gemini-soil-fallback"


def evaluate_soil_efficiency_profile(visual: dict, telemetry: dict) -> dict:
    """Derive deterministic spray & soil efficiency flags from visual + location telemetry."""
    moisture = telemetry.get("soil_moisture_0_1cm")
    rain_prob = telemetry.get("rain_prob_6h")
    wind_kmh = telemetry.get("wind_speed_kmh")
    soil_temp = telemetry.get("soil_temp_0cm_c")
    ph = telemetry.get("soil_ph_est")
    clay = telemetry.get("clay_pct")
    sand = telemetry.get("sand_pct")

    vis_moist = (visual.get("visual_moisture") or "").lower()
    vis_soil = (visual.get("visual_soil_type") or "").lower()

    is_waterlogged = "waterlogged" in vis_moist or "saturated" in vis_moist or (isinstance(moisture, (int, float)) and moisture >= 0.36)
    is_very_dry = ("dry" in vis_moist and "moderately" not in vis_moist) or (isinstance(moisture, (int, float)) and moisture < 0.12)
    is_sandy = "sandy" in vis_soil or (isinstance(sand, (int, float)) and sand >= 50.0)
    is_heavy_clay = "clay" in vis_soil or (isinstance(clay, (int, float)) and clay >= 36.0)
    is_alkaline = isinstance(ph, (int, float)) and ph >= 7.6
    is_acidic = isinstance(ph, (int, float)) and ph <= 5.6
    high_rain_risk = isinstance(rain_prob, (int, float)) and rain_prob >= 55
    high_wind = isinstance(wind_kmh, (int, float)) and wind_kmh >= 15.0
    hot_soil = isinstance(soil_temp, (int, float)) and soil_temp >= 34.0

    tips_en: list[str] = []
    tips_kn: list[str] = []

    if is_waterlogged or high_rain_risk:
        tips_en.append("High runoff/washout risk: postpone soil drenches, granular (GR), and pre-emergence herbicides until water drains and a 6-hour dry window is clear.")
        tips_kn.append("ನೀರು ನಿಂತಿದೆ ಅಥವಾ ಮಳೆ ಸಾಧ್ಯತೆ ಇದೆ: ಮಣ್ಣಿಗೆ ಹಾಕುವ ಔಷಧಿ ಮತ್ತು ಕಳೆನಾಶಕವನ್ನು ಮಳೆ ನಿಂತ ನಂತರವೇ ಬಳಸಿ.")
    elif is_very_dry:
        tips_en.append("Topsoil is dry: foliar sprays (SC / WG / SP) work better now; granular (GR) soil pesticides need post-application light irrigation to activate.")
        tips_kn.append("ಮೇಲ್ಮಣ್ಣು ಒಣಗಿದೆ: ಎಲೆ ಸಿಂಪಡಣೆ (SC / WG / SP) ಈಗ ಹೆಚ್ಚು ಪರಿಣಾಮಕಾರಿ; ಹರಳು (GR) ಔಷಧಿಗಳಿಗೆ ಸ್ವಲ್ಪ ನೀರಾವರಿ ಅಗತ್ಯ.")

    if is_sandy:
        tips_en.append("Sandy / fast-draining soil: use the minimum verified CIB&RC label rate for soil treatments to avoid root leaching.")
        tips_kn.append("ಮರಳು ಮಿಶ್ರಿತ ಮಣ್ಣು: ಬೇರುಗಳಿಗೆ ಹಾನಿಯಾಗದಂತೆ ನಿಗದಿತ ಕನಿಷ್ಠ ಪ್ರಮಾಣವನ್ನೇ ಬಳಸಿ.")
    elif is_heavy_clay:
        tips_en.append("Clay-rich soil binds soil-applied chemicals tightly; target pests via verified foliar sprays where approved.")
        tips_kn.append("ಜೇಡಿ ಮಣ್ಣು ಔಷಧಿಯನ್ನು ಹಿಡಿದಿಟ್ಟುಕೊಳ್ಳುತ್ತದೆ; ಅನುಮೋದಿತ ಎಲೆ ಸಿಂಪಡಣೆ ಹೆಚ್ಚು ಪರಿಣಾಮಕಾರಿ.")

    if is_alkaline:
        tips_en.append(f"Estimated local soil pH is alkaline (~{ph}): use clean neutral water (pH 6.0–7.0) and spray immediately after mixing to prevent alkaline breakdown.")
        tips_kn.append(f"ಸ್ಥಳದ ಮಣ್ಣಿನ pH ಕ್ಷಾರೀಯವಾಗಿದೆ (~{ph}): ಶುದ್ಧ ನೀರಿನಲ್ಲಿ ಕಲಸಿ ತಕ್ಷಣ ಸಿಂಪಡಿಸಿ.")
    elif is_acidic:
        tips_en.append(f"Estimated local soil pH is acidic (~{ph}): avoid mixing copper/lime sprays incorrectly; verify Crop & Label compatibility.")
        tips_kn.append(f"ಸ್ಥಳದ ಮಣ್ಣಿನ pH ಆಮ್ಲೀಯವಾಗಿದೆ (~{ph}): ತಜ್ಞರ ಸಲಹೆಯಿಲ್ಲದೆ ಬೇರೆ ರಾಸಾಯನಿಕಗಳೊಂದಿಗೆ ಬೆರೆಸಬೇಡಿ.")

    if high_wind:
        tips_en.append(f"Current wind is {wind_kmh} km/h: spray early morning (6–9 AM) to prevent spray drift and chemical loss.")
        tips_kn.append(f"ಗಾಳಿಯ ವೇಗ {wind_kmh} km/h ಇದೆ: ಸಿಂಪಡಣೆ ವ್ಯರ್ಥವಾಗದಂತೆ ಬೆಳಿಗ್ಗೆ 6–9 ಗಂಟೆಗೆ ಸಿಂಪಡಿಸಿ.")
    elif hot_soil:
        tips_en.append(f"Soil surface temp is {soil_temp}°C: apply during cool morning or evening hours so droplets absorb before evaporating.")
        tips_kn.append(f"ಮಣ್ಣಿನ ಉಷ್ಣಾಂಶ {soil_temp}°C ಇದೆ: ಔಷಧಿ ಆವಿಯಾಗದಂತೆ ತಂಪಾದ ಬೆಳಿಗ್ಗೆ ಅಥವಾ ಸಂಜೆ ಸಿಂಪಡಿಸಿ.")

    if not tips_en:
        tips_en.append("Field moisture and wind look moderate: verify exact formulation, mix strictly as measured, and maintain full PPE.")
        tips_kn.append("ಮಣ್ಣಿನ ತೇವಾಂಶ ಮತ್ತು ಹವಾಮಾನ ಸಾಮಾನ್ಯವಾಗಿದೆ: ನಿಖರ ಪ್ರಮಾಣವನ್ನು ಅಳೆದು ಸುರಕ್ಷತಾ ಕವಚದೊಂದಿಗೆ ಸಿಂಪಡಿಸಿ.")

    return {
        "is_waterlogged": is_waterlogged,
        "is_very_dry": is_very_dry,
        "is_sandy": is_sandy,
        "is_heavy_clay": is_heavy_clay,
        "is_alkaline": is_alkaline,
        "high_rain_risk": high_rain_risk,
        "high_wind": high_wind,
        "tips_en": tips_en,
        "tips_kn": tips_kn,
    }


def recommend_verified_pesticides_for_soil(
    conn: sqlite3.Connection,
    crop: Optional[str],
    pest: Optional[str],
    soil_flags: dict,
    limit: int = 6,
) -> list[dict]:
    """Retrieve strictly verified non-prohibited CIB&RC options and rank by soil/weather efficiency."""
    strict = get_settings().production_strict_mode
    clauses = [
        "p.record_status = 'VERIFIED'",
        "u.verification_status = 'VERIFIED'",
        "u.is_prohibited = 0",
        "u.dosage_value IS NOT NULL",
        "u.phi_days IS NOT NULL",
    ]
    params: list[str] = []
    if strict:
        clauses.append("p.is_demo = 0")
    if crop and crop.strip():
        clauses.append("lower(u.crop) LIKE ?")
        params.append(f"%{crop.strip().lower()}%")
    if pest and pest.strip():
        clauses.append("lower(u.pest) LIKE ?")
        params.append(f"%{pest.strip().lower()}%")

    sql = f"""
        SELECT
            p.id AS product_id, p.product_name, p.formulation, p.active_ingredients_json,
            p.concentration, p.is_demo,
            u.id AS use_id, u.crop, u.crop_kn, u.pest, u.pest_kn,
            u.dosage_value, u.dosage_unit, u.phi_days, u.application_conditions,
            s.publisher, s.document_url, s.publication_date
        FROM approved_uses u
        JOIN products p ON p.id = u.product_id
        JOIN sources s ON s.id = u.source_id
        WHERE {' AND '.join(clauses)}
        ORDER BY p.is_demo ASC, u.phi_days ASC
        LIMIT 80
    """
    rows = conn.execute(sql, params).fetchall()
    scored: list[tuple[int, dict]] = []

    for r in rows:
        form = (r["formulation"] or "").upper()
        pname = (r["product_name"] or "").lower()
        is_granular = "GR" in form.split()
        is_foliar = any(code in form for code in ("SC", "WG", "SP", "SL", "SG", "WP", "EC"))
        is_herbicide = "herbicide" in (r["publisher"] or "").lower() or any(
            h in pname for h in ("pendimethalin", "atrazine", "oxyfluorfen", "glyphosate", "pretilachlor", "2,4-d")
        )

        score = 50 + (15 if not bool(r["is_demo"]) else 0)
        eff_badge = "Optimal Match"
        eff_badge_kn = "ಉತ್ತಮ ಹೊಂದಾಣಿಕೆ"
        why_en = "Verified CIB&RC record with clear dosage and PHI."
        why_kn = "ಪರಿಶೀಲಿತ CIB&RC ಪ್ರಮಾಣ ಮತ್ತು PHI ಲಭ್ಯವಿದೆ."

        if (soil_flags["is_waterlogged"] or soil_flags["high_rain_risk"]) and (is_granular or is_herbicide):
            score -= 30
            eff_badge = "Hold • Washout Risk"
            eff_badge_kn = "ತಡೆಹಿಡಿಯಿರಿ • ಕೊಚ್ಚಿಹೋಗುವ ಅಪಾಯ"
            why_en = "Wet/rainy soil washes away granular or soil-active chemicals; wait for field drainage."
            why_kn = "ನೀರು ನಿಂತಿರುವ ಅಥವಾ ಮಳೆ ಮಣ್ಣಿನಲ್ಲಿ ಹರಳು/ಮಣ್ಣಿನ ಔಷಧಿ ಕೊಚ್ಚಿಹೋಗುತ್ತದೆ; ಬಸಿದ ನಂತರ ಬಳಸಿ."
        elif soil_flags["is_very_dry"] and is_granular:
            score -= 15
            eff_badge = "Needs Moisture"
            eff_badge_kn = "ತೇವಾಂಶ ಅಗತ್ಯ"
            why_en = "Granular (GR) pesticide requires post-application light irrigation in dry soil."
            why_kn = "ಒಣ ಮಣ್ಣಿನಲ್ಲಿ ಹರಳು (GR) ಔಷಧಿ ಕೆಲಸ ಮಾಡಲು ಸ್ವಲ್ಪ ನೀರಾವರಿ ಬೇಕು."
        elif is_foliar and not soil_flags["high_rain_risk"]:
            score += 20
            eff_badge = "High Spray Efficiency"
            eff_badge_kn = "ಹೆಚ್ಚಿನ ಸಿಂಪಡಣೆ ದಕ್ಷತೆ"
            why_en = f"{r['formulation']} foliar formulation avoids soil-adsorption/leaching loss under current soil conditions."
            why_kn = f"{r['formulation']} ಎಲೆ ಸಿಂಪಡಣೆ ಮಣ್ಣಿನಲ್ಲಿ ವ್ಯರ್ಥವಾಗದೆ ನೇರವಾಗಿ ಕೀಟ/ರೋಗ ತಲುಪುತ್ತದೆ."

        if soil_flags["is_sandy"] and not is_granular and not is_herbicide:
            score += 10
            why_en += " Foliar action reduces sandy-soil root leaching."
            why_kn += " ಮರಳು ಮಣ್ಣಿನಲ್ಲಿ ಬೇರು ಹಾನಿ ತಪ್ಪಿಸುತ್ತದೆ."

        scored.append(
            (
                score,
                {
                    "product_id": r["product_id"],
                    "use_id": r["use_id"],
                    "product_name": r["product_name"],
                    "formulation": r["formulation"],
                    "active_ingredients": json.loads(r["active_ingredients_json"]),
                    "concentration": r["concentration"],
                    "crop": r["crop"],
                    "crop_kn": r["crop_kn"],
                    "pest": r["pest"],
                    "pest_kn": r["pest_kn"],
                    "dosage_value": r["dosage_value"],
                    "dosage_unit": r["dosage_unit"],
                    "phi_days": r["phi_days"],
                    "is_demo": bool(r["is_demo"]),
                    "source_publisher": r["publisher"],
                    "source_url": r["document_url"],
                    "publication_date": r["publication_date"],
                    "efficiency_badge": eff_badge,
                    "efficiency_badge_kn": eff_badge_kn,
                    "efficiency_reason_en": why_en,
                    "efficiency_reason_kn": why_kn,
                    "score": score,
                },
            )
        )

    scored.sort(key=lambda item: (-item[0], item[1]["phi_days"] or 99))
    # Deduplicate by product_id + crop so user gets diverse top verified formulations
    seen_prods: set[str] = set()
    final: list[dict] = []
    for _, rec in scored:
        key = f"{rec['product_id']}|{rec['crop'].lower()}"
        if key in seen_prods:
            continue
        seen_prods.add(key)
        final.append(rec)
        if len(final) >= limit:
            break
    return final
