"use client";

import React, { useState } from "react";
import { AlertTriangle, CheckCircle2, ChevronDown, ChevronUp, Code2, QrCode, ShieldAlert } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { StepProgressBar } from "@/components/StepProgressBar";
import { apiFetch } from "@/lib/api";
import { TraceabilityResult } from "@/types/krishi";

interface ConfirmResponse {
  confirmed: boolean;
  matched_product_id: string | null;
  match_status: string;
  decision_hint: "GREEN" | "RED" | "YELLOW";
  message_en: string;
  message_kn: string;
  product?: {
    id: string;
    product_name: string;
    formulation: string;
    active_ingredients: string[];
    concentration: string;
    is_demo: boolean;
  };
}

export function ConfirmProductScreen() {
  const {
    lang,
    scanResult,
    editableExtraction,
    setEditableExtraction,
    setConfirmedProduct,
    setScreen,
    isOffline,
    offlineBundle,
    traceabilityResult,
    setTraceabilityResult,
  } = useApp();

  const [farmerChecked, setFarmerChecked] = useState(false);
  const [selectedCandidateId, setSelectedCandidateId] = useState<string | null>(
    scanResult?.rag_candidates?.[0]?.product_id || null
  );
  const [showRawJson, setShowRawJson] = useState(false);
  const [showTraceability, setShowTraceability] = useState(false);
  const [qrInput, setQrInput] = useState<string>(
    scanResult?.extraction?.qr_code_payload || ""
  );
  const [traceLoading, setTraceLoading] = useState(false);
  const [confirmFeedback, setConfirmFeedback] = useState<ConfirmResponse | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const ext = editableExtraction || {
    product_name: "",
    formulation: "",
    active_ingredients: [],
    concentration: "",
    manufacturer: "",
    registration_information: "",
    batch_number: "",
    manufacturing_date: "",
    expiry_date: "",
    toxicity_band: "",
    dosage_instructions: [],
    crop_information: [],
    pest_information: [],
    ppe_instructions: [],
    first_aid_instructions: [],
    pre_harvest_interval: null,
    extraction_confidence: 0,
  };

  const isUncertain = !ext.product_name?.trim() || !ext.formulation?.trim();

  const updateField = (key: keyof typeof ext, val: string) => {
    setEditableExtraction({
      ...ext,
      [key]:
        key === "active_ingredients" || key === "dosage_instructions"
          ? val.split(",").map((s) => s.trim()).filter(Boolean)
          : val,
    });
    setConfirmFeedback(null);
  };

  const selectRagCandidate = (cand: NonNullable<typeof scanResult>["rag_candidates"][number]) => {
    setSelectedCandidateId(cand.product_id);
    setEditableExtraction({
      ...ext,
      product_name: cand.product_name,
      formulation: cand.formulation,
      active_ingredients: cand.active_ingredients,
      concentration: cand.concentration,
    });
    setConfirmFeedback(null);
  };

  const runTraceabilityCheck = async (overrideQr?: string) => {
    const payloadQr = overrideQr !== undefined ? overrideQr : qrInput;
    if (overrideQr !== undefined) setQrInput(overrideQr);
    setTraceLoading(true);
    try {
      const res = await apiFetch<TraceabilityResult>("/api/traceability/check", {
        method: "POST",
        body: JSON.stringify({
          product_name: ext.product_name,
          manufacturer: ext.manufacturer,
          registration_information: ext.registration_information,
          batch_number: ext.batch_number,
          manufacturing_date: ext.manufacturing_date,
          expiry_date: ext.expiry_date,
          qr_payload: payloadQr || null,
        }),
      });
      setTraceabilityResult(res);
    } catch {
      // Ignore quietly offline
    } finally {
      setTraceLoading(false);
    }
  };

  const handleConfirm = async () => {
    setSubmitting(true);
    setConfirmFeedback(null);
    const productName = (ext.product_name || "").trim();
    const formulation = (ext.formulation || "").trim();

    if (isUncertain) {
      setConfirmFeedback({
        confirmed: false,
        matched_product_id: null,
        match_status: "UNCERTAIN",
        decision_hint: "YELLOW",
        message_en: "Product name or exact formulation is missing. Green approval is blocked until filled and confirmed.",
        message_kn: "ಔಷಧಿ ಹೆಸರು ಅಥವಾ ರೂಪ (Formulation) ಸ್ಪಷ್ಟವಾಗಿಲ್ಲ. ದೃಢೀಕರಿಸುವ ಮೊದಲು ಭರ್ತಿ ಮಾಡಿ.",
      });
      setSubmitting(false);
      return;
    }

    if (!farmerChecked) {
      setConfirmFeedback({
        confirmed: false,
        matched_product_id: null,
        match_status: "UNCONFIRMED",
        decision_hint: "YELLOW",
        message_en: "Please tick the confirmation box after checking the physical bottle.",
        message_kn: "ಬಾಟಲಿಯ ಮೇಲಿನ ಹೆಸರನ್ನು ಪರೀಕ್ಷಿಸಿ ದೃಢೀಕರಣ ಬಾಕ್ಸ್ ಟಿಕ್ ಮಾಡಿ.",
      });
      setSubmitting(false);
      return;
    }

    if (isOffline) {
      const matched = offlineBundle?.products.find(
        (p) => p.id === selectedCandidateId || p.product_name.toLowerCase() === productName.toLowerCase()
      );
      setConfirmedProduct({
        productId: matched?.id || null,
        productName,
        formulation,
        activeIngredients: ext.active_ingredients,
        concentration: ext.concentration || "",
        farmerConfirmed: true,
        isDemo: matched?.is_demo ?? false,
        matchStatus:
          matched && matched.formulation.toLowerCase() === formulation.toLowerCase()
            ? "EXACT_MATCH"
            : "NOT_FOUND",
      });
      setSubmitting(false);
      setScreen("verify");
      return;
    }

    try {
      const res = await apiFetch<ConfirmResponse>("/api/confirm-product", {
        method: "POST",
        body: JSON.stringify({
          scan_id: scanResult?.scan_id,
          product_id: selectedCandidateId,
          product_name: productName,
          formulation,
          active_ingredients: ext.active_ingredients,
          concentration: ext.concentration || null,
          farmer_confirmed: farmerChecked,
        }),
      });
      setConfirmFeedback(res);
      setConfirmedProduct({
        productId: res.matched_product_id,
        productName: res.product?.product_name || productName,
        formulation: res.product?.formulation || formulation,
        activeIngredients: res.product?.active_ingredients || ext.active_ingredients,
        concentration: res.product?.concentration || ext.concentration || "",
        farmerConfirmed: res.confirmed,
        isDemo: res.product?.is_demo ?? true,
        matchStatus: res.match_status,
      });

      if (res.match_status === "EXACT_MATCH") {
        setScreen("verify");
      }
    } catch (err) {
      setConfirmFeedback({
        confirmed: false,
        matched_product_id: null,
        match_status: "ERROR",
        decision_hint: "YELLOW",
        message_en: err instanceof Error ? err.message : "Confirmation error",
        message_kn: "ದೃಢೀಕರಣದಲ್ಲಿ ದೋಷವಾಗಿದೆ.",
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-4 animate-fade-up">
      <StepProgressBar
        activeStep={1}
        title={lang === "kn" ? "ಉತ್ಪನ್ನ ದೃಢೀಕರಿಸಿ" : "Confirm Product"}
        backTo="scan"
        rightSlot={
          scanResult ? (
            <button
              onClick={() => setShowRawJson((v) => !v)}
              className="w-9 h-9 rounded-full bg-white border border-stone-200 flex items-center justify-center text-stone-700"
              title="Toggle AI Extraction JSON"
            >
              <Code2 className="w-4 h-4" />
            </button>
          ) : null
        }
      />

      <div className="bg-white rounded-3xl p-4 sm:p-5 border border-stone-200/80 shadow-xs space-y-4">
        {/* Uncertainty Warning if identity/formulation missing */}
        {(isUncertain || scanResult?.uncertainty_blocked) && (
          <div className="p-3.5 rounded-2xl bg-amber-50 border border-amber-300 flex items-start gap-2.5 text-xs text-amber-950">
            <AlertTriangle className="w-5 h-5 shrink-0 text-amber-600 mt-0.5" />
            <div>
              <div className="font-bold">
                {lang === "kn" ? "ಉತ್ಪನ್ನದ ಗುರುತು ಅಸ್ಪಷ್ಟವಾಗಿದೆ" : "Uncertainty Detected — Approval Blocked"}
              </div>
              <p className="mt-0.5">
                {lang === "kn"
                  ? "ಬಾಟಲಿಯ ಹೆಸರು ಅಥವಾ ರೂಪ ಸ್ಪಷ್ಟವಾಗಿ ಓದಲಾಗಿಲ್ಲ. ಕೆಳಗಿನ ಮಾಹಿತಿಯನ್ನು ಸರಿಪಡಿಸಿ ಅಥವಾ ಪರಿಶೀಲಿತ ಪಟ್ಟಿಯಿಂದ ಆಯ್ಕೆಮಾಡಿ."
                  : "Product name or exact formulation could not be read reliably. Edit the fields below or select a verified match."}
              </p>
            </div>
          </div>
        )}

        {showRawJson && scanResult && (
          <pre className="p-3 rounded-2xl bg-stone-900 text-emerald-300 text-[11px] overflow-x-auto">
            {JSON.stringify({ ocr: scanResult.ocr_provider, extraction: ext }, null, 2)}
          </pre>
        )}

        {/* RAG Database Candidates */}
        {scanResult && scanResult.rag_candidates.length > 0 && (
          <div className="space-y-2">
            <div className="text-xs font-bold text-[#174D35]">
              {lang === "kn" ? "ಪರಿಶೀಲಿತ ಡೇಟಾಬೇಸ್ ಹೋಲಿಕೆ:" : "Verified Database Match (Tap to Apply):"}
            </div>
            {scanResult.rag_candidates.map((cand) => (
              <button
                key={cand.product_id}
                onClick={() => selectRagCandidate(cand)}
                className={`w-full p-3 rounded-2xl border text-left transition-colors ${
                  selectedCandidateId === cand.product_id
                    ? "bg-emerald-50/70 border-[#2E9B62]"
                    : "bg-[#F7F8F3] border-stone-200"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-sm text-[#18221D]">{cand.product_name}</span>
                  {cand.is_demo && (
                    <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-900 text-[10px] font-bold">
                      DEMO
                    </span>
                  )}
                </div>
                <div className="text-xs text-stone-600 mt-0.5">
                  {cand.formulation} • {cand.active_ingredients.join(", ")}
                </div>
              </button>
            ))}
          </div>
        )}

        {/* Editable Fields */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="sm:col-span-2">
            <label className="block text-xs font-bold text-stone-600 mb-1">
              {lang === "kn" ? "ಔಷಧಿ ಹೆಸರು *" : "Product Name *"}
            </label>
            <input
              type="text"
              value={ext.product_name || ""}
              onChange={(e) => updateField("product_name", e.target.value)}
              placeholder="e.g. Chlorantraniliprole 18.5% SC"
              className="w-full rounded-2xl border border-stone-300 px-3.5 py-2.5 text-sm font-semibold"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-stone-600 mb-1">
              {lang === "kn" ? "ರೂಪ (Formulation) *" : "Formulation *"}
            </label>
            <input
              type="text"
              value={ext.formulation || ""}
              onChange={(e) => updateField("formulation", e.target.value)}
              placeholder="e.g. 18.5% SC"
              className="w-full rounded-2xl border border-stone-300 px-3.5 py-2.5 text-sm font-semibold"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-stone-600 mb-1">
              {lang === "kn" ? "ಪ್ರಮಾಣ (Concentration)" : "Concentration"}
            </label>
            <input
              type="text"
              value={ext.concentration || ""}
              onChange={(e) => updateField("concentration", e.target.value)}
              placeholder="e.g. 18.5% w/w"
              className="w-full rounded-2xl border border-stone-300 px-3.5 py-2.5 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-stone-600 mb-1">
              {lang === "kn" ? "ಸಕ್ರಿಯ ಘಟಕ" : "Active Ingredient"}
            </label>
            <input
              type="text"
              value={ext.active_ingredients.join(", ")}
              onChange={(e) => updateField("active_ingredients", e.target.value)}
              placeholder="Unknown"
              className="w-full rounded-2xl border border-stone-300 px-3.5 py-2.5 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-stone-600 mb-1">
              {lang === "kn" ? "ಅವಧಿ ಮುಗಿಯುವ ದಿನಾಂಕ" : "Expiry Date (if printed)"}
            </label>
            <input
              type="text"
              value={ext.expiry_date || ""}
              onChange={(e) => updateField("expiry_date", e.target.value)}
              placeholder="Not printed"
              className="w-full rounded-2xl border border-stone-300 px-3.5 py-2.5 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-xs font-bold text-stone-600 mb-1">
              {lang === "kn" ? "ಬಾಟಲಿ ಮೇಲಿನ ಪ್ರಮಾಣ ಸೂಚನೆ" : "Extracted Dosage Info (From Label)"}
            </label>
            <input
              type="text"
              value={ext.dosage_instructions.join(", ")}
              onChange={(e) => updateField("dosage_instructions", e.target.value)}
              placeholder="None extracted"
              className="w-full rounded-2xl border border-stone-300 px-3.5 py-2.5 text-sm"
            />
          </div>
        </div>

        {/* 3-Layer QR & Batch Traceability Prototype */}
        <div className="rounded-2xl border border-stone-200 bg-[#F7F8F3] p-3.5 space-y-2.5">
          <button
            type="button"
            onClick={() => setShowTraceability((v) => !v)}
            className="w-full flex items-center justify-between text-xs font-bold text-[#174D35]"
          >
            <span className="flex items-center gap-2">
              <QrCode className="w-4 h-4 text-[#2E9B62]" />
              {lang === "kn"
                ? "3-ಹಂತದ QR ಮತ್ತು ಬ್ಯಾಚ್ ಪರಿಶೀಲನೆ (ಪ್ರಾಯೋಗಿಕ)"
                : "3-Layer QR & Batch Traceability Check (Prototype)"}
            </span>
            {showTraceability ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>

          {showTraceability && (
            <div className="space-y-2.5 pt-1 border-t border-stone-200/80 text-xs">
              <p className="text-[11px] text-stone-600">
                {lang === "kn"
                  ? "QR ಕೋಡ್ ಅಥವಾ GS1 UID ಸಂಖ್ಯೆಯನ್ನು ಪರಿಶೀಲಿಸಿ. ಗಮನಿಸಿ: ದೇಶವ್ಯಾಪಿ ಸಾರ್ವಜನಿಕ API ಇಲ್ಲದ ಕಾರಣ, ಅಧಿಕೃತ ತಯಾರಕರ ದಾಖಲೆ ಇಲ್ಲದಿದ್ದರೆ 'ಪರಿಶೀಲಿಸಲಾಗಲಿಲ್ಲ' ಎಂದು ತೋರಿಸುತ್ತದೆ ('ನಕಲಿ' ಎಂದಲ್ಲ)."
                  : "Checks label expiry/batch, QR/GS1 Digital Link fields, and participating [DEMO] manufacturer registry (MATCH / MISMATCH / UNVERIFIED). Never labels missing QR as 'Fake'."}
              </p>

              <div className="flex gap-2">
                <input
                  type="text"
                  value={qrInput}
                  onChange={(e) => setQrInput(e.target.value)}
                  placeholder="Paste QR link / UID (e.g. KK-COR-2026-8841)"
                  className="flex-1 rounded-xl border border-stone-300 bg-white px-3 py-2 text-xs"
                />
                <button
                  type="button"
                  onClick={() => void runTraceabilityCheck()}
                  disabled={traceLoading}
                  className="px-3.5 py-2 rounded-xl bg-[#174D35] text-white font-bold text-xs shrink-0"
                >
                  {traceLoading ? "..." : lang === "kn" ? "ಪರಿಶೀಲಿಸಿ" : "Verify QR"}
                </button>
              </div>

              <div className="flex flex-wrap gap-1.5 text-[10px]">
                <button
                  type="button"
                  onClick={() =>
                    void runTraceabilityCheck(
                      "https://demo-mfg.krishikavach.in/01/08901234560012/10/DEMO-B2026-11/21/KK-COR-2026-8841?exp=2028-07"
                    )
                  }
                  className="px-2 py-1 rounded-lg bg-emerald-100 text-emerald-900 font-bold"
                >
                  Test [DEMO] MATCH QR
                </button>
                <button
                  type="button"
                  onClick={() =>
                    void runTraceabilityCheck(
                      "https://demo-mfg.krishikavach.in/01/08901234560012/10/WRONG-BATCH-99/21/KK-COR-2026-8841?exp=2028-07"
                    )
                  }
                  className="px-2 py-1 rounded-lg bg-red-100 text-red-900 font-bold"
                >
                  Test [DEMO] MISMATCH QR
                </button>
                <button
                  type="button"
                  onClick={() => void runTraceabilityCheck("")}
                  className="px-2 py-1 rounded-lg bg-amber-100 text-amber-900 font-bold"
                >
                  Test No QR (UNVERIFIED)
                </button>
              </div>

              {traceabilityResult && (
                <div
                  className={`p-3 rounded-xl border space-y-1.5 ${
                    traceabilityResult.overall_status === "MATCH"
                      ? "bg-emerald-50 border-emerald-300 text-emerald-950"
                      : traceabilityResult.overall_status === "MISMATCH"
                      ? "bg-red-50 border-red-300 text-red-950"
                      : "bg-amber-50 border-amber-300 text-amber-950"
                  }`}
                >
                  <div className="font-extrabold">
                    {lang === "kn" ? traceabilityResult.headline_kn : traceabilityResult.headline_en}
                  </div>
                  <p className="text-[11px] leading-relaxed">
                    {lang === "kn" ? traceabilityResult.summary_kn : traceabilityResult.summary_en}
                  </p>
                  <div className="space-y-1 pt-1 border-t border-black/10 text-[10px]">
                    {traceabilityResult.layers.map((layer) => (
                      <div key={layer.name} className="flex items-center justify-between gap-2">
                        <span className="font-semibold">{layer.name}</span>
                        <span className="font-bold">{layer.status}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Mandatory Farmer Confirmation Checkbox */}
        <label className="flex items-start gap-3 p-3.5 rounded-2xl bg-[#F7F8F3] border border-stone-300 cursor-pointer">
          <input
            type="checkbox"
            checked={farmerChecked}
            onChange={(e) => setFarmerChecked(e.target.checked)}
            className="mt-0.5 w-5 h-5 accent-[#174D35] rounded"
          />
          <span className="text-xs sm:text-sm font-semibold text-[#18221D]">
            {lang === "kn"
              ? "ನನ್ನ ಕೈಯಲ್ಲಿರುವ ಬಾಟಲಿಯ ಮೇಲಿನ ಔಷಧಿ ಹೆಸರು ಮತ್ತು ರೂಪ ಮೇಲಿನಂತೆಯೇ ಇದೆ ಎಂದು ಖಚಿತಪಡಿಸುತ್ತೇನೆ."
              : "I confirm the product name and formulation above match the physical bottle."}
          </span>
        </label>

        {confirmFeedback && confirmFeedback.match_status !== "EXACT_MATCH" && (
          <div className="p-3.5 rounded-2xl bg-amber-50 border border-amber-300 space-y-2 text-xs text-amber-950">
            <div className="flex items-center gap-2 font-bold">
              <ShieldAlert className="w-4 h-4 text-amber-700" />
              <span>YELLOW — {lang === "kn" ? confirmFeedback.message_kn : confirmFeedback.message_en}</span>
            </div>
            {confirmFeedback.confirmed && (
              <button
                onClick={() => setScreen("verify")}
                className="px-3 py-1.5 rounded-xl bg-[#174D35] text-white font-bold"
              >
                {lang === "kn" ? "ಮುಂದುವರಿಸಿ ಮತ್ತು ಲೈವ್ ವೆಬ್‌ನಲ್ಲಿ ಪರಿಶೀಲಿಸಿ →" : "Continue to Crop & Live Web Verification →"}
              </button>
            )}
          </div>
        )}

        <button
          onClick={handleConfirm}
          disabled={submitting}
          className="w-full py-3.5 px-4 rounded-2xl bg-[#174D35] hover:bg-[#113b28] text-white font-bold text-sm sm:text-base flex items-center justify-center gap-2 shadow-sm transition-colors"
        >
          <CheckCircle2 className="w-5 h-5 text-[#6EE7B7]" />
          <span>{lang === "kn" ? "ಉತ್ಪನ್ನ ದೃಢೀಕರಿಸಿ →" : "Confirm Product & Continue →"}</span>
        </button>
      </div>
    </div>
  );
}
