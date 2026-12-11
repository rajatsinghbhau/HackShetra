"use client";

import React, { useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Camera,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  HelpCircle,
  ImagePlus,
  Leaf,
  Loader2,
  Sparkles,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";
import { localizeCrop } from "@/lib/i18n";
import { CropDiagnosisResult } from "@/types/krishi";

const LEAF_SAMPLES = [
  {
    key: "chilli_cercospora",
    crop: "Chilli",
    labelEn: "Chilli Leaf Spots",
    labelKn: "ಮೆಣಸಿನಕಾಯಿ ಎಲೆ ಚುಕ್ಕೆ",
    tagEn: "Karnataka Chilli Ref",
    tagKn: "ಕರ್ನಾಟಕ ಮೆಣಸಿನಕಾಯಿ ಉದಾ",
  },
  {
    key: "tomato_early_blight",
    crop: "Tomato",
    labelEn: "Tomato Ring Spots",
    labelKn: "ಟೊಮೆಟೊ ಉಂಗುರ ಕಲೆ",
    tagEn: "PlantDoc / Fungal",
    tagKn: "ಶಿಲೀಂಧ್ರ ರೋಗ",
  },
  {
    key: "paddy_blast",
    crop: "Paddy",
    labelEn: "Paddy Leaf Blast",
    labelKn: "ಭತ್ತದ ಬೆಂಕಿ ರೋಗ",
    tagEn: "Cereal Crop / Fungal",
    tagKn: "ಭತ್ತದ ಶಿಲೀಂಧ್ರ ರೋಗ",
  },
  {
    key: "cotton_aphids",
    crop: "Cotton",
    labelEn: "Cotton Curled Leaf",
    labelKn: "ಹತ್ತಿ ಎಲೆ ಮುದುಡುವಿಕೆ",
    tagEn: "Sucking Pest",
    tagKn: "ರಸ ಹೀರುವ ಕೀಟ",
  },
  {
    key: "tomato_fruit_borer",
    crop: "Tomato",
    labelEn: "Tomato Fruit Hole",
    labelKn: "ಟೊಮೆಟೊ ಕಾಯಿ ರಂಧ್ರ",
    tagEn: "Insect Pest",
    tagKn: "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು",
  },
  {
    key: "unclear_leaf",
    crop: "",
    labelEn: "Blurry / Unclear Leaf",
    labelKn: "ಅಸ್ಪಷ್ಟ ಎಲೆ ಚಿತ್ರ",
    tagEn: "Uncertainty Gate",
    tagKn: "ಅನಿಶ್ಚಿತತೆ ಪರೀಕ್ಷೆ",
  },
];

const QUICK_PLANTS = ["Auto", "Chilli", "Tomato", "Paddy", "Cotton", "Potato", "Banana", "Mango"];

export function CropCheckScreen() {
  const {
    lang,
    setScreen,
    cropDiagnosis,
    setCropDiagnosis,
    confirmedProduct,
    setSelectedCrop,
    setSelectedPest,
    setVerificationResult,
    isOffline,
    showToast,
  } = useApp();

  const fileInputRef = useRef<HTMLInputElement>(null);
  const [cropHint, setCropHint] = useState<string>("Auto");
  const [symptomNotes, setSymptomNotes] = useState<string>("");
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [selectedIdx, setSelectedIdx] = useState<number>(0);
  const [checkedQuestions, setCheckedQuestions] = useState<Record<string, boolean>>({});
  const [showBenchmarks, setShowBenchmarks] = useState<boolean>(false);

  const runDiagnose = async (opts: { sampleKey?: string; file?: File; useNotes?: boolean }) => {
    setErrorMsg(null);
    if (isOffline) {
      setErrorMsg(
        lang === "kn"
          ? "ಎಲೆ ರೋಗ ಪರಿಶೀಲನೆಗೆ ಇಂಟರ್ನೆಟ್ ಸಂಪರ್ಕ ಬೇಕು. ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ ಕೇವಲ ಪರಿಶೀಲಿತ ಔಷಧಿ ಮಾಹಿತಿ ಲಭ್ಯ."
          : "AI leaf check requires internet connectivity. Offline mode only checks cached pesticide rules."
      );
      return;
    }

    setLoading(true);
    try {
      const fd = new FormData();
      if (opts.sampleKey) fd.append("sample_key", opts.sampleKey);
      if (opts.file) fd.append("image", opts.file);
      if (cropHint && cropHint !== "Auto") fd.append("crop_hint", cropHint);
      if (opts.useNotes && symptomNotes.trim()) fd.append("symptom_notes", symptomNotes.trim());

      const res = await apiFetch<CropDiagnosisResult>("/api/crop-diagnose", {
        method: "POST",
        body: fd,
      });
      setCropDiagnosis({ ...res, selected_candidate_index: 0, farmer_confirmed_symptoms: false });
      setSelectedIdx(0);
      setCheckedQuestions({});
      if (res.crop_guess) {
        setCropHint(res.crop_guess);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not analyze leaf image.");
    } finally {
      setLoading(false);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setPreviewUrl(URL.createObjectURL(file));
    void runDiagnose({ file });
  };

  const selectedCandidate = cropDiagnosis?.candidates?.[selectedIdx] || null;
  const anyQuestionChecked = Object.values(checkedQuestions).some(Boolean);

  const applyToCompatibilityFlow = (goToVerify: boolean) => {
    if (!cropDiagnosis || !selectedCandidate) return;
    if (!anyQuestionChecked && cropDiagnosis.confirmation_questions.length > 0) {
      showToast(
        lang === "kn"
          ? "ದಯವಿಟ್ಟು ಕೆಳಗಿನ ಕನಿಷ್ಠ ಒಂದು ಲಕ್ಷಣ ಪ್ರಶ್ನೆಯನ್ನು ದೃಢೀಕರಿಸಿ."
          : "Please confirm at least one symptom observation question below first."
      );
      return;
    }
    const finalCrop =
      (cropHint && cropHint !== "Auto" ? cropHint : null) || cropDiagnosis.crop_guess || "Tomato";
    setSelectedCrop(finalCrop);
    setSelectedPest(selectedCandidate.canonical_pest_match || selectedCandidate.disease_name);
    setCropDiagnosis({
      ...cropDiagnosis,
      selected_candidate_index: selectedIdx,
      farmer_confirmed_symptoms: true,
    });
    setVerificationResult(null);
    setScreen(goToVerify ? "verify" : "scan");
  };

  return (
    <div className="space-y-4 pb-6">
      <div className="flex items-center justify-between gap-2">
        <button
          onClick={() => setScreen("home")}
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#174D35] hover:underline"
        >
          <ArrowLeft className="w-4 h-4" />
          {lang === "kn" ? "ಮುಖಪುಟ" : "Home"}
        </button>
        <span className="px-2.5 py-1 rounded-full bg-emerald-100 text-[#174D35] text-[11px] font-bold">
          {lang === "kn" ? "ಎಲ್ಲಾ ಸಸ್ಯಗಳು ಮತ್ತು ಬೆಳೆಗಳು" : "All Plants & Crops (AI Assist)"}
        </span>
      </div>

      {/* Header card */}
      <div className="bg-white rounded-3xl border border-stone-200 p-4 shadow-sm space-y-3">
        <div className="flex items-start gap-3">
          <div className="w-11 h-11 rounded-2xl bg-emerald-50 text-[#174D35] flex items-center justify-center shrink-0">
            <Leaf className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-lg font-extrabold text-[#174D35]">
              {lang === "kn" ? "ಯಾವುದೇ ಸಸ್ಯ / ಬೆಳೆ ರೋಗ ಪರಿಶೀಲನೆ" : "Any-Plant Leaf & Pest Assist (2.0)"}
            </h1>
            <p className="text-xs text-stone-600 mt-0.5 leading-relaxed">
              {lang === "kn"
                ? "ಯಾವುದೇ ಬೆಳೆ, ತರಕಾರಿ, ಹಣ್ಣು ಅಥವಾ ಗಿಡದ ಎಲೆಯ ಫೋಟೋ ಹಾಕಿ. AI ಸಸ್ಯ ಮತ್ತು ಸಂಭಾವ್ಯ ರೋಗವನ್ನು ಸೂಚಿಸುತ್ತದೆ — ಅಂತಿಮ ಔಷಧಿ ಪರಿಶೀಲನೆಯನ್ನು ಅಧಿಕೃತ ದಾಖಲೆಗಳೊಂದಿಗೆ ಮಾಡಲಾಗುತ್ತದೆ."
                : "Upload a leaf, fruit, or stem photo from any plant or crop. AI detects the plant and suggests possibilities — never claiming a final diagnosis."}
            </p>
          </div>
        </div>

        {/* Plant / Crop selector (All plants supported + Auto-Detect) */}
        <div className="space-y-2 pt-1">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-xs font-bold text-stone-700 mr-1">
              {lang === "kn" ? "ಸಸ್ಯ / ಬೆಳೆ:" : "Plant / Crop:"}
            </span>
            {QUICK_PLANTS.map((c) => (
              <button
                key={c}
                onClick={() => setCropHint(c)}
                className={`px-2.5 py-1 rounded-xl text-xs font-bold border transition-colors ${
                  cropHint.toLowerCase() === c.toLowerCase()
                    ? "bg-[#174D35] text-white border-[#174D35]"
                    : "bg-[#F7F8F3] text-stone-700 border-stone-200 hover:bg-stone-100"
                }`}
              >
                {c === "Auto" ? (lang === "kn" ? "ಸ್ವಯಂ ಪತ್ತೆ" : "Auto-Detect") : lang === "kn" ? localizeCrop(c, "kn").split(" (")[0] : c}
              </button>
            ))}
          </div>
          <input
            type="text"
            value={cropHint === "Auto" ? "" : cropHint}
            onChange={(e) => setCropHint(e.target.value || "Auto")}
            placeholder={
              lang === "kn"
                ? "ಅಥವಾ ಯಾವುದೇ ಸಸ್ಯದ ಹೆಸರು ಬರೆಯಿರಿ (ಉದಾ: ಬದನೆಕಾಯಿ, ಗುಲಾಬಿ, ದ್ರಾಕ್ಷಿ, ಕಬ್ಬು)..."
                : "Or type any plant name (e.g. Brinjal, Grapes, Rose, Sugarcane, Apple)..."
            }
            className="w-full px-3.5 py-2 rounded-xl bg-[#F7F8F3] border border-stone-200 text-xs text-stone-800 focus:outline-none focus:border-[#174D35]"
          />
        </div>

        {/* Upload / Camera + Symptom notes */}
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          onChange={handleFileChange}
          className="hidden"
        />
        <div className="grid grid-cols-2 gap-2.5">
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={loading}
            className="flex items-center justify-center gap-2 py-3.5 px-3 rounded-2xl bg-[#174D35] text-white font-bold text-sm hover:bg-[#123d2a] disabled:opacity-60"
          >
            <Camera className="w-5 h-5" />
            {lang === "kn" ? "ಎಲೆ ಫೋಟೋ ಅಪ್‌ಲೋಡ್" : "Upload Leaf Photo"}
          </button>
          <button
            onClick={() => void runDiagnose({ useNotes: true })}
            disabled={loading || !symptomNotes.trim()}
            className="flex items-center justify-center gap-2 py-3.5 px-3 rounded-2xl bg-emerald-50 border border-emerald-200 text-[#174D35] font-bold text-sm hover:bg-emerald-100 disabled:opacity-50"
          >
            <ImagePlus className="w-5 h-5" />
            {lang === "kn" ? "ಲಕ್ಷಣಗಳಿಂದ ಪರಿಶೀಲಿಸಿ" : "Check Symptoms Text"}
          </button>
        </div>

        <input
          type="text"
          value={symptomNotes}
          onChange={(e) => setSymptomNotes(e.target.value)}
          placeholder={
            lang === "kn"
              ? "ಉದಾ: ಮೆಣಸಿನಕಾಯಿ ಎಲೆಯ ಮೇಲೆ ಬೂದು ಮಧ್ಯದ ಕಂದು ಚುಕ್ಕೆಗಳು..."
              : "Optional: e.g. Chilli circular brown leaf spots or Tomato fruit holes"
          }
          className="w-full px-3.5 py-2.5 rounded-2xl bg-[#F7F8F3] border border-stone-200 text-xs text-stone-800 focus:outline-none focus:border-[#174D35]"
        />

        {previewUrl && (
          <div className="rounded-2xl overflow-hidden border border-stone-200 bg-stone-50 flex justify-center p-2">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={previewUrl} alt="Leaf preview" className="max-h-44 rounded-xl object-contain" />
          </div>
        )}

        {/* Quick Demo Leaf Scenarios */}
        <div className="pt-1">
          <div className="text-[11px] font-bold uppercase tracking-wider text-stone-500 mb-2">
            {lang === "kn" ? "ಡೆಮೊ ಎಲೆ ಪರೀಕ್ಷಾ ಚಿತ್ರಗಳು (1-ಟ್ಯಾಪ್)" : "Demo Field Leaf Samples (1-Tap Test)"}
          </div>
          <div className="grid grid-cols-2 gap-2">
            {LEAF_SAMPLES.map((s) => (
              <button
                key={s.key}
                onClick={() => {
                  if (s.crop) setCropHint(s.crop);
                  void runDiagnose({ sampleKey: s.key });
                }}
                disabled={loading}
                className="p-2.5 rounded-2xl bg-[#F7F8F3] hover:bg-emerald-50/70 border border-stone-200 text-left transition-colors"
              >
                <div className="text-xs font-bold text-[#174D35]">
                  {lang === "kn" ? s.labelKn : s.labelEn}
                </div>
                <div className="text-[10px] text-stone-500 mt-0.5">{lang === "kn" ? s.tagKn : s.tagEn}</div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {loading && (
        <div className="bg-white rounded-3xl border border-stone-200 p-6 flex flex-col items-center justify-center gap-2 text-center">
          <Loader2 className="w-7 h-7 animate-spin text-[#2E9B62]" />
          <div className="text-sm font-bold text-[#174D35]">
            {lang === "kn" ? "ಎಲೆಯ ಲಕ್ಷಣಗಳನ್ನು ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ..." : "Inspecting leaf symptoms carefully..."}
          </div>
        </div>
      )}

      {errorMsg && (
        <div className="rounded-2xl bg-red-50 border border-red-200 p-3.5 text-xs text-red-900 font-medium">
          {errorMsg}
        </div>
      )}

      {/* Results Area */}
      {cropDiagnosis && !loading && (
        <div className="space-y-3">
          {cropDiagnosis.status === "UNABLE_TO_IDENTIFY" ? (
            <div className="bg-amber-50 rounded-3xl border-2 border-amber-300 p-4 space-y-2">
              <div className="flex items-center gap-2 text-amber-900 font-extrabold text-sm">
                <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0" />
                {lang === "kn" ? "ರೋಗವನ್ನು ಖಚಿತವಾಗಿ ಗುರುತಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ" : "Unable to Identify Disease Reliably"}
              </div>
              <p className="text-xs text-amber-950 leading-relaxed">
                {lang === "kn" ? cropDiagnosis.uncertainty_reason_kn : cropDiagnosis.uncertainty_reason_en}
              </p>
              <div className="text-[11px] font-semibold text-amber-800 bg-white/70 rounded-xl p-2.5 border border-amber-200">
                {lang === "kn"
                  ? "ಸುರಕ್ಷತಾ ನಿಯಮ: ಊಹೆಯ ಆಧಾರದಲ್ಲಿ ಔಷಧಿ ಸೂಚಿಸುವುದಿಲ್ಲ. ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಸ್ಪಷ್ಟ ಫೋಟೋ ತೆಗೆಯಿರಿ ಅಥವಾ ICAR JSS KVK ಸುತ್ತೂರು ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ."
                  : "Safety rule: KrishiKavach refuses to guess a chemical when leaf symptoms are unclear. Retake in bright daylight or consult your nearest KVK."}
              </div>
            </div>
          ) : (
            <div className="bg-white rounded-3xl border border-stone-200 p-4 shadow-sm space-y-3">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 text-xs font-bold text-[#2E9B62]">
                  <Sparkles className="w-4 h-4" />
                  {lang === "kn" ? "AI ಸಂಭಾವ್ಯ ಸೂಚನೆಗಳು (ಖಚಿತ ನಿರ್ಣಯವಲ್ಲ)" : "AI Candidate Possibilities (Assistive Only)"}
                </div>
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-stone-100 text-stone-600 font-semibold">
                  {cropDiagnosis.provider}
                </span>
              </div>

              <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-stone-600">
                <div>
                  <strong>{lang === "kn" ? "ಗುರುತಿಸಿದ ಸಸ್ಯ:" : "Detected plant:"}</strong>{" "}
                  <span className="font-bold text-[#174D35]">
                    {lang === "kn"
                      ? cropDiagnosis.crop_guess_kn || cropDiagnosis.crop_guess || "Unknown"
                      : cropDiagnosis.crop_guess || "Unknown"}
                  </span>
                </div>
                <div>
                  <strong>{lang === "kn" ? "ಗಮನಿಸಿದ ಭಾಗ:" : "Observed part:"}</strong>{" "}
                  {cropDiagnosis.affected_part_observed}
                </div>
              </div>

              {/* Candidate cards */}
              <div className="space-y-2">
                {cropDiagnosis.candidates.map((cand, idx) => {
                  const active = idx === selectedIdx;
                  return (
                    <button
                      key={`${cand.disease_name}-${idx}`}
                      onClick={() => setSelectedIdx(idx)}
                      className={`w-full p-3.5 rounded-2xl border-2 text-left transition-all ${
                        active
                          ? "border-[#174D35] bg-emerald-50/60"
                          : "border-stone-200 bg-[#F7F8F3] hover:bg-stone-100"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-extrabold text-[#174D35]">
                          {lang === "kn" ? cand.disease_name_kn : cand.disease_name}
                        </span>
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                            cand.target_category.toLowerCase().includes("fungal")
                              ? "bg-blue-100 text-blue-900"
                              : cand.target_category.toLowerCase().includes("insect")
                              ? "bg-amber-100 text-amber-900"
                              : "bg-stone-200 text-stone-800"
                          }`}
                        >
                          {cand.target_category}
                        </span>
                      </div>
                      <div className="text-[11px] font-semibold text-stone-500 mt-0.5">
                        {cand.likelihood_label}
                      </div>
                      <p className="text-xs text-stone-700 mt-1.5 leading-relaxed">
                        {lang === "kn" ? cand.visual_cues_kn : cand.visual_cues_en}
                      </p>
                    </button>
                  );
                })}
              </div>

              {/* Confirmation Questions */}
              {cropDiagnosis.confirmation_questions.length > 0 && (
                <div className="p-3.5 rounded-2xl bg-[#F7F8F3] border border-stone-200 space-y-2">
                  <div className="flex items-center gap-1.5 text-xs font-bold text-[#174D35]">
                    <HelpCircle className="w-4 h-4 text-[#2E9B62]" />
                    {lang === "kn"
                      ? "ರೈತರ ದೃಢೀಕರಣ ಪ್ರಶ್ನೆಗಳು (ಒಂದನ್ನು ಖಚಿತಪಡಿಸಿ):"
                      : "Farmer Field Confirmation Questions (Tick Observed):"}
                  </div>
                  <div className="space-y-1.5">
                    {cropDiagnosis.confirmation_questions.map((q) => (
                      <label
                        key={q.id}
                        className="flex items-start gap-2.5 text-xs text-stone-800 cursor-pointer p-1.5 rounded-xl hover:bg-white"
                      >
                        <input
                          type="checkbox"
                          checked={!!checkedQuestions[q.id]}
                          onChange={(e) =>
                            setCheckedQuestions((prev) => ({ ...prev, [q.id]: e.target.checked }))
                          }
                          className="mt-0.5 w-4 h-4 accent-[#174D35]"
                        />
                        <span>{lang === "kn" ? q.question_kn : q.question_en}</span>
                      </label>
                    ))}
                  </div>
                </div>
              )}

              <div className="text-[11px] text-amber-900 bg-amber-50 border border-amber-200 rounded-2xl p-2.5">
                {lang === "kn" ? cropDiagnosis.disclaimer_kn : cropDiagnosis.disclaimer_en}
              </div>

              {/* Next Action buttons */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 pt-1">
                {confirmedProduct ? (
                  <button
                    onClick={() => applyToCompatibilityFlow(true)}
                    className="w-full py-3.5 px-4 rounded-2xl bg-[#174D35] text-white font-bold text-sm flex items-center justify-center gap-2 hover:bg-[#123d2a]"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    {lang === "kn"
                      ? `${confirmedProduct.productName} ಜೊತೆ ಹೊಂದಾಣಿಕೆ ಪರಿಶೀಲಿಸಿ`
                      : `Check Against ${confirmedProduct.productName}`}
                    <ArrowRight className="w-4 h-4" />
                  </button>
                ) : (
                  <button
                    onClick={() => applyToCompatibilityFlow(false)}
                    className="w-full py-3.5 px-4 rounded-2xl bg-[#174D35] text-white font-bold text-sm flex items-center justify-center gap-2 hover:bg-[#123d2a]"
                  >
                    {lang === "kn" ? "ಈಗ ಔಷಧಿ ಬಾಟಲಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ" : "Scan Pesticide Bottle Next"}
                    <ArrowRight className="w-4 h-4" />
                  </button>
                )}
                {confirmedProduct && (
                  <button
                    onClick={() => applyToCompatibilityFlow(false)}
                    className="w-full py-3.5 px-4 rounded-2xl bg-emerald-50 border border-emerald-200 text-[#174D35] font-bold text-sm flex items-center justify-center gap-2 hover:bg-emerald-100"
                  >
                    {lang === "kn" ? "ಬೇರೆ ಬಾಟಲಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ" : "Scan a Different Bottle"}
                  </button>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Honest Model & Dataset Benchmark Note */}
      <div className="bg-white rounded-3xl border border-stone-200 p-4">
        <button
          onClick={() => setShowBenchmarks((v) => !v)}
          className="w-full flex items-center justify-between text-xs font-bold text-stone-700"
        >
          <span>
            {lang === "kn"
              ? "ಡೇಟಾಸೆಟ್ & ಕ್ಷೇತ್ರ ನಿಖರತೆ ಮಾಹಿತಿ (PlantVillage / PlantDoc / Karnataka Chilli)"
              : "Model Architecture, Datasets & Field-Gap Transparency"}
          </span>
          {showBenchmarks ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
        </button>
        {showBenchmarks && (
          <div className="mt-3 space-y-2 text-[11px] text-stone-600 border-t border-stone-100 pt-3">
            <p>
              <strong>Candidate Architecture:</strong> MobileNetV3-Large / EfficientNet-B0 (Transfer Learning, server-first prototype).
            </p>
            <ul className="list-disc pl-4 space-y-1">
              <li><strong>PlantVillage (~54k images, 14 crops):</strong> Initial pretraining (controlled backgrounds).</li>
              <li><strong>PlantDoc (~2,598 images, 13 species):</strong> Real-field lighting stress evaluation.</li>
              <li><strong>Karnataka Chilli Leaf Dataset (Feb 2026):</strong> Bellary &amp; Raichur chilli leaf imagery.</li>
            </ul>
            <div className="p-2 rounded-xl bg-amber-50 border border-amber-200 text-amber-950 font-medium">
              Honesty Note: Lab benchmark accuracy (~99.35%) can drop to ~31% on unconstrained real farm images. Separate expert-labelled Mysuru/Suttur KVK validation photos are required before claiming field accuracy.
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
