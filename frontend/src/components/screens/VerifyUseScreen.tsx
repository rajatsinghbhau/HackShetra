"use client";

import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  BookOpenCheck,
  Calculator,
  Check,
  ChevronDown,
  ChevronUp,
  CloudRain,
  ExternalLink,
  FlaskConical,
  Globe,
  Loader2,
  MapPin,
  Mic,
  Search,
  Shield,
  Sparkles,
  Volume2,
  Wind,
  X,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { StepProgressBar } from "@/components/StepProgressBar";
import { apiFetch } from "@/lib/api";
import { COMMON_CROPS, COMMON_PESTS, localizeCrop, localizePest } from "@/lib/i18n";
import { verifyUseOffline } from "@/lib/offline";
import { VerificationResult } from "@/types/krishi";

export function VerifyUseScreen() {
  const {
    lang,
    confirmedProduct,
    setConfirmedProduct,
    selectedCrop,
    setSelectedCrop,
    selectedPest,
    setSelectedPest,
    verificationResult,
    setVerificationResult,
    setDosageResult,
    setScreen,
    isOffline,
    offlineBundle,
    speakText,
    setVoiceOpen,
    cropDiagnosis,
    showToast,
  } = useApp();

  const [cropSearch, setCropSearch] = useState("");
  const [pestSearch, setPestSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [showEvidence, setShowEvidence] = useState(false);
  const [showAiLab, setShowAiLab] = useState(false);
  const [aiQuery, setAiQuery] = useState("Can I spray Coragen on Mirchi for worm?");
  const [aiQuickLoading, setAiQuickLoading] = useState(false);
  const [suiteLoading, setSuiteLoading] = useState(false);
  const [district, setDistrict] = useState("Bengaluru");
  const [weather, setWeather] = useState<{
    available: boolean;
    location: string;
    status: "FAVOURABLE" | "WIND_CAUTION" | "RAIN_WAIT" | "UNAVAILABLE";
    max_rain_prob_6h: number | null;
    max_wind_kmh_6h: number | null;
    temperature_c: number | null;
    message_en: string;
    message_kn: string;
    districts: string[];
  } | null>(null);
  const [webLookupLoading, setWebLookupLoading] = useState(false);
  const [webLookupResult, setWebLookupResult] = useState<{
    found: boolean;
    auto_saved?: boolean;
    badge_en?: string;
    badge_kn?: string;
    summary_en: string;
    summary_kn?: string;
    sources: Array<{ title: string; url: string }>;
  } | null>(null);
  const [targetMismatch, setTargetMismatch] = useState<{
    mismatch: boolean;
    severity: string;
    title_en: string;
    title_kn: string;
    message_en: string;
    message_kn: string;
  } | null>(null);
  const [suiteReport, setSuiteReport] = useState<{
    total: number;
    passed: number;
    all_passed: boolean;
    total_latency_ms: number;
    results: Array<{
      id: string;
      query: string;
      expected: string;
      actual: string;
      passed: boolean;
      reason_en: string;
      latency_ms: number;
    }>;
  } | null>(null);

  const [knownUses, setKnownUses] = useState<
    Array<{
      id: string;
      crop: string;
      crop_kn: string;
      pest: string;
      pest_kn: string;
      is_prohibited: boolean;
      phi_days: number | null;
      dosage_value: number | null;
      dosage_unit: string | null;
    }>
  >([]);

  useEffect(() => {
    if (!confirmedProduct?.productId) {
      setKnownUses([]);
      return;
    }
    if (isOffline && offlineBundle) {
      setKnownUses(
        offlineBundle.approved_uses.filter((u) => u.product_id === confirmedProduct.productId)
      );
      return;
    }
    apiFetch<{ approved_uses: typeof knownUses }>(`/api/product/${confirmedProduct.productId}`)
      .then((data) => setKnownUses(data.approved_uses || []))
      .catch(() => setKnownUses([]));
  }, [confirmedProduct?.productId, isOffline, offlineBundle]);

  useEffect(() => {
    if (isOffline) return;
    apiFetch<NonNullable<typeof weather>>(`/api/weather-advisory?district=${encodeURIComponent(district)}`)
      .then(setWeather)
      .catch(() => setWeather(null));
  }, [district, isOffline]);

  useEffect(() => {
    const idx = cropDiagnosis?.selected_candidate_index ?? 0;
    const cand = cropDiagnosis?.candidates?.[idx];
    if (!cropDiagnosis?.farmer_confirmed_symptoms || !cand || !confirmedProduct || isOffline) {
      setTargetMismatch(null);
      return;
    }
    apiFetch<{ has_mismatch: boolean; alert: typeof targetMismatch }>("/api/crop-compatibility-check", {
      method: "POST",
      body: JSON.stringify({
        target_category: cand.target_category,
        active_ingredients: confirmedProduct.activeIngredients || [],
        product_name: confirmedProduct.productName,
      }),
    })
      .then((res) => setTargetMismatch(res.alert))
      .catch(() => setTargetMismatch(null));
  }, [cropDiagnosis, confirmedProduct, isOffline]);

  const useGpsWeather = () => {
    if (typeof navigator === "undefined" || !navigator.geolocation || isOffline) return;
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        apiFetch<NonNullable<typeof weather>>(
          `/api/weather-advisory?lat=${pos.coords.latitude}&lon=${pos.coords.longitude}`
        )
          .then(setWeather)
          .catch(() => {});
      },
      () => {}
    );
  };

  const runDirectWebVerify = async () => {
    if (!confirmedProduct || isOffline) return;
    setWebLookupLoading(true);
    setWebLookupResult(null);
    try {
      const res = await apiFetch<{
        verification: VerificationResult;
        web_evidence: {
          summary_en: string;
          summary_kn?: string;
          sources: Array<{ title: string; url: string }>;
          status: string;
        } | null;
        auto_saved: boolean;
        resolved_product_id: string | null;
      }>("/api/web-verify-direct", {
        method: "POST",
        body: JSON.stringify({
          product_id: confirmedProduct.productId,
          product_name: confirmedProduct.productName,
          formulation: confirmedProduct.formulation,
          active_ingredient: confirmedProduct.activeIngredients[0] || null,
          concentration: confirmedProduct.concentration || null,
          crop: selectedCrop,
          pest: selectedPest,
          farmer_confirmed_product: confirmedProduct.farmerConfirmed,
          use_ai_assist: true,
        }),
      });

      if (res.auto_saved) {
        if (res.resolved_product_id) {
          setConfirmedProduct({
            ...confirmedProduct,
            productId: res.resolved_product_id,
            matchStatus: "EXACT_MATCH",
          });
        }
        setVerificationResult(res.verification);
        showToast(
          lang === "kn"
            ? "ಅಧಿಕೃತ ವೆಬ್ ದಾಖಲೆಯಿಂದ ತಕ್ಷಣ ಪರಿಶೀಲಿಸಲಾಗಿದೆ!"
            : "Verified directly from live official web sources!"
        );
      }

      if (res.web_evidence) {
        setWebLookupResult({
          found: true,
          auto_saved: res.auto_saved,
          badge_en: res.auto_saved
            ? "VERIFIED VIA OFFICIAL WEB EVIDENCE"
            : "WEB REFERENCES FOUND — Incomplete Dose/PHI (Cannot Auto-Approve)",
          badge_kn: res.auto_saved
            ? "ಅಧಿಕೃತ ವೆಬ್ ಸಾಕ್ಷ್ಯದಿಂದ ಪರಿಶೀಲಿತವಾಗಿದೆ"
            : "ವೆಬ್ ಮಾಹಿತಿ ಸಿಕ್ಕಿದೆ — ಪ್ರಮಾಣ/ಕಾಯುವ ದಿನ ಅಪೂರ್ಣ",
          summary_en: res.web_evidence.summary_en,
          summary_kn: res.web_evidence.summary_kn || res.web_evidence.summary_en,
          sources: res.web_evidence.sources,
        });
      }
    } catch {
      // Ignore quietly
    } finally {
      setWebLookupLoading(false);
    }
  };

  const filteredCrops = COMMON_CROPS.filter(
    (c) =>
      c.en.toLowerCase().includes(cropSearch.toLowerCase()) ||
      c.kn.includes(cropSearch)
  );
  const filteredPests = COMMON_PESTS.filter(
    (p) =>
      p.en.toLowerCase().includes(pestSearch.toLowerCase()) ||
      p.kn.includes(pestSearch)
  );

  const runVerification = async () => {
    setErrorMsg(null);
    if (!confirmedProduct) {
      setErrorMsg(
        lang === "kn"
          ? "ದಯವಿಟ್ಟು ಮೊದಲು ಔಷಧಿಯನ್ನು ಸ್ಕ್ಯಾನ್ ಮಾಡಿ ದೃಢೀಕರಿಸಿ."
          : "Please scan and confirm a product first."
      );
      return;
    }
    if (!selectedCrop.trim() || !selectedPest.trim()) {
      setErrorMsg(
        lang === "kn"
          ? "ದಯವಿಟ್ಟು ಬೆಳೆ ಮತ್ತು ಕೀಟ ಎರಡನ್ನೂ ಆಯ್ಕೆಮಾಡಿ."
          : "Please select both crop and target pest."
      );
      return;
    }

    setLoading(true);
    setDosageResult(null);
    try {
      let res: VerificationResult;
      if (isOffline) {
        res = verifyUseOffline(offlineBundle, {
          productId: confirmedProduct.productId,
          productName: confirmedProduct.productName,
          formulation: confirmedProduct.formulation,
          crop: selectedCrop,
          pest: selectedPest,
          farmerConfirmed: confirmedProduct.farmerConfirmed,
        });
      } else {
        res = await apiFetch<VerificationResult>("/api/verify-use", {
          method: "POST",
          body: JSON.stringify({
            product_id: confirmedProduct.productId,
            product_name: confirmedProduct.productName,
            formulation: confirmedProduct.formulation,
            active_ingredient: confirmedProduct.activeIngredients[0] || null,
            concentration: confirmedProduct.concentration || null,
            crop: selectedCrop,
            pest: selectedPest,
            farmer_confirmed_product: confirmedProduct.farmerConfirmed,
            use_ai_assist: true,
          }),
        });
      }
      setVerificationResult(res);
      setWebLookupResult(null);
      setShowEvidence(false);
      const spoken =
        lang === "kn"
          ? res.ai_assist?.summary_kn || `${res.decision_label_kn}. ${res.reason_kn}`
          : res.ai_assist?.summary_en || `${res.decision_label_en}. ${res.reason_en}`;
      speakText(spoken);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Verification error");
    } finally {
      setLoading(false);
    }
  };

  const runAiQuickQuery = async () => {
    if (!aiQuery.trim() || isOffline) return;
    setAiQuickLoading(true);
    setErrorMsg(null);
    try {
      const res = await apiFetch<{
        ai_parsed: {
          product_id: string | null;
          product_name: string;
          formulation: string;
          crop: string;
          pest: string;
          used_llm: boolean;
          ai_provider: string;
        };
        verification: VerificationResult;
        ai_summary: { summary_en: string; summary_kn: string } | null;
        latency_ms: number;
      }>("/api/ai/quick-verify", {
        method: "POST",
        body: JSON.stringify({ query: aiQuery.trim(), language: lang }),
      });
      setSelectedCrop(res.ai_parsed.crop);
      setSelectedPest(res.ai_parsed.pest);
      setVerificationResult({
        ...res.verification,
        ai_assist: {
          enabled: true,
          ai_model: res.ai_parsed.ai_provider,
          normalization: {
            original_crop: aiQuery.trim(),
            original_pest: res.ai_parsed.pest,
            canonical_crop: res.ai_parsed.crop,
            canonical_pest: res.ai_parsed.pest,
            changed: true,
            used_llm: res.ai_parsed.used_llm,
          },
          summary_en: res.ai_summary?.summary_en || res.verification.explanation_en,
          summary_kn: res.ai_summary?.summary_kn || res.verification.explanation_kn,
          used_llm_summary: Boolean(res.ai_summary),
          latency_ms: res.latency_ms,
        },
      });
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "AI quick verify failed");
    } finally {
      setAiQuickLoading(false);
    }
  };

  const runAiSuite = async () => {
    if (isOffline) return;
    setSuiteLoading(true);
    try {
      const data = await apiFetch<NonNullable<typeof suiteReport>>("/api/ai/run-test-suite", {
        method: "POST",
      });
      setSuiteReport(data);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Test suite failed");
    } finally {
      setSuiteLoading(false);
    }
  };

  return (
    <div className="space-y-4 animate-fade-up">
      <StepProgressBar
        activeStep={2}
        title={
          verificationResult
            ? lang === "kn"
              ? "ಪರಿಶೀಲನಾ ಫಲಿತಾಂಶ"
              : "Verification Result"
            : lang === "kn"
            ? "ಬೆಳೆ ಮತ್ತು ಕೀಟ"
            : "Crop & Pest"
        }
        backTo="confirm"
        rightSlot={
          <button
            onClick={() => setVoiceOpen(true)}
            className="w-9 h-9 rounded-full bg-white border border-stone-200 flex items-center justify-center text-[#174D35]"
            aria-label="Speak crop and pest"
          >
            <Mic className="w-4 h-4" />
          </button>
        }
      />

      {/* KrishiKavach 2.0: Leaf-to-Bottle Compatibility Cross-Check Banner */}
      {cropDiagnosis?.farmer_confirmed_symptoms && cropDiagnosis.candidates.length > 0 && (
        <div
          className={`rounded-3xl p-4 border-2 space-y-1.5 text-xs ${
            targetMismatch
              ? "bg-red-50 border-red-300 text-red-950"
              : "bg-emerald-50/80 border-emerald-200 text-emerald-950"
          }`}
        >
          <div className="flex items-center justify-between gap-2">
            <span className="font-extrabold flex items-center gap-1.5">
              <AlertTriangle className={`w-4 h-4 ${targetMismatch ? "text-red-600" : "text-[#2E9B62]"}`} />
              {targetMismatch
                ? lang === "kn"
                  ? targetMismatch.title_kn
                  : targetMismatch.title_en
                : lang === "kn"
                ? "ಎಲೆ ರೋಗ ಪರಿಶೀಲನೆಯೊಂದಿಗೆ ಸಂಪರ್ಕಿತವಾಗಿದೆ"
                : "Linked to Leaf Problem Check"}
            </span>
            <button
              onClick={() => setScreen("crop-check")}
              className="underline font-bold text-[11px]"
            >
              {lang === "kn" ? "ಬದಲಾಯಿಸಿ" : "Edit Leaf"}
            </button>
          </div>
          <p className="leading-relaxed">
            {targetMismatch
              ? lang === "kn"
                ? targetMismatch.message_kn
                : targetMismatch.message_en
              : lang === "kn"
              ? `ಎಲೆ ಪರೀಕ್ಷೆಯ ಆಯ್ಕೆ: ${cropDiagnosis.candidates[cropDiagnosis.selected_candidate_index ?? 0]?.disease_name_kn || selectedPest} (${cropDiagnosis.candidates[cropDiagnosis.selected_candidate_index ?? 0]?.target_category}). ಈಗ ನಿಖರ ಸೂತ್ರದ ಪರಿಶೀಲನೆ ನಡೆಸಿ.`
              : `Confirmed symptom candidate: ${cropDiagnosis.candidates[cropDiagnosis.selected_candidate_index ?? 0]?.disease_name || selectedPest} (${cropDiagnosis.candidates[cropDiagnosis.selected_candidate_index ?? 0]?.target_category}). Run exact pesticide verification below.`}
          </p>
        </div>
      )}

      {/* Signature Verification Result Card (Screen 5) */}
      {verificationResult && (
        <section
          className={`relative overflow-hidden rounded-3xl p-5 border-2 shadow-sm space-y-4 ${
            verificationResult.decision === "GREEN"
              ? "bg-white border-[#2E9B62]"
              : verificationResult.decision === "RED"
              ? "bg-white border-red-500"
              : "bg-white border-amber-500"
          }`}
        >
          {/* Large Status Header */}
          <div className="flex flex-col items-center text-center space-y-2.5">
            <div
              className={`w-16 h-16 rounded-full flex items-center justify-center shadow-md ${
                verificationResult.decision === "GREEN"
                  ? "bg-[#2E9B62] text-white"
                  : verificationResult.decision === "RED"
                  ? "bg-red-600 text-white"
                  : "bg-amber-500 text-white"
              }`}
            >
              {verificationResult.decision === "GREEN" && <Check className="w-9 h-9 stroke-[3]" />}
              {verificationResult.decision === "RED" && <X className="w-9 h-9 stroke-[3]" />}
              {verificationResult.decision === "YELLOW" && <AlertTriangle className="w-8 h-8" />}
            </div>

            <div
              className={`w-full rounded-2xl py-3 px-4 text-white ${
                verificationResult.decision === "GREEN"
                  ? "bg-[#174D35]"
                  : verificationResult.decision === "RED"
                  ? "bg-red-600"
                  : "bg-amber-600"
              }`}
            >
              <div className="text-lg font-extrabold tracking-wide">
                {verificationResult.decision === "GREEN"
                  ? lang === "kn"
                    ? "ಪರಿಶೀಲಿತ ಅನುಮೋದನೆ"
                    : "VERIFIED SUPPORT"
                  : verificationResult.decision === "RED"
                  ? lang === "kn"
                    ? "ಅನುಮತಿ ಇಲ್ಲ / ನಿಷೇಧಿತ"
                    : "NOT SUPPORTED / PROHIBITED"
                  : lang === "kn"
                  ? "ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ"
                  : "CANNOT VERIFY"}
              </div>
              <div className="text-xs text-white/90 mt-0.5">
                {lang === "kn" ? verificationResult.reason_kn : verificationResult.reason_en}
              </div>
            </div>
          </div>

          {/* Clean Structured Facts Table */}
          <div className="bg-[#F7F8F3] rounded-2xl p-3.5 border border-stone-200/80 text-xs sm:text-sm space-y-2">
            <div className="flex justify-between gap-2">
              <span className="text-stone-500 font-medium">{lang === "kn" ? "ಔಷಧಿ" : "Product"}</span>
              <span className="font-bold text-right text-[#18221D]">
                {(verificationResult.matched_product as { product_name?: string } | null)?.product_name ||
                  confirmedProduct?.productName ||
                  "Unknown"}
              </span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-stone-500 font-medium">{lang === "kn" ? "ರೂಪ" : "Formulation"}</span>
              <span className="font-semibold text-right">
                {(verificationResult.matched_product as { formulation?: string } | null)?.formulation ||
                  confirmedProduct?.formulation ||
                  "Unknown"}
              </span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-stone-500 font-medium">{lang === "kn" ? "ಬೆಳೆ" : "Crop"}</span>
              <span className="font-semibold text-right">
                {lang === "kn"
                  ? verificationResult.matched_approved_use?.crop_kn || localizeCrop(selectedCrop, lang)
                  : selectedCrop}
              </span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-stone-500 font-medium">{lang === "kn" ? "ಕೀಟ / ರೋಗ" : "Pest / Disease"}</span>
              <span className="font-semibold text-right">
                {lang === "kn"
                  ? verificationResult.matched_approved_use?.pest_kn || localizePest(selectedPest, lang)
                  : selectedPest}
              </span>
            </div>
            <div className="pt-1.5 border-t border-stone-200 text-xs text-stone-700">
              <strong>{lang === "kn" ? "ಕಾರಣ:" : "Reason:"}</strong>{" "}
              {lang === "kn" ? verificationResult.explanation_kn : verificationResult.explanation_en}
            </div>
          </div>

          {verificationResult.decision === "GREEN" && (
            <div className="text-[11px] text-center font-medium text-stone-500">
              {lang === "kn"
                ? "ಗಮನಿಸಿ: ಇದು ಕೇವಲ ಈ ಬೆಳೆ ಮತ್ತು ಕೀಟಕ್ಕೆ ಸೀಮಿತವಾದ ಅನುಮೋದನೆ."
                : "Approved only for this exact product, formulation, crop & pest — not universal safety approval."}
            </div>
          )}

          {verificationResult.decision === "YELLOW" && (
            <div className="space-y-2.5">
              <div className="p-2.5 rounded-xl bg-amber-50 border border-amber-200 text-xs font-semibold text-amber-950">
                {lang === "kn"
                  ? "ಗಮನಿಸಿ: ಇದು ಕಾನೂನು ನಿಷೇಧವಲ್ಲ — ಪರಿಶೀಲಿತ ದಾಖಲೆ ಇಲ್ಲದ ಕಾರಣ ಅನುಮೋದನೆ ತಡೆಯಲಾಗಿದೆ."
                  : "Uncertainty notice: Lack of verified evidence is NOT necessarily a legal prohibition, but Green approval is blocked."}
              </div>

              {/* Direct Official Web Evidence Verification (No Admin Required) */}
              {!isOffline && confirmedProduct && (
                <div className="p-3 rounded-2xl bg-[#F7F8F3] border border-stone-200 space-y-2">
                  <button
                    type="button"
                    onClick={runDirectWebVerify}
                    disabled={webLookupLoading}
                    className="w-full py-2.5 px-3 rounded-xl bg-[#174D35] hover:bg-[#113b28] disabled:opacity-60 text-xs font-bold text-white inline-flex items-center justify-center gap-1.5"
                  >
                    {webLookupLoading ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    ) : (
                      <Globe className="w-3.5 h-3.5 text-[#6EE7B7]" />
                    )}
                    <span>
                      {webLookupLoading
                        ? lang === "kn"
                          ? "ಅಧಿಕೃತ ವೆಬ್ ದಾಖಲೆಗಳಿಂದ ಪರಿಶೀಲಿಸುತ್ತಿದೆ..."
                          : "Checking & verifying against official web sources..."
                        : lang === "kn"
                        ? "ಅಧಿಕೃತ ವೆಬ್ ಮೂಲಗಳಿಂದ ನೇರವಾಗಿ ಪರಿಶೀಲಿಸಿ"
                        : "Verify Directly via Live Official Web Sources"}
                    </span>
                  </button>

                  {webLookupResult && (
                    <div className="space-y-2 text-xs">
                      <div
                        className={`px-2 py-1 rounded-lg font-bold text-[10px] ${
                          webLookupResult.auto_saved
                            ? "bg-emerald-100 text-emerald-950"
                            : "bg-amber-100 text-amber-950"
                        }`}
                      >
                        {lang === "kn" ? webLookupResult.badge_kn : webLookupResult.badge_en}
                      </div>
                      <p className="text-stone-700 leading-relaxed">
                        {lang === "kn"
                          ? webLookupResult.summary_kn || webLookupResult.summary_en
                          : webLookupResult.summary_en}
                      </p>
                      {webLookupResult.sources.length > 0 && (
                        <div className="space-y-1">
                          {webLookupResult.sources.map((src, i) => (
                            <a
                              key={i}
                              href={src.url}
                              target="_blank"
                              rel="noreferrer"
                              className="flex items-center gap-1 text-[11px] font-semibold text-[#174D35] hover:underline truncate"
                            >
                              <ExternalLink className="w-3 h-3 shrink-0" />
                              <span className="truncate">{src.title}</span>
                            </a>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Feature #2: Duplicate Active-Ingredient & Resistance Guard */}
          {verificationResult.active_ingredient_alert?.triggered && (
            <div className="p-3 rounded-2xl bg-orange-50 border border-orange-300 text-xs text-orange-950 flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 text-orange-700 shrink-0 mt-0.5" />
              <div>
                <div className="font-bold">
                  {lang === "kn"
                    ? "ಪ್ರತಿರೋಧ ಶಕ್ತಿ & ಪುನರಾವರ್ತನೆ ಎಚ್ಚರಿಕೆ"
                    : "Active-Ingredient Overlap & Resistance Guard"}
                </div>
                <p className="mt-0.5">
                  {lang === "kn"
                    ? verificationResult.active_ingredient_alert.warning_kn
                    : verificationResult.active_ingredient_alert.warning_en}
                </p>
              </div>
            </div>
          )}

          {/* Expandable "View evidence" Accordion */}
          <div className="rounded-2xl border border-stone-200 bg-emerald-50/40 overflow-hidden">
            <button
              type="button"
              onClick={() => setShowEvidence((v) => !v)}
              className="w-full px-3.5 py-2.5 flex items-center justify-between text-xs font-bold text-[#174D35]"
            >
              <span className="inline-flex items-center gap-1.5">
                <BookOpenCheck className="w-4 h-4 text-[#2E9B62]" />
                <span>{lang === "kn" ? "ಸಾಕ್ಷ್ಯ ಮತ್ತು ಮೂಲ ನೋಡಿ" : "View evidence & source dates"}</span>
              </span>
              {showEvidence ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </button>

            {showEvidence && (
              <div className="px-3.5 pb-3 pt-1 border-t border-emerald-100 text-xs text-stone-700 space-y-1.5">
                <div>
                  <strong>{lang === "kn" ? "ಆಧಾರ:" : "Source:"}</strong>{" "}
                  {verificationResult.supporting_source
                    ? `${verificationResult.supporting_source.publisher} — ${verificationResult.supporting_source.document_title}`
                    : "No verified matching record"}
                </div>
                <div className="flex flex-wrap gap-x-4 gap-y-1">
                  <span>
                    <strong>{lang === "kn" ? "ಮೂಲ ದಿನಾಂಕ:" : "Source Date:"}</strong>{" "}
                    {verificationResult.source_date || "N/A"}
                  </span>
                  <span>
                    <strong>{lang === "kn" ? "ಪರಿಶೀಲನೆ ದಿನಾಂಕ:" : "Verified on:"}</strong>{" "}
                    {verificationResult.database_verification_date || "N/A"}
                  </span>
                </div>
                {verificationResult.ai_assist?.enabled && (
                  <div className="p-2 rounded-xl bg-white border border-emerald-200 text-[11px]">
                    <div className="font-bold text-[#174D35]">
                      {verificationResult.ai_assist.unverified_ai_note
                        ? lang === "kn"
                          ? "AI ಹಿನ್ನೆಲೆ ಮಾಹಿತಿ (ಅಪರಿಶೀಲಿತ — ಕಾನೂನು ಅನುಮೋದನೆಯಲ್ಲ)"
                          : "AI Background Note (Unverified — Not Legal Approval)"
                        : lang === "kn"
                        ? "AI ಸರಳ ಸಾರಾಂಶ"
                        : "AI Grounded Summary"}{" "}
                      ({verificationResult.ai_assist.latency_ms} ms)
                    </div>
                    <p className="mt-0.5 text-stone-700">
                      {lang === "kn"
                        ? verificationResult.ai_assist.summary_kn
                        : verificationResult.ai_assist.summary_en}
                    </p>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Primary Obvious Next Action */}
          <div className="flex gap-2">
            <button
              onClick={() =>
                speakText(
                  lang === "kn"
                    ? `${verificationResult.decision_label_kn}. ${verificationResult.reason_kn}`
                    : `${verificationResult.decision_label_en}. ${verificationResult.reason_en}`
                )
              }
              className="w-12 rounded-2xl border border-stone-200 bg-[#F7F8F3] flex items-center justify-center text-[#174D35]"
              aria-label="Read verification result aloud"
            >
              <Volume2 className="w-5 h-5" />
            </button>

            {verificationResult.decision === "GREEN" ? (
              <button
                onClick={() => setScreen("dosage")}
                className="flex-1 py-3.5 px-4 rounded-2xl bg-[#174D35] hover:bg-[#113b28] text-white font-bold text-sm sm:text-base flex items-center justify-center gap-2 shadow-sm"
              >
                <Calculator className="w-5 h-5 text-[#6EE7B7]" />
                <span>{lang === "kn" ? "ಮುಂದೆ: ಅಳತೆ ಮಾಡಿ →" : "Next: Measure →"}</span>
              </button>
            ) : (
              <button
                onClick={() => setVerificationResult(null)}
                className={`flex-1 py-3.5 px-4 rounded-2xl font-bold text-sm text-white ${
                  verificationResult.decision === "RED" ? "bg-red-600 hover:bg-red-700" : "bg-amber-600 hover:bg-amber-700"
                }`}
              >
                {lang === "kn" ? "ಬೇರೆ ಬೆಳೆ/ಔಷಧಿ ಪರಿಶೀಲಿಸಿ" : "Go Back / Change Selection"}
              </button>
            )}
          </div>

          {(confirmedProduct?.productId || verificationResult.matched_product) && (
            <button
              onClick={() => setScreen("protection")}
              className="w-full py-2.5 px-3 rounded-2xl bg-[#F7F8F3] hover:bg-stone-100 border border-stone-200 text-xs font-bold text-[#174D35] flex items-center justify-center gap-1.5"
            >
              <Shield className="w-4 h-4 text-[#2E9B62]" />
              <span>{lang === "kn" ? "ರೈತ ಸುರಕ್ಷತೆ & PPE ನೋಡಿ" : "View Product Safety & PPE"}</span>
            </button>
          )}
        </section>
      )}

      {/* Feature #1: Live Spray-Weather Guard (Open-Meteo) */}
      {weather && (
        <section
          className={`rounded-3xl p-3.5 border shadow-xs text-xs space-y-2 ${
            weather.status === "FAVOURABLE"
              ? "bg-white border-[#2E9B62]/40"
              : weather.status === "RAIN_WAIT" || weather.status === "WIND_CAUTION"
              ? "bg-amber-50 border-amber-300"
              : "bg-white border-stone-200"
          }`}
        >
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 font-extrabold text-[#174D35]">
              {weather.status === "RAIN_WAIT" ? (
                <CloudRain className="w-4 h-4 text-amber-700" />
              ) : (
                <Wind className="w-4 h-4 text-[#2E9B62]" />
              )}
              <span>{lang === "kn" ? "ಸಿಂಪಡಣೆ ಹವಾಮಾನ ರಕ್ಷಣೆ" : "Live Spray-Weather Guard"}</span>
            </div>
            <div className="flex items-center gap-1">
              <select
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
                className="rounded-lg border border-stone-200 bg-[#F7F8F3] px-2 py-1 text-[11px] font-semibold"
                aria-label="Select Karnataka district"
              >
                {(weather.districts || ["Bengaluru", "Mandya", "Mysuru"]).map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={useGpsWeather}
                className="p-1.5 rounded-lg border border-stone-200 bg-[#F7F8F3] text-[#174D35]"
                title="Use GPS location"
              >
                <MapPin className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
          <p className="text-stone-700 font-medium">
            {lang === "kn" ? weather.message_kn : weather.message_en}
          </p>
        </section>
      )}

      {/* Screen 4 — Crop & Pest Questions */}
      <section className="bg-white rounded-3xl p-4 sm:p-5 border border-stone-200/80 shadow-xs space-y-4">
        {confirmedProduct ? (
          <div className="inline-flex flex-wrap items-center gap-1.5 px-3 py-1.5 rounded-full bg-emerald-50 border border-emerald-200 text-xs font-bold text-[#174D35]">
            <span>{confirmedProduct.productName}</span>
            <span>•</span>
            <span>{confirmedProduct.formulation}</span>
          </div>
        ) : (
          <div className="p-3 rounded-2xl bg-amber-50 border border-amber-300 text-xs text-amber-950">
            {lang === "kn"
              ? "ಮೊದಲು ಬಾಟಲಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ ಅಥವಾ ಪಟ್ಟಿಯಿಂದ ಆಯ್ಕೆಮಾಡಿ."
              : "Scan a bottle or pick one from Verified Library first."}
          </div>
        )}

        {/* Known Recorded Combinations for This Bottle */}
        {knownUses.length > 0 && (
          <div className="p-3 rounded-2xl bg-[#F7F8F3] border border-stone-200 space-y-2">
            <div className="text-[11px] font-bold text-stone-600">
              {lang === "kn" ? "ಈ ಬಾಟಲಿಗೆ ದಾಖಲಾದ ಬೆಳೆಗಳು:" : "Recorded uses for this bottle (1-tap):"}
            </div>
            <div className="flex flex-wrap gap-1.5">
              {knownUses.map((u) => {
                const targetCrop = u.crop === "*" ? "Cotton" : u.crop;
                const targetPest = u.crop === "*" ? "Aphids and Jassids" : u.pest;
                const active =
                  selectedCrop.toLowerCase() === targetCrop.toLowerCase() &&
                  selectedPest.toLowerCase() === targetPest.toLowerCase();
                return (
                  <button
                    key={u.id}
                    type="button"
                    onClick={() => {
                      setSelectedCrop(targetCrop);
                      setSelectedPest(targetPest);
                    }}
                    className={`px-2.5 py-1.5 rounded-xl text-[11px] font-semibold border ${
                      active
                        ? "ring-2 ring-[#174D35] bg-white border-[#174D35]"
                        : u.is_prohibited
                        ? "bg-red-50 border-red-200 text-red-900"
                        : u.phi_days === null
                        ? "bg-amber-50 border-amber-200 text-amber-900"
                        : "bg-emerald-50 border-emerald-200 text-emerald-900"
                    }`}
                  >
                    {u.is_prohibited ? "⛔ " : u.phi_days === null ? "⚠️ " : "✓ "}
                    {lang === "kn" ? `${u.crop_kn} • ${u.pest_kn}` : `${u.crop === "*" ? "Discontinued" : u.crop} • ${u.pest}`}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Question 1: What crop are you growing? */}
        <div className="space-y-2">
          <label className="block text-sm font-extrabold text-[#174D35]">
            {lang === "kn" ? "1. ನೀವು ಯಾವ ಬೆಳೆ ಬೆಳೆಯುತ್ತಿದ್ದೀರಿ?" : "1. What crop are you growing?"}
          </label>
          <div className="relative">
            <Search className="w-4 h-4 text-stone-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={cropSearch}
              onChange={(e) => setCropSearch(e.target.value)}
              placeholder={lang === "kn" ? "ಬೆಳೆ ಹುಡುಕಿ..." : "Search crop..."}
              className="w-full rounded-xl border border-stone-200 bg-[#F7F8F3] pl-9 pr-3 py-2 text-xs"
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            {filteredCrops.map((c) => {
              const active = selectedCrop.toLowerCase() === c.en.toLowerCase();
              return (
                <button
                  key={c.en}
                  onClick={() => setSelectedCrop(c.en)}
                  className={`p-3 rounded-2xl border text-left transition-all ${
                    active
                      ? "bg-[#174D35] text-white border-[#174D35] shadow-xs"
                      : "bg-[#F7F8F3] hover:bg-stone-100 text-[#18221D] border-stone-200"
                  }`}
                >
                  <div className="font-bold text-sm">{c.kn}</div>
                  <div className={`text-[11px] ${active ? "text-emerald-200" : "text-stone-500"}`}>{c.en}</div>
                </button>
              );
            })}
          </div>
          <input
            type="text"
            value={selectedCrop}
            onChange={(e) => setSelectedCrop(e.target.value)}
            placeholder={lang === "kn" ? "ಅಥವಾ ಬೇರೆ ಬೆಳೆ ಹೆಸರು ಬರೆಯಿರಿ..." : "Or type crop name..."}
            className="w-full rounded-xl border border-stone-300 px-3 py-2 text-xs"
          />
        </div>

        {/* Question 2: Which pest are you targeting? */}
        <div className="space-y-2">
          <label className="block text-sm font-extrabold text-[#174D35]">
            {lang === "kn" ? "2. ಯಾವ ಕೀಟ / ರೋಗವನ್ನು ನಿಯಂತ್ರಿಸಬೇಕು?" : "2. Which pest are you targeting?"}
          </label>
          <div className="relative">
            <Search className="w-4 h-4 text-stone-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={pestSearch}
              onChange={(e) => setPestSearch(e.target.value)}
              placeholder={lang === "kn" ? "ಕೀಟ ಹುಡುಕಿ..." : "Search pest or disease..."}
              className="w-full rounded-xl border border-stone-200 bg-[#F7F8F3] pl-9 pr-3 py-2 text-xs"
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {filteredPests.map((p) => {
              const active = selectedPest.toLowerCase() === p.en.toLowerCase();
              return (
                <button
                  key={p.en}
                  onClick={() => setSelectedPest(p.en)}
                  className={`p-3 rounded-2xl border text-left transition-all ${
                    active
                      ? "bg-[#174D35] text-white border-[#174D35] shadow-xs"
                      : "bg-[#F7F8F3] hover:bg-stone-100 text-[#18221D] border-stone-200"
                  }`}
                >
                  <div className="font-bold text-sm">{p.kn}</div>
                  <div className={`text-[11px] ${active ? "text-emerald-200" : "text-stone-500"}`}>{p.en}</div>
                </button>
              );
            })}
          </div>
          <input
            type="text"
            value={selectedPest}
            onChange={(e) => setSelectedPest(e.target.value)}
            placeholder={lang === "kn" ? "ಅಥವಾ ಬೇರೆ ಕೀಟ ಬರೆಯಿರಿ..." : "Or type pest name..."}
            className="w-full rounded-xl border border-stone-300 px-3 py-2 text-xs"
          />
        </div>

        {errorMsg && (
          <div className="p-3 rounded-2xl bg-amber-50 border border-amber-300 text-xs text-amber-950">
            {errorMsg}
          </div>
        )}

        <button
          onClick={runVerification}
          disabled={loading}
          className="w-full py-3.5 px-4 rounded-2xl bg-[#174D35] hover:bg-[#113b28] text-white font-bold text-sm sm:text-base flex items-center justify-center gap-2 shadow-sm"
        >
          {loading ? (
            <>
              <Loader2 className="w-5 h-5 animate-spin" />
              <span>{lang === "kn" ? "ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ..." : "Checking Verified Records..."}</span>
            </>
          ) : (
            <>
              <span>{lang === "kn" ? "ಬಳಕೆ ಪರಿಶೀಲಿಸಿ" : "Verify Crop & Pest"}</span>
              <ArrowRight className="w-5 h-5" />
            </>
          )}
        </button>
      </section>

      {/* Collapsible AI Free-Text & Test Lab */}
      {!isOffline && (
        <section className="bg-white rounded-3xl border border-stone-200/80 shadow-xs overflow-hidden">
          <button
            onClick={() => setShowAiLab((v) => !v)}
            className="w-full px-4 py-3 flex items-center justify-between text-xs font-bold text-[#174D35]"
          >
            <span className="inline-flex items-center gap-1.5">
              <Sparkles className="w-4 h-4 text-[#2E9B62]" />
              <span>{lang === "kn" ? "AI ಪ್ರಶ್ನೆ ಮತ್ತು 5-ಪರೀಕ್ಷೆಗಳ ಲ್ಯಾಬ್" : "AI Free-Text Query & 5-Case Test Lab"}</span>
            </span>
            {showAiLab ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>

          {showAiLab && (
            <div className="p-4 pt-1 border-t border-stone-100 space-y-3">
              <div className="flex gap-2">
                <input
                  type="text"
                  value={aiQuery}
                  onChange={(e) => setAiQuery(e.target.value)}
                  className="flex-1 rounded-xl border border-stone-300 px-3 py-2 text-xs"
                />
                <button
                  onClick={runAiQuickQuery}
                  disabled={aiQuickLoading}
                  className="px-3.5 py-2 rounded-xl bg-[#174D35] text-white text-xs font-bold"
                >
                  {aiQuickLoading ? "..." : lang === "kn" ? "AI ಪರಿಶೀಲನೆ" : "AI Check"}
                </button>
              </div>
              <button
                onClick={runAiSuite}
                disabled={suiteLoading}
                className="w-full py-2 px-3 rounded-xl bg-stone-900 text-white text-xs font-bold inline-flex items-center justify-center gap-1.5"
              >
                {suiteLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <FlaskConical className="w-3.5 h-3.5" />}
                <span>{lang === "kn" ? "5-ಪರೀಕ್ಷೆಗಳ AI + ನಿಯಮ ಸೂಟ್ ಚಲಾಯಿಸಿ" : "Run Live 5-Case AI + Rule Suite"}</span>
              </button>

              {suiteReport && (
                <div className="space-y-1.5 text-xs">
                  <div className="font-bold text-[#2E9B62]">
                    {suiteReport.passed}/{suiteReport.total} Passed • {suiteReport.total_latency_ms} ms
                  </div>
                  {suiteReport.results.map((r) => (
                    <div key={r.id} className="p-2 rounded-xl bg-[#F7F8F3] border border-stone-200 flex justify-between gap-2">
                      <span className="truncate">{r.id}: {r.query}</span>
                      <span className="font-bold shrink-0">{r.actual}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
