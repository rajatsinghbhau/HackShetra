"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  CalendarCheck2,
  ClipboardPlus,
  FlaskConical,
  QrCode,
  ShieldAlert,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { StepProgressBar } from "@/components/StepProgressBar";

export function HistoryScreen() {
  const {
    lang,
    sprayRecords,
    harvestReminders,
    saveSprayRecord,
    confirmedProduct,
    selectedCrop,
    selectedPest,
    verificationResult,
    dosageResult,
    demoMode,
    setSelectedPassportId,
    setScreen,
    showToast,
  } = useApp();

  const [showAddForm, setShowAddForm] = useState(Boolean(dosageResult?.allowed || confirmedProduct));
  const [recordModeFilter, setRecordModeFilter] = useState<"all" | "live" | "demo">(
    demoMode ? "all" : "live"
  );

  const [crop, setCrop] = useState(selectedCrop || "Tomato");
  const [pest, setPest] = useState(selectedPest || "Fruit Borer");
  const [appDate, setAppDate] = useState(new Date().toISOString().slice(0, 10));
  const [qty, setQty] = useState(String(dosageResult?.final_quantity || 4.5));
  const [unit, setUnit] = useState(dosageResult?.final_unit || "ml");
  const [tankCap, setTankCap] = useState(String(dosageResult?.tank_capacity_l || 15));
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);

  const visibleRecords = sprayRecords.filter((r) => {
    if (recordModeFilter === "live") return !r.is_demo;
    if (recordModeFilter === "demo") return r.is_demo;
    return true;
  });

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const prodName = confirmedProduct?.productName || "Chlorantraniliprole 18.5% SC";
      const form = confirmedProduct?.formulation || "18.5% SC";
      const active = confirmedProduct?.activeIngredients?.[0] || prodName.split(" ")[0];
      const phi = verificationResult?.matched_approved_use?.phi_days ?? null;
      const phiSource = verificationResult?.supporting_source
        ? `${verificationResult.supporting_source.publisher} (${verificationResult.supporting_source.checked_at})`
        : null;

      const res = await saveSprayRecord({
        product_id: confirmedProduct?.productId || null,
        product_name: prodName,
        formulation: form,
        active_ingredient: active,
        crop,
        pest,
        application_date: appDate,
        quantity_value: Number(qty) || 1,
        quantity_unit: unit,
        tank_capacity_l: tankCap ? Number(tankCap) : null,
        phi_days: phi,
        phi_source: phiSource,
        verification_state: verificationResult?.decision || "YELLOW",
        notes: notes || null,
        is_demo: false,
      });

      showToast(
        res.queuedOffline
          ? lang === "kn"
            ? "ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ ಉಳಿಸಲಾಗಿದೆ — ಇಂಟರ್ನೆಟ್ ಬಂದಾಗ ಸಿಂಕ್ ಆಗುತ್ತದೆ"
            : "Saved offline; will sync automatically when online."
          : lang === "kn"
          ? "ಸಿಂಪಡಣೆ ದಾಖಲೆ ಉಳಿಸಲಾಗಿದೆ!"
          : "Spray record saved!"
      );
      setShowAddForm(false);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Save failed");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4 animate-fade-up">
      <StepProgressBar
        activeStep={5}
        title={lang === "kn" ? "ನನ್ನ ಸಿಂಪಡಣೆ ದಾಖಲೆಗಳು" : "My Spray Records"}
        backTo="home"
        rightSlot={
          <button
            onClick={() => setShowAddForm((v) => !v)}
            className="w-9 h-9 rounded-full bg-[#174D35] text-white flex items-center justify-center shadow-xs"
            aria-label="Log new spray"
          >
            <ClipboardPlus className="w-4 h-4" />
          </button>
        }
      />

      {/* Harvest Reminders Summary */}
      {harvestReminders.length > 0 && (
        <section className="space-y-2">
          {harvestReminders.map((rem, idx) => (
            <div
              key={`${rem.crop}-${rem.is_demo}-${idx}`}
              className={`rounded-3xl p-4 border shadow-xs ${
                rem.status === "CALCULATED"
                  ? "bg-white border-[#2E9B62]/50"
                  : "bg-amber-50 border-amber-300"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2 font-bold text-sm text-[#174D35]">
                  {rem.status === "CALCULATED" ? (
                    <CalendarCheck2 className="w-5 h-5 text-[#2E9B62]" />
                  ) : (
                    <AlertTriangle className="w-5 h-5 text-amber-600" />
                  )}
                  <span>
                    {rem.crop} • {rem.spray_count} {lang === "kn" ? "ಸಿಂಪಡಣೆ" : "spray(s)"}
                  </span>
                </div>
                {rem.is_demo && (
                  <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-900 text-[10px] font-bold">
                    DEMO
                  </span>
                )}
              </div>
              <p className="text-xs sm:text-sm text-stone-800 mt-1.5 font-medium">
                {lang === "kn" ? rem.message_kn : rem.message_en}
              </p>
              {rem.status === "PHI_VERIFICATION_REQUIRED" && rem.records_requiring_verification.length > 0 && (
                <div className="mt-2 p-2.5 rounded-xl bg-white/90 border border-amber-200 text-xs text-amber-950">
                  <strong>
                    {lang === "kn" ? "PHI ಪರಿಶೀಲನೆ ಬಾಕಿ:" : "Requires PHI verification (date withheld):"}
                  </strong>{" "}
                  {rem.records_requiring_verification.map((r) => `${r.product_name} (${r.application_date})`).join(", ")}
                </div>
              )}
            </div>
          ))}
        </section>
      )}

      {/* Add Spray Form */}
      {showAddForm && (
        <form
          onSubmit={handleSave}
          className="bg-white rounded-3xl p-4 border-2 border-[#2E9B62] shadow-xs space-y-3"
        >
          <h2 className="text-sm font-extrabold text-[#174D35]">
            {lang === "kn" ? "ಹೊಸ ಸಿಂಪಡಣೆ ದಾಖಲಿಸಿ" : "Save New Spray Record"}
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs sm:text-sm">
            <div className="sm:col-span-2">
              <label className="block text-[11px] font-bold text-stone-500 mb-1">
                {lang === "kn" ? "ಔಷಧಿ" : "Product"}
              </label>
              <input
                type="text"
                readOnly
                value={confirmedProduct ? `${confirmedProduct.productName} (${confirmedProduct.formulation})` : "Manual / Unverified"}
                className="w-full rounded-xl border border-stone-200 bg-[#F7F8F3] px-3 py-2 text-xs font-bold"
              />
            </div>
            <div>
              <label className="block text-[11px] font-bold text-stone-500 mb-1">
                {lang === "kn" ? "ದಿನಾಂಕ" : "Spray Date"}
              </label>
              <input
                type="date"
                required
                value={appDate}
                onChange={(e) => setAppDate(e.target.value)}
                className="w-full rounded-xl border border-stone-300 px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-bold text-stone-500 mb-1">
                {lang === "kn" ? "ಬೆಳೆ" : "Crop"}
              </label>
              <input
                type="text"
                required
                value={crop}
                onChange={(e) => setCrop(e.target.value)}
                className="w-full rounded-xl border border-stone-300 px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-bold text-stone-500 mb-1">
                {lang === "kn" ? "ಕೀಟ" : "Pest"}
              </label>
              <input
                type="text"
                required
                value={pest}
                onChange={(e) => setPest(e.target.value)}
                className="w-full rounded-xl border border-stone-300 px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-bold text-stone-500 mb-1">
                {lang === "kn" ? "ಪ್ರಮಾಣ" : "Quantity"}
              </label>
              <div className="flex gap-1.5">
                <input
                  type="number"
                  step="0.1"
                  required
                  value={qty}
                  onChange={(e) => setQty(e.target.value)}
                  className="flex-1 rounded-xl border border-stone-300 px-2.5 py-2 text-xs"
                />
                <select
                  value={unit}
                  onChange={(e) => setUnit(e.target.value)}
                  className="rounded-xl border border-stone-300 px-2 py-2 text-xs bg-white"
                >
                  <option value="ml">ml</option>
                  <option value="g">g</option>
                </select>
              </div>
            </div>
            <div>
              <label className="block text-[11px] font-bold text-stone-500 mb-1">
                {lang === "kn" ? "ಟ್ಯಾಂಕ್ (ಲೀ)" : "Tank (L)"}
              </label>
              <input
                type="number"
                value={tankCap}
                onChange={(e) => setTankCap(e.target.value)}
                className="w-full rounded-xl border border-stone-300 px-3 py-2 text-xs"
              />
            </div>
            <div className="sm:col-span-2">
              <input
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder={lang === "kn" ? "ಟಿಪ್ಪಣಿ (ಐಚ್ಛಿಕ)" : "Optional field note..."}
                className="w-full rounded-xl border border-stone-300 px-3 py-2 text-xs"
              />
            </div>
          </div>
          <div className="flex gap-2">
            <button
              type="submit"
              disabled={saving}
              className="flex-1 py-2.5 rounded-xl bg-[#174D35] text-white font-bold text-xs sm:text-sm"
            >
              {saving ? "..." : lang === "kn" ? "ದಾಖಲೆ ಉಳಿಸಿ" : "Save Spray Record"}
            </button>
            <button
              type="button"
              onClick={() => setShowAddForm(false)}
              className="px-4 py-2.5 rounded-xl bg-stone-100 text-stone-700 font-semibold text-xs"
            >
              {lang === "kn" ? "ರದ್ದು" : "Cancel"}
            </button>
          </div>
        </form>
      )}

      {/* Chronological Timeline Header + Filter */}
      <div className="flex items-center justify-between px-1">
        <span className="text-xs font-extrabold uppercase tracking-wider text-stone-500">
          {lang === "kn" ? "ಸಿಂಪಡಣೆ ಟೈಮ್‌ಲೈನ್" : "Spray Timeline"}
        </span>
        <div className="flex gap-1 bg-white p-1 rounded-full border border-stone-200 text-[11px] font-bold">
          {(["all", "live", "demo"] as const).map((m) => (
            <button
              key={m}
              onClick={() => setRecordModeFilter(m)}
              className={`px-2.5 py-1 rounded-full ${
                recordModeFilter === m ? "bg-[#174D35] text-white" : "text-stone-500"
              }`}
            >
              {m === "all" ? (lang === "kn" ? "ಎಲ್ಲಾ" : "All") : m === "live" ? "Live" : "Demo"}
            </button>
          ))}
        </div>
      </div>

      {/* Chronological Timeline Cards */}
      <div className="relative pl-5 space-y-3 before:absolute before:left-2 before:top-3 before:bottom-3 before:w-0.5 before:bg-[#2E9B62]/30">
        {visibleRecords.map((rec) => (
          <div key={rec.id} className="relative">
            <span
              className={`absolute -left-[17px] top-5 w-3 h-3 rounded-full border-2 border-[#F7F8F3] ${
                rec.verification_state === "GREEN"
                  ? "bg-[#2E9B62]"
                  : rec.verification_state === "RED"
                  ? "bg-red-600"
                  : "bg-amber-500"
              }`}
            />
            <div className="bg-white rounded-3xl p-4 border border-stone-200/80 shadow-xs space-y-2.5">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 rounded-2xl bg-[#F7F8F3] border border-stone-200 flex items-center justify-center shrink-0">
                    <FlaskConical className="w-5 h-5 text-[#174D35]" />
                  </div>
                  <div>
                    <div className="font-bold text-sm text-[#18221D]">
                      {rec.product_name}{" "}
                      <span className="text-xs font-medium text-stone-500">({rec.crop})</span>
                    </div>
                    <div className="text-xs text-stone-500 mt-0.5">
                      {rec.application_date} • {rec.quantity_value} {rec.quantity_unit}
                      {rec.tank_capacity_l ? ` • ${rec.tank_capacity_l} L` : ""}
                    </div>
                  </div>
                </div>
                {rec.is_demo && (
                  <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-900 text-[10px] font-bold">
                    DEMO
                  </span>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2">
                {rec.phi_days !== null && rec.earliest_harvest_date ? (
                  <div className="space-y-0.5">
                    <span className="inline-block px-2.5 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-[#174D35] text-xs font-bold">
                      PHI: {rec.phi_days} {lang === "kn" ? "ದಿನಗಳು" : "days"}
                    </span>
                    <div className="text-xs font-semibold text-stone-700">
                      {lang === "kn" ? "ಕೊಯ್ಲು ದಿನಾಂಕ:" : "Harvest after:"}{" "}
                      <strong>{rec.earliest_harvest_date}</strong>
                    </div>
                  </div>
                ) : (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-amber-50 border border-amber-200 text-amber-900 text-xs font-bold">
                    <ShieldAlert className="w-3.5 h-3.5" />
                    {lang === "kn" ? "PHI ಪರಿಶೀಲನೆ ಬಾಕಿ" : "PHI verification required"}
                  </span>
                )}

                {!rec.pending_sync && (
                  <button
                    onClick={() => {
                      setSelectedPassportId(rec.id);
                      setScreen("passport");
                    }}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#F7F8F3] hover:bg-emerald-50 border border-stone-200 text-xs font-bold text-[#174D35]"
                  >
                    <QrCode className="w-3.5 h-3.5 text-[#2E9B62]" />
                    <span>{lang === "kn" ? "QR ಪಾಸ್‌ಪೋರ್ಟ್" : "QR Passport"}</span>
                  </button>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Explicit Residue Certificate Disclaimer */}
      <div className="p-3.5 rounded-2xl bg-white border border-stone-200 text-[11px] text-stone-600 flex items-start gap-2">
        <ShieldAlert className="w-4 h-4 text-[#174D35] shrink-0 mt-0.5" />
        <span>
          {lang === "kn"
            ? "ಇದು ಕೇವಲ ಸಿಂಪಡಣೆ ಇತಿಹಾಸದ ದಾಖಲೆಯಾಗಿದೆ, ಪ್ರಯೋಗಾಲಯದ ರಾಸಾಯನಿಕ ಅವಶೇಷ ಪ್ರಮಾಣಪತ್ರವಲ್ಲ."
            : "This is a spray-history record, not a laboratory pesticide-residue certificate."}
        </span>
      </div>
    </div>
  );
}
