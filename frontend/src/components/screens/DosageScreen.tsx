"use client";

import React, { useState } from "react";
import { AlertTriangle, CheckCircle2, ChevronRight, ShieldAlert } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { StepProgressBar } from "@/components/StepProgressBar";
import { apiFetch } from "@/lib/api";
import { DosageResult } from "@/types/krishi";

export function DosageScreen() {
  const {
    lang,
    confirmedProduct,
    verificationResult,
    dosageResult,
    setDosageResult,
    setScreen,
    isOffline,
  } = useApp();

  const [tankCapacity, setTankCapacity] = useState<string>("15");
  const [tankCount, setTankCount] = useState<string>("1");
  const [treatedAreaHa, setTreatedAreaHa] = useState<string>("1");
  const [waterPerHa, setWaterPerHa] = useState<string>(
    String(verificationResult?.matched_approved_use?.water_volume_l_per_ha || 500)
  );
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const approvedUse = verificationResult?.matched_approved_use;
  const isGreen = verificationResult?.decision === "GREEN" && approvedUse;
  const isPerHectare = approvedUse?.dosage_unit?.endsWith("/ha");

  const handleCalculate = async () => {
    setErrorMsg(null);
    if (!verificationResult || !approvedUse || !confirmedProduct) {
      setErrorMsg(
        lang === "kn"
          ? "ಮೊದಲು ಹಸಿರು (GREEN) ಪರಿಶೀಲನೆ ಪೂರ್ಣಗೊಳಿಸಿ."
          : "Complete a GREEN verification check before calculating dosage."
      );
      return;
    }

    const cap = Number(tankCapacity);
    const cnt = Number(tankCount) || 1;
    if (!cap || cap <= 0) {
      setErrorMsg(lang === "kn" ? "ಟ್ಯಾಂಕ್ ಸಾಮರ್ಥ್ಯವನ್ನು ನಮೂದಿಸಿ." : "Enter a valid tank capacity.");
      return;
    }

    if (isOffline && verificationResult.decision === "GREEN") {
      const val = approvedUse.dosage_value;
      const unit = approvedUse.dosage_unit;
      if (!val || !unit) {
        setErrorMsg("Missing dosage in cache.");
        return;
      }
      const outUnit = unit.startsWith("ml") ? "ml" : "g";
      let finalQty = 0;
      let totalQty = 0;
      let formula = "";
      if (unit === "ml/L" || unit === "g/L") {
        finalQty = Math.round(val * cap * 100) / 100;
        totalQty = Math.round(finalQty * cnt * 100) / 100;
        formula = `${val} ${unit} × ${cap} L = ${finalQty} ${outUnit}`;
      } else if (unit === "ml/ha" || unit === "g/ha") {
        const area = Number(treatedAreaHa);
        const waterHa = Number(waterPerHa);
        if (!area || !waterHa) {
          setErrorMsg("Enter treated area (ha) and water volume (L/ha).");
          return;
        }
        totalQty = Math.round(val * area * 100) / 100;
        const tanksNeeded = (waterHa * area) / cap;
        finalQty = Math.round((totalQty / tanksNeeded) * 100) / 100;
        formula = `${val} ${unit} × ${area} ha = ${totalQty} ${outUnit} total (≈ ${finalQty} ${outUnit}/tank)`;
      } else {
        finalQty = val;
        totalQty = Math.round(val * cnt * 100) / 100;
        formula = `${val} ${unit} × ${cnt} tank(s) = ${totalQty} ${outUnit}`;
      }

      const capMl = (verificationResult.matched_product as { calibrated_cap_ml?: number | null } | null)
        ?.calibrated_cap_ml;
      setDosageResult({
        allowed: true,
        message_en: `Verified mix: ${finalQty} ${outUnit} per tank.`,
        message_kn: `ಪರಿಶೀಲಿತ ಅಳತೆ: ಪ್ರತಿ ಟ್ಯಾಂಕ್‌ಗೆ ${finalQty} ${outUnit}.`,
        verified_dosage_value: val,
        verified_dosage_unit: unit,
        tank_capacity_l: cap,
        calculation_formula: formula,
        final_quantity: finalQty,
        final_unit: outUnit,
        total_all_tanks_quantity: totalQty,
        source_reference: verificationResult.supporting_source,
        smart_measure:
          outUnit === "ml" && capMl
            ? {
                calibrated_cap_available: true,
                calibrated_cap_ml: capMl,
                caps_per_tank: Math.round((finalQty / capMl) * 100) / 100,
                recommendation_en: `${Math.round((finalQty / capMl) * 100) / 100} calibrated cap(s) (${capMl} ml each)`,
                recommendation_kn: `ಪ್ರತಿ ಟ್ಯಾಂಕ್‌ಗೆ ${Math.round((finalQty / capMl) * 100) / 100} ಬಾಟಲಿ ಮುಚ್ಚಳ (${capMl} ml)`,
              }
            : {
                calibrated_cap_available: false,
                calibrated_cap_ml: null,
                caps_per_tank: null,
                recommendation_en: "Use a graduated measuring cylinder or spoon (never guess bottle cap size).",
                recommendation_kn: "ಅಳತೆ ಕಪ್ ಅಥವಾ ಚಮಚವನ್ನು ಬಳಸಿ.",
              },
      });
      return;
    }

    setLoading(true);
    try {
      const res = await apiFetch<DosageResult>("/api/calculate-dose", {
        method: "POST",
        body: JSON.stringify({
          product_id: confirmedProduct.productId || approvedUse.product_id,
          approved_use_id: approvedUse.id,
          verification_decision: verificationResult.decision,
          formulation_confirmed: confirmedProduct.farmerConfirmed,
          tank_capacity_l: cap,
          tank_count: cnt,
          treated_area_ha: isPerHectare ? Number(treatedAreaHa) || null : null,
          water_volume_l_per_ha: isPerHectare ? Number(waterPerHa) || null : null,
        }),
      });
      setDosageResult(res);
      if (!res.allowed) {
        setErrorMsg(lang === "kn" ? res.message_kn : res.message_en);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Calculation error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4 animate-fade-up">
      <StepProgressBar
        activeStep={3}
        title={lang === "kn" ? "ಪ್ರಮಾಣ ಅಳತೆ" : "Measure Dosage"}
        backTo="verify"
      />

      {!isGreen ? (
        <div className="bg-white rounded-3xl p-5 border border-amber-300 shadow-xs space-y-3">
          <div className="flex items-center gap-2 font-bold text-sm text-amber-950">
            <AlertTriangle className="w-5 h-5 text-amber-600" />
            <span>
              {lang === "kn"
                ? "ಹಸಿರು ಅನುಮೋದನೆ ಇಲ್ಲದೆ ಲೆಕ್ಕಾಚಾರ ತಡೆಯಲಾಗಿದೆ"
                : "Dosage Calculation Locked Until Verified GREEN"}
            </span>
          </div>
          <p className="text-xs text-stone-600">
            {lang === "kn"
              ? "ಅನಿಶ್ಚಿತ ಅಥವಾ ನಿಷೇಧಿತ ಔಷಧಿಗಳಿಗೆ ಪ್ರಮಾಣ ಲೆಕ್ಕಾಚಾರ ಮಾಡಲಾಗುವುದಿಲ್ಲ."
              : "KrishiKavach never guesses or calculates a spray mix unless the crop, pest, and formulation are verified GREEN."}
          </p>
          <button
            onClick={() => setScreen("verify")}
            className="w-full py-3 rounded-2xl bg-[#174D35] text-white text-xs font-bold"
          >
            {lang === "kn" ? "ಪರಿಶೀಲನೆಗೆ ಹಿಂತಿರುಗಿ" : "Go to Verification"}
          </button>
        </div>
      ) : (
        <div className="space-y-3.5">
          {/* Tank Capacity Card (Matching Reference Sprayer Visual) */}
          <div className="bg-white rounded-3xl p-4 border border-stone-200/80 shadow-xs space-y-3">
            <div className="flex items-center gap-4">
              <div className="w-16 h-16 rounded-2xl bg-[#F7F8F3] border border-stone-200 flex items-center justify-center shrink-0">
                <svg viewBox="0 0 64 64" className="w-11 h-11" aria-hidden="true">
                  <rect x="18" y="16" width="28" height="38" rx="6" fill="#2563EB" />
                  <rect x="25" y="10" width="14" height="6" rx="2" fill="#1E40AF" />
                  <path d="M46 24h6v20h-4" stroke="#18221D" strokeWidth="3" fill="none" strokeLinecap="round" />
                </svg>
              </div>
              <div className="flex-1">
                <div className="text-xs font-bold text-stone-500">
                  {lang === "kn" ? "ಟ್ಯಾಂಕ್ ಸಾಮರ್ಥ್ಯ" : "Tank Capacity"}
                </div>
                <div className="flex items-baseline gap-2 mt-0.5">
                  <input
                    type="number"
                    min={1}
                    max={2000}
                    value={tankCapacity}
                    onChange={(e) => setTankCapacity(e.target.value)}
                    className="w-20 text-3xl font-extrabold text-[#18221D] bg-transparent border-b-2 border-stone-200 focus:border-[#2E9B62] outline-none"
                    aria-label="Tank capacity in litres"
                  />
                  <span className="text-lg font-bold text-stone-700">
                    {lang === "kn" ? "ಲೀಟರ್" : "Litres"}
                  </span>
                </div>
              </div>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {["10", "15", "16", "20"].map((lit) => (
                <button
                  key={lit}
                  onClick={() => setTankCapacity(lit)}
                  className={`px-3.5 py-1.5 rounded-full text-xs font-bold border transition-colors ${
                    tankCapacity === lit
                      ? "bg-[#174D35] text-white border-[#174D35]"
                      : "bg-[#F7F8F3] text-stone-700 border-stone-200"
                  }`}
                >
                  {lit} L
                </button>
              ))}
              <div className="ml-auto flex items-center gap-1.5 text-xs">
                <span className="text-stone-500 font-semibold">{lang === "kn" ? "ಟ್ಯಾಂಕ್:" : "Tanks:"}</span>
                <input
                  type="number"
                  min={1}
                  max={500}
                  value={tankCount}
                  onChange={(e) => setTankCount(e.target.value)}
                  className="w-14 rounded-xl border border-stone-200 px-2 py-1 text-center font-bold"
                />
              </div>
            </div>

            {isPerHectare && (
              <div className="grid grid-cols-2 gap-2 pt-1">
                <div>
                  <label className="block text-[11px] font-bold text-stone-600 mb-1">
                    {lang === "kn" ? "ವಿಸ್ತೀರ್ಣ (ಹೆಕ್ಟೇರ್)" : "Area (Hectares) *"}
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min={0.05}
                    value={treatedAreaHa}
                    onChange={(e) => setTreatedAreaHa(e.target.value)}
                    className="w-full rounded-xl border border-stone-300 px-3 py-2 text-xs font-bold"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-stone-600 mb-1">
                    {lang === "kn" ? "ನೀರು (L/ha)" : "Water (L/ha) *"}
                  </label>
                  <input
                    type="number"
                    min={50}
                    value={waterPerHa}
                    onChange={(e) => setWaterPerHa(e.target.value)}
                    className="w-full rounded-xl border border-stone-300 px-3 py-2 text-xs font-bold"
                  />
                </div>
              </div>
            )}
          </div>

          {/* Verified Dosage Pill */}
          <div className="bg-white rounded-2xl p-3.5 border border-stone-200/80 shadow-xs text-center">
            <div className="text-xs font-semibold text-stone-500">
              {lang === "kn" ? "ಪರಿಶೀಲಿತ ಪ್ರಮಾಣ" : "Verified Dosage"}
            </div>
            <div className="text-2xl font-extrabold text-[#174D35] mt-0.5">
              {approvedUse.dosage_value} {approvedUse.dosage_unit}
            </div>
          </div>

          {errorMsg && (
            <div className="p-3 rounded-2xl bg-amber-50 border border-amber-300 text-xs text-amber-950">
              {errorMsg}
            </div>
          )}

          <button
            onClick={handleCalculate}
            disabled={loading}
            className="w-full py-3.5 px-4 rounded-2xl bg-[#174D35] hover:bg-[#113b28] text-white font-bold text-sm sm:text-base shadow-sm"
          >
            {loading
              ? lang === "kn"
                ? "ಲೆಕ್ಕಾಚಾರ ಮಾಡುತ್ತಿದೆ..."
                : "Calculating..."
              : lang === "kn"
              ? "ಪ್ರಮಾಣ ಲೆಕ್ಕಹಾಕಿ"
              : "Calculate Required Quantity"}
          </button>

          {/* Big Numeric Required Quantity Result */}
          {dosageResult?.allowed && (
            <div className="space-y-3 animate-fade-up">
              <div className="rounded-3xl p-4 bg-emerald-50 border-2 border-[#2E9B62] text-center space-y-1">
                <div className="text-xs font-bold text-[#174D35]">
                  {lang === "kn" ? "ಬೇಕಾಗುವ ನಿಖರ ಪ್ರಮಾಣ" : "Required Quantity"}
                </div>
                <div className="flex items-center justify-center gap-2">
                  <span className="text-4xl font-extrabold text-[#174D35]">
                    {dosageResult.final_quantity} {dosageResult.final_unit}
                  </span>
                  <CheckCircle2 className="w-7 h-7 text-[#2E9B62]" />
                </div>
                <div className="text-xs font-semibold text-stone-600">
                  {dosageResult.calculation_formula}
                </div>
              </div>

              {/* Calibrated Cap Conversion (ONLY if exact cap verified) */}
              {dosageResult.smart_measure && (
                <div className="bg-white rounded-3xl p-4 border border-stone-200/80 shadow-xs flex items-center gap-3.5">
                  <div className="w-12 h-12 rounded-2xl bg-emerald-50 border border-emerald-200 flex items-center justify-center shrink-0">
                    <svg viewBox="0 0 48 48" className="w-8 h-8" aria-hidden="true">
                      <rect x="12" y="14" width="24" height="14" rx="4" fill="#2E9B62" />
                      <path d="M10 28h28l-2 10H12l-2-10z" fill="#E5E7EB" />
                    </svg>
                  </div>
                  <div className="text-xs sm:text-sm">
                    {dosageResult.smart_measure.calibrated_cap_available ? (
                      <>
                        <div className="text-stone-500 font-semibold text-xs">
                          {lang === "kn" ? "ಬಾಟಲಿ ಮುಚ್ಚಳದ ಅಳತೆ:" : "That is (verified cap):"}
                        </div>
                        <div className="font-extrabold text-[#174D35] text-base">
                          {dosageResult.smart_measure.caps_per_tank}{" "}
                          {lang === "kn" ? "ಮುಚ್ಚಳ" : "calibrated cap(s)"}
                        </div>
                        <div className="text-[11px] text-stone-500">
                          1 cap = {dosageResult.smart_measure.calibrated_cap_ml} ml
                        </div>
                      </>
                    ) : (
                      <div className="font-semibold text-stone-700">
                        {lang === "kn"
                          ? dosageResult.smart_measure.recommendation_kn
                          : dosageResult.smart_measure.recommendation_en}
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Safety Reminder Card -> Jumps to Step 4 Protect */}
              <button
                onClick={() => setScreen("protection")}
                className="w-full p-4 rounded-2xl bg-amber-50 hover:bg-amber-100/70 border border-amber-300 flex items-center justify-between text-left transition-colors"
              >
                <div className="flex items-center gap-3">
                  <ShieldAlert className="w-6 h-6 text-amber-700 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-amber-950">
                      {lang === "kn" ? "ಸುರಕ್ಷತಾ ಸೂಚನೆ & PPE →" : "Next: Safety Reminder & PPE"}
                    </div>
                    <div className="text-xs text-amber-900">
                      {lang === "kn"
                        ? "ಸಿಂಪಡಿಸುವ ಮೊದಲು ಕೈಗವಸು ಮತ್ತು ಮಾಸ್ಕ್ ಪರಿಶೀಲಿಸಿ."
                        : "Check toxicity band, PPE & first-aid before mixing."}
                    </div>
                  </div>
                </div>
                <ChevronRight className="w-5 h-5 text-amber-800 shrink-0" />
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
