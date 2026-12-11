"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  CloudRain,
  Compass,
  Droplets,
  ImagePlus,
  Layers,
  Loader2,
  MapPin,
  ShieldCheck,
  Sparkles,
  Thermometer,
  Volume2,
  Wind,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { API_BASE, apiFetch } from "@/lib/api";
import { localizeCrop } from "@/lib/i18n";

interface DistrictItem {
  name: string;
  kn: string;
  lat: number;
  lon: number;
  typical_soil: string;
}

interface SoilRecommendation {
  product_id: string;
  use_id: string;
  product_name: string;
  formulation: string;
  active_ingredients: string[];
  concentration: string;
  crop: string;
  crop_kn: string;
  pest: string;
  pest_kn: string;
  dosage_value: number;
  dosage_unit: string;
  phi_days: number;
  is_demo: boolean;
  source_publisher: string;
  source_url: string;
  publication_date: string;
  efficiency_badge: string;
  efficiency_badge_kn: string;
  efficiency_reason_en: string;
  efficiency_reason_kn: string;
}

interface SoilAnalysisResult {
  location: {
    district: string;
    latitude: number;
    longitude: number;
    regional_baseline: string;
  };
  visual_assessment: {
    is_soil_image: boolean;
    visual_soil_type: string;
    visual_soil_type_kn: string;
    visual_moisture: string;
    visual_moisture_kn: string;
    surface_condition: string;
    confidence: number;
    observations_en: string;
    observations_kn: string;
    vision_provider: string;
  };
  telemetry: {
    weather_available: boolean;
    soilgrids_available: boolean;
    latitude: number;
    longitude: number;
    temperature_c: number | null;
    humidity_pct: number | null;
    wind_speed_kmh: number | null;
    rain_prob_6h: number | null;
    soil_temp_0cm_c: number | null;
    soil_moisture_0_1cm: number | null;
    soil_ph_est: number | null;
    clay_pct: number | null;
    sand_pct: number | null;
  };
  efficiency_profile: {
    is_waterlogged: boolean;
    is_very_dry: boolean;
    is_sandy: boolean;
    is_heavy_clay: boolean;
    is_alkaline: boolean;
    high_rain_risk: boolean;
    high_wind: boolean;
    tips_en: string[];
    tips_kn: string[];
  };
  verified_recommendations: SoilRecommendation[];
  scientific_disclaimer_en: string;
  scientific_disclaimer_kn: string;
}

const SOIL_SAMPLES = [
  { key: "red_loam", en: "Red Sandy Loam", kn: "ಕೆಂಪು ಮರಳು ಮಣ್ಣು" },
  { key: "black_clay", en: "Black Cracking Clay", kn: "ಕಪ್ಪು ಹತ್ತಿ ಮಣ್ಣು" },
  { key: "waterlogged", en: "Wet / Waterlogged", kn: "ನೀರು ನಿಂತ ಮಣ್ಣು" },
  { key: "unclear", en: "Blurry / Unclear", kn: "ಅಸ್ಪಷ್ಟ ಫೋಟೋ" },
];

const QUICK_CROPS = ["", "Tomato", "Cotton", "Rice (Paddy)", "Chilli", "Potato", "Grapes", "Groundnut", "Wheat"];

export function SoilCheckScreen() {
  const {
    lang,
    setScreen,
    setConfirmedProduct,
    setSelectedCrop,
    setSelectedPest,
    speakText,
    showToast,
  } = useApp();

  const fileInputRef = useRef<HTMLInputElement>(null);
  const [districts, setDistricts] = useState<DistrictItem[]>([]);
  const [district, setDistrict] = useState("Mysuru");
  const [coords, setCoords] = useState<{ lat: number; lon: number } | null>(null);
  const [gpsStatus, setGpsStatus] = useState<string>("");
  const [cropFilter, setCropFilter] = useState("Tomato");
  const [pestFilter, setPestFilter] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<SoilAnalysisResult | null>(null);

  useEffect(() => {
    apiFetch<{ districts: DistrictItem[] }>("/api/soil-districts")
      .then((res) => setDistricts(res.districts || []))
      .catch(() => {});
  }, []);

  const useCurrentGps = () => {
    if (typeof navigator === "undefined" || !navigator.geolocation) {
      showToast(lang === "kn" ? "GPS ಲಭ್ಯವಿಲ್ಲ — ಜಿಲ್ಲೆ ಆಯ್ಕೆಮಾಡಿ" : "GPS unavailable — pick a district.");
      return;
    }
    setGpsStatus(lang === "kn" ? "ಸ್ಥಳ ಪಡೆಯಲಾಗುತ್ತಿದೆ..." : "Locating GPS...");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({
          lat: Number(pos.coords.latitude.toFixed(4)),
          lon: Number(pos.coords.longitude.toFixed(4)),
        });
        setDistrict("Custom GPS");
        setGpsStatus(`${pos.coords.latitude.toFixed(3)}, ${pos.coords.longitude.toFixed(3)}`);
      },
      () => {
        setGpsStatus("");
        showToast(lang === "kn" ? "ಸ್ಥಳ ಅನುಮತಿ ನಿರಾಕರಿಸಲಾಗಿದೆ — ಜಿಲ್ಲೆ ಬಳಸಿ" : "GPS permission denied — using district preset.");
      },
      { timeout: 6000 }
    );
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setSelectedFile(f);
    setPreviewUrl(URL.createObjectURL(f));
    setResult(null);
  };

  const runAnalysis = async (sampleKey?: string) => {
    if (!selectedFile && !sampleKey) {
      showToast(lang === "kn" ? "ದಯವಿಟ್ಟು ಮಣ್ಣಿನ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಅಥವಾ ಮಾದರಿ ಆಯ್ಕೆಮಾಡಿ" : "Upload a soil photo or choose a sample preset.");
      return;
    }
    setLoading(true);
    try {
      const fd = new FormData();
      if (selectedFile && !sampleKey) fd.append("image", selectedFile);
      if (sampleKey) fd.append("sample_key", sampleKey);
      fd.append("district", district);
      if (coords) {
        fd.append("latitude", String(coords.lat));
        fd.append("longitude", String(coords.lon));
      }
      if (cropFilter.trim()) fd.append("crop", cropFilter.trim());
      if (pestFilter.trim()) fd.append("pest", pestFilter.trim());

      const resp = await fetch(`${API_BASE}/api/soil-analyze`, { method: "POST", body: fd });
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({ detail: "Soil analysis failed" }));
        throw new Error(err.detail || "Soil analysis failed");
      }
      const data = (await resp.json()) as SoilAnalysisResult;
      setResult(data);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Soil check failed");
    } finally {
      setLoading(false);
    }
  };

  const verifyRecommendedProduct = (rec: SoilRecommendation) => {
    setConfirmedProduct({
      productId: rec.product_id,
      productName: rec.product_name,
      formulation: rec.formulation,
      activeIngredients: rec.active_ingredients,
      concentration: rec.concentration,
      farmerConfirmed: true,
      isDemo: rec.is_demo,
      matchStatus: "EXACT_MATCH",
    });
    setSelectedCrop(rec.crop);
    setSelectedPest(rec.pest);
    setScreen("verify");
  };

  return (
    <div className="space-y-4 pb-4">
      {/* Header Card */}
      <div className="bg-white rounded-3xl p-4 border border-slate-200 shadow-sm space-y-3">
        <div className="flex items-center justify-between gap-2">
          <button
            type="button"
            onClick={() => setScreen("home")}
            className="inline-flex items-center gap-1.5 text-xs font-bold text-[#174D35] hover:underline"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>{lang === "kn" ? "ಮುಖಪುಟ" : "Home"}</span>
          </button>
          <span className="px-2.5 py-1 rounded-full bg-amber-50 border border-amber-200 text-amber-900 text-[10px] font-bold">
            {lang === "kn" ? "ಮಣ್ಣು ಮತ್ತು ಸ್ಥಳ ವಿಶ್ಲೇಷಣೆ" : "Soil + GPS Efficiency"}
          </span>
        </div>

        <div>
          <h1 className="text-lg font-extrabold text-[#111827] flex items-center gap-2">
            <Layers className="w-5 h-5 text-[#F97316]" />
            <span>{lang === "kn" ? "ಮಣ್ಣಿನ ಸ್ಥಿತಿ ಮತ್ತು ಔಷಧಿ ದಕ್ಷತೆ ಪರಿಶೀಲನೆ" : "Soil Photo & Location Pesticide Advisor"}</span>
          </h1>
          <p className="text-xs text-slate-600 mt-1 leading-relaxed">
            {lang === "kn"
              ? "ಮಣ್ಣಿನ ಫೋಟೋ ಮತ್ತು ನಿಮ್ಮ ಸ್ಥಳದ ತೇವಾಂಶ/ಹವಾಮಾನ ಡೇಟಾ ಪರಿಶೀಲಿಸಿ, ಪರಿಶೀಲಿತ CIB&RC ಔಷಧಿಗಳು ಹೇಗೆ ಹೆಚ್ಚು ಪರಿಣಾಮಕಾರಿಯಾಗಿರುತ್ತವೆ ಎಂದು ತಿಳಿಯಿರಿ."
              : "Upload a soil photo + location to inspect live moisture, pH/clay telemetry, and best verified CIB&RC spray formulations."}
          </p>
        </div>
      </div>

      {/* Step A: Soil Photo Upload + Quick Presets */}
      <div className="bg-white rounded-3xl p-4 border border-slate-200 shadow-sm space-y-3">
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs font-extrabold text-[#111827]">
            1. {lang === "kn" ? "ಮಣ್ಣಿನ ಫೋಟೋ ಸೇರಿಸಿ" : "Upload Bare Soil Photo"}
          </p>
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-[#F97316] text-white text-xs font-bold shadow-xs hover:bg-[#EA580C]"
          >
            <ImagePlus className="w-3.5 h-3.5" />
            <span>{lang === "kn" ? "ಫೋಟೋ ಆಯ್ಕೆಮಾಡಿ" : "Choose Photo"}</span>
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            onChange={handleFileChange}
            className="hidden"
          />
        </div>

        {previewUrl && (
          <div className="rounded-2xl overflow-hidden border border-slate-200 bg-slate-50">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={previewUrl} alt="Soil preview" className="w-full h-44 object-cover" />
          </div>
        )}

        <div>
          <p className="text-[11px] font-semibold text-slate-500 mb-1.5">
            {lang === "kn" ? "ತ್ವರಿತ ಪರೀಕ್ಷಾ ಮಣ್ಣಿನ ಮಾದರಿಗಳು:" : "1-Tap Soil Condition Presets:"}
          </p>
          <div className="grid grid-cols-2 gap-1.5">
            {SOIL_SAMPLES.map((s) => (
              <button
                key={s.key}
                type="button"
                onClick={() => runAnalysis(s.key)}
                disabled={loading}
                className="px-2.5 py-2 rounded-xl border border-slate-200 bg-slate-50 hover:bg-emerald-50 hover:border-emerald-200 text-left text-xs font-bold text-slate-800 transition-colors"
              >
                {lang === "kn" ? s.kn : s.en}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Step B: Location & Crop Target */}
      <div className="bg-white rounded-3xl p-4 border border-slate-200 shadow-sm space-y-3">
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs font-extrabold text-[#111827] flex items-center gap-1.5">
            <MapPin className="w-4 h-4 text-[#2E7CF6]" />
            <span>2. {lang === "kn" ? "ಸ್ಥಳ ಮತ್ತು ಬೆಳೆ ಆಯ್ಕೆ" : "Location & Target Crop"}</span>
          </p>
          <button
            type="button"
            onClick={useCurrentGps}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-sky-50 border border-sky-200 text-[#2E7CF6] text-[11px] font-bold hover:bg-sky-100"
          >
            <Compass className="w-3.5 h-3.5" />
            <span>{lang === "kn" ? "ನನ್ನ GPS ಬಳಸಿ" : "Use My GPS"}</span>
          </button>
        </div>

        <div className="grid grid-cols-2 gap-2.5">
          <div>
            <label className="text-[11px] font-semibold text-slate-500 block mb-1">
              {lang === "kn" ? "ಜಿಲ್ಲೆ / ಸ್ಥಳ" : "District"}
            </label>
            <select
              value={district}
              onChange={(e) => {
                setDistrict(e.target.value);
                setCoords(null);
                setGpsStatus("");
              }}
              className="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-2 text-xs font-semibold text-slate-800"
            >
              {coords && <option value="Custom GPS">GPS ({gpsStatus})</option>}
              {(districts.length > 0
                ? districts
                : [{ name: "Mysuru", kn: "ಮೈಸೂರು", lat: 12.2958, lon: 76.6394, typical_soil: "Red Sandy Loam" }]
              ).map((d) => (
                <option key={d.name} value={d.name}>
                  {lang === "kn" ? `${d.kn} (${d.name})` : d.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="text-[11px] font-semibold text-slate-500 block mb-1">
              {lang === "kn" ? "ಬೆಳೆ" : "Crop"}
            </label>
            <select
              value={cropFilter}
              onChange={(e) => setCropFilter(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-2 text-xs font-semibold text-slate-800"
            >
              {QUICK_CROPS.map((c) => (
                <option key={c || "all"} value={c}>
                  {c ? localizeCrop(c, lang) : lang === "kn" ? "ಎಲ್ಲಾ ಬೆಳೆಗಳು" : "All Crops"}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="text-[11px] font-semibold text-slate-500 block mb-1">
            {lang === "kn" ? "ಕೀಟ / ರೋಗ (ಐಚ್ಛಿಕ)" : "Target Pest / Disease (Optional)"}
          </label>
          <input
            type="text"
            value={pestFilter}
            onChange={(e) => setPestFilter(e.target.value)}
            placeholder={lang === "kn" ? "ಉದಾ: Blight, Borer, Aphids..." : "e.g. Early blight, Fruit borer, Jassids..."}
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
          />
        </div>

        <button
          type="button"
          onClick={() => runAnalysis()}
          disabled={loading}
          className="w-full py-3 rounded-2xl bg-[#174D35] hover:bg-[#113b28] disabled:opacity-60 text-white text-sm font-extrabold flex items-center justify-center gap-2 shadow-sm transition-colors"
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
          <span>{lang === "kn" ? "ಮಣ್ಣು ಮತ್ತು ಔಷಧಿ ದಕ್ಷತೆ ವಿಶ್ಲೇಷಿಸಿ" : "Analyze Soil & Find Best Verified Spray"}</span>
        </button>
      </div>

      {/* Results Display */}
      {result && (
        <div className="space-y-3">
          {/* Uncertainty gate if non-soil/blurry image */}
          {!result.visual_assessment.is_soil_image && (
            <div className="rounded-3xl bg-amber-50 border border-amber-300 p-4 flex items-start gap-2.5">
              <AlertTriangle className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
              <div className="text-xs text-amber-950 space-y-1">
                <p className="font-extrabold">
                  {lang === "kn" ? result.visual_assessment.visual_soil_type_kn : result.visual_assessment.visual_soil_type}
                </p>
                <p>
                  {lang === "kn" ? result.visual_assessment.observations_kn : result.visual_assessment.observations_en}
                </p>
              </div>
            </div>
          )}

          {/* Soil + Live Location Telemetry Summary */}
          <div className="bg-white rounded-3xl p-4 border border-slate-200 shadow-sm space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  {result.location.district} ({result.location.latitude}, {result.location.longitude})
                </span>
                <h2 className="text-base font-extrabold text-[#111827] mt-0.5">
                  {lang === "kn" ? result.visual_assessment.visual_soil_type_kn : result.visual_assessment.visual_soil_type}
                </h2>
                <p className="text-xs text-slate-600 mt-0.5">
                  {lang === "kn" ? result.visual_assessment.visual_moisture_kn : result.visual_assessment.visual_moisture}
                </p>
              </div>
              <button
                type="button"
                onClick={() =>
                  speakText(
                    lang === "kn"
                      ? `${result.visual_assessment.visual_soil_type_kn}. ${result.efficiency_profile.tips_kn[0] || ""}`
                      : `${result.visual_assessment.visual_soil_type}. ${result.efficiency_profile.tips_en[0] || ""}`
                  )
                }
                className="p-2 rounded-full bg-emerald-50 border border-emerald-200 text-[#174D35]"
                aria-label="Speak summary"
              >
                <Volume2 className="w-4 h-4" />
              </button>
            </div>

            {/* Live Open-Meteo & ISRIC SoilGrids Metrics */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              <div className="rounded-2xl bg-[#EDF7EE] border border-emerald-200 p-2.5">
                <div className="flex items-center gap-1 text-[10px] font-bold text-slate-600">
                  <Droplets className="w-3.5 h-3.5 text-[#22A06B]" />
                  <span>{lang === "kn" ? "ಮಣ್ಣಿನ ತೇವಾಂಶ" : "Soil Moisture"}</span>
                </div>
                <p className="text-xs font-extrabold text-[#111827] mt-0.5">
                  {result.telemetry.soil_moisture_0_1cm !== null
                    ? `${Math.round(result.telemetry.soil_moisture_0_1cm * 100)}%`
                    : "N/A"}
                </p>
              </div>

              <div className="rounded-2xl bg-[#FEF9E6] border border-amber-200 p-2.5">
                <div className="flex items-center gap-1 text-[10px] font-bold text-slate-600">
                  <Thermometer className="w-3.5 h-3.5 text-[#F97316]" />
                  <span>{lang === "kn" ? "ಮಣ್ಣಿನ ಉಷ್ಣಾಂಶ" : "Soil Temp"}</span>
                </div>
                <p className="text-xs font-extrabold text-[#111827] mt-0.5">
                  {result.telemetry.soil_temp_0cm_c !== null ? `${result.telemetry.soil_temp_0cm_c}°C` : "N/A"}
                </p>
              </div>

              <div className="rounded-2xl bg-sky-50 border border-sky-200 p-2.5">
                <div className="flex items-center gap-1 text-[10px] font-bold text-slate-600">
                  <CloudRain className="w-3.5 h-3.5 text-[#2E7CF6]" />
                  <span>{lang === "kn" ? "ಮಳೆ / ಗಾಳಿ" : "Rain / Wind"}</span>
                </div>
                <p className="text-xs font-extrabold text-[#111827] mt-0.5">
                  {result.telemetry.rain_prob_6h !== null ? `${result.telemetry.rain_prob_6h}%` : "--"} •{" "}
                  {result.telemetry.wind_speed_kmh !== null ? `${result.telemetry.wind_speed_kmh} km/h` : "--"}
                </p>
              </div>

              <div className="rounded-2xl bg-stone-50 border border-stone-200 p-2.5">
                <div className="flex items-center gap-1 text-[10px] font-bold text-slate-600">
                  <Wind className="w-3.5 h-3.5 text-stone-600" />
                  <span>{lang === "kn" ? "ಅಂದಾಜು pH / ಜೇಡಿ" : "Est pH / Clay"}</span>
                </div>
                <p className="text-xs font-extrabold text-[#111827] mt-0.5">
                  {result.telemetry.soil_ph_est !== null ? `pH ${result.telemetry.soil_ph_est}` : "Lab needed"}
                  {result.telemetry.clay_pct !== null ? ` • ${result.telemetry.clay_pct}%` : ""}
                </p>
              </div>
            </div>

            {/* Efficiency Guidance */}
            <div className="rounded-2xl bg-slate-50 border border-slate-200 p-3 space-y-1.5">
              <p className="text-xs font-extrabold text-[#174D35]">
                {lang === "kn" ? "ದಕ್ಷತೆ ಹೆಚ್ಚಿಸುವ ಸಲಹೆಗಳು:" : "How to Maximize Pesticide Efficiency Today:"}
              </p>
              {(lang === "kn" ? result.efficiency_profile.tips_kn : result.efficiency_profile.tips_en).map((tip, i) => (
                <p key={i} className="text-xs text-slate-700 leading-relaxed flex items-start gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5 text-[#22A06B] shrink-0 mt-0.5" />
                  <span>{tip}</span>
                </p>
              ))}
            </div>
          </div>

          {/* Verified CIB&RC Recommendations */}
          <div className="space-y-2.5">
            <div className="flex items-center justify-between px-1">
              <h3 className="text-sm font-extrabold text-[#111827] flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-[#22A06B]" />
                <span>
                  {lang === "kn" ? "ಪರಿಶೀಲಿತ CIB&RC ಸೂಕ್ತ ಔಷಧಿಗಳು" : "Best Verified CIB&RC Matches"}
                </span>
              </h3>
              <span className="text-[11px] font-semibold text-slate-500">
                {result.verified_recommendations.length} {lang === "kn" ? "ಲಭ್ಯ" : "found"}
              </span>
            </div>

            {result.verified_recommendations.length === 0 ? (
              <div className="rounded-3xl bg-amber-50 border border-amber-200 p-4 text-xs text-amber-950">
                {lang === "kn"
                  ? "ಈ ಬೆಳೆ/ಕೀಟ ಫಿಲ್ಟರ್‌ಗೆ ಸರಿಹೊಂದುವ ಪರಿಶೀಲಿತ ದಾಖಲೆ ಸಿಗಲಿಲ್ಲ. ಕೀಟ ಫಿಲ್ಟರ್ ತೆರವುಗೊಳಿಸಿ ಅಥವಾ ಬಾಟಲಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ."
                  : "No verified non-prohibited DB record matched that exact crop/pest filter. Clear the pest filter or scan your bottle directly."}
              </div>
            ) : (
              result.verified_recommendations.map((rec) => (
                <div
                  key={`${rec.product_id}-${rec.use_id}`}
                  className="bg-white rounded-3xl p-4 border border-slate-200 shadow-sm space-y-2"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <h4 className="text-sm font-extrabold text-[#111827]">{rec.product_name}</h4>
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                            rec.efficiency_badge.includes("Hold")
                              ? "bg-red-100 text-red-900"
                              : rec.efficiency_badge.includes("Moisture")
                              ? "bg-amber-100 text-amber-900"
                              : "bg-emerald-100 text-emerald-900"
                          }`}
                        >
                          {lang === "kn" ? rec.efficiency_badge_kn : rec.efficiency_badge}
                        </span>
                        {!rec.is_demo && (
                          <span className="px-2 py-0.5 rounded-full bg-sky-100 text-sky-900 text-[10px] font-bold">
                            OFFICIAL CIB&amp;RC
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-600 mt-0.5">
                        {lang === "kn" ? `${rec.crop_kn} • ${rec.pest_kn}` : `${rec.crop} • ${rec.pest}`}
                      </p>
                    </div>
                  </div>

                  <div className="text-xs text-slate-700 bg-slate-50 rounded-xl p-2.5 border border-slate-100">
                    {lang === "kn" ? rec.efficiency_reason_kn : rec.efficiency_reason_en}
                  </div>

                  <div className="flex items-center justify-between text-[11px] text-slate-600">
                    <span>
                      {lang === "kn" ? "ಪ್ರಮಾಣ:" : "Dose:"}{" "}
                      <strong>
                        {rec.dosage_value} {rec.dosage_unit}
                      </strong>
                    </span>
                    <span>
                      {lang === "kn" ? "PHI:" : "PHI:"} <strong>{rec.phi_days} days</strong>
                    </span>
                  </div>

                  <button
                    type="button"
                    onClick={() => verifyRecommendedProduct(rec)}
                    className="w-full py-2.5 rounded-2xl bg-[#174D35] hover:bg-[#113b28] text-white text-xs font-bold flex items-center justify-center gap-1.5 transition-colors"
                  >
                    <span>
                      {lang === "kn" ? "ಪರಿಶೀಲಿಸಿ ಮತ್ತು ಪ್ರಮಾಣ ಲೆಕ್ಕಹಾಕಿ" : "Verify & Calculate Safe Dose"}
                    </span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>

          <p className="text-[11px] text-slate-500 px-1 leading-relaxed">
            {lang === "kn" ? result.scientific_disclaimer_kn : result.scientific_disclaimer_en}
          </p>
        </div>
      )}
    </div>
  );
}
