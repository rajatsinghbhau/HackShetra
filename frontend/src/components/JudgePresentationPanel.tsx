"use client";

import React from "react";
import { BookOpenCheck, CheckCircle2, Code2, FileCheck2, FlaskConical, Leaf, Play, RotateCcw, ShieldCheck } from "lucide-react";
import { useApp } from "@/context/AppContext";

export function JudgePresentationPanel() {
  const {
    screen,
    setScreen,
    scanResult,
    confirmedProduct,
    verificationResult,
    dosageResult,
    runDemoScenario,
    resetDemoData,
    lang,
  } = useApp();

  return (
    <aside className="bg-white rounded-3xl border border-stone-200/90 shadow-sm p-5 space-y-4 h-fit sticky top-20">
      <div className="flex items-center justify-between gap-2 border-b border-stone-100 pb-3">
        <div>
          <span className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#2E9B62]">
            <FlaskConical className="w-3.5 h-3.5" />
            Judge Presentation Deck
          </span>
          <h2 className="text-base font-bold text-[#174D35] mt-0.5">
            Live Pipeline & Evidence Inspector
          </h2>
        </div>
        <button
          onClick={resetDemoData}
          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-stone-100 hover:bg-stone-200 text-xs font-semibold text-stone-800"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          Reset Demo
        </button>
      </div>

      {/* 1-Click Scenario Deck */}
      <div className="space-y-2">
        <div className="text-xs font-bold text-stone-700">1-Click Live Workflow Scenarios</div>
        <div className="grid grid-cols-1 gap-1.5 text-xs">
          {(
            [
              ["A", "Scenario A (GREEN)", "Coragen 18.5% SC → Tomato Fruit Borer", "border-emerald-200 bg-emerald-50/70 text-emerald-950"],
              ["B", "Scenario B (RED)", "Monocrotophos 36% SL → Tomato (Prohibited)", "border-red-200 bg-red-50/70 text-red-950"],
              ["C", "Scenario C (YELLOW)", "Blurry/Unknown Bottle → Uncertainty Blocks", "border-amber-200 bg-amber-50/70 text-amber-950"],
              ["D", "Scenario D (MEASURE)", "0.3 ml/L × 15 L Tank + Calibrated Cap", "border-emerald-200 bg-emerald-50/70 text-emerald-950"],
              ["E", "Scenario E (MISSING PHI)", "Mancozeb on Tomato → No harvest date", "border-amber-200 bg-amber-50/70 text-amber-950"],
            ] as const
          ).map(([key, title, desc, cls]) => (
            <button
              key={key}
              onClick={() => runDemoScenario(key)}
              className={`p-2.5 rounded-xl border text-left flex items-center justify-between gap-2 hover:brightness-95 transition-all ${cls}`}
            >
              <div>
                <div className="font-bold">{title}</div>
                <div className="text-[11px] opacity-85">{desc}</div>
              </div>
              <Play className="w-4 h-4 shrink-0" />
            </button>
          ))}
        </div>
      </div>

      {/* Live Pipeline State */}
      <div className="p-3.5 rounded-2xl bg-[#F7F8F3] border border-stone-200 space-y-2 text-xs">
        <div className="font-bold text-[#174D35] flex items-center gap-1.5">
          <ShieldCheck className="w-4 h-4 text-[#2E9B62]" />
          Active State ({screen.toUpperCase()} • {lang.toUpperCase()})
        </div>
        <div className="space-y-1 text-stone-700">
          <div>
            <strong>Confirmed Product:</strong>{" "}
            {confirmedProduct ? `${confirmedProduct.productName} (${confirmedProduct.formulation})` : "Not confirmed yet"}
          </div>
          <div>
            <strong>Rule Decision:</strong>{" "}
            {verificationResult ? (
              <span
                className={`px-1.5 py-0.5 rounded font-bold text-white text-[10px] ${
                  verificationResult.decision === "GREEN"
                    ? "bg-[#2E9B62]"
                    : verificationResult.decision === "RED"
                    ? "bg-red-600"
                    : "bg-amber-600"
                }`}
              >
                {verificationResult.decision}
              </span>
            ) : (
              "Pending"
            )}
          </div>
          <div>
            <strong>Dosage Output:</strong>{" "}
            {dosageResult?.allowed
              ? `${dosageResult.final_quantity} ${dosageResult.final_unit} per tank`
              : "Locked until GREEN"}
          </div>
        </div>
      </div>

      {/* Evidence & Extraction Trace */}
      {verificationResult?.supporting_source && (
        <div className="p-3 rounded-2xl bg-emerald-50/50 border border-emerald-200 text-xs space-y-1">
          <div className="font-bold text-[#174D35] flex items-center gap-1.5">
            <FileCheck2 className="w-4 h-4" />
            Verified Source Evidence
          </div>
          <div className="text-stone-800">{verificationResult.supporting_source.document_title}</div>
          <div className="text-[11px] text-stone-500">
            {verificationResult.supporting_source.publisher} • Checked {verificationResult.supporting_source.checked_at}
          </div>
        </div>
      )}

      {scanResult && (
        <details className="rounded-2xl border border-stone-200 bg-stone-50 p-3 text-xs">
          <summary className="cursor-pointer font-bold text-stone-800 flex items-center gap-1.5">
            <Code2 className="w-4 h-4 text-[#174D35]" />
            AI Extraction JSON ({scanResult.ocr_provider})
          </summary>
          <pre className="mt-2 p-2.5 rounded-xl bg-stone-900 text-emerald-300 text-[10px] overflow-x-auto max-h-48">
            {JSON.stringify(scanResult.extraction, null, 2)}
          </pre>
        </details>
      )}

      <div className="flex flex-wrap gap-1.5 pt-1 text-[11px]">
        <button
          onClick={() => setScreen("crop-check")}
          className="px-2.5 py-1.5 rounded-lg bg-emerald-100 hover:bg-emerald-200 font-semibold text-[#174D35] inline-flex items-center gap-1"
        >
          <Leaf className="w-3.5 h-3.5" />
          2.0 Leaf Check
        </button>
        <button
          onClick={() => setScreen("library")}
          className="px-2.5 py-1.5 rounded-lg bg-stone-100 hover:bg-stone-200 font-semibold text-stone-800"
        >
          Verified Product Library
        </button>
        <button
          onClick={() => setScreen("passport")}
          className="px-2.5 py-1.5 rounded-lg bg-stone-100 hover:bg-stone-200 font-semibold text-stone-800 inline-flex items-center gap-1"
        >
          <CheckCircle2 className="w-3.5 h-3.5 text-[#2E9B62]" />
          Spray Passport
        </button>
      </div>

      {/* KrishiKavach 2.0 R&D Scope & Field Validation */}
      <details className="rounded-2xl border border-stone-200 bg-[#F7F8F3] p-3 text-[11px] text-stone-700">
        <summary className="cursor-pointer font-bold text-[#174D35] flex items-center gap-1.5">
          <BookOpenCheck className="w-4 h-4 text-[#2E9B62]" />
          KrishiKavach 2.0 R&amp;D Scope &amp; Mysuru KVK Plan
        </summary>
        <ul className="mt-2 space-y-1.5 list-disc pl-4">
          <li><strong>Datasets:</strong> PlantVillage (~54k lab), PlantDoc (~2.6k field), Karnataka Chilli Leaf Dataset (Bellary/Raichur, Feb 2026). Candidate edge models: MobileNetV3 / EfficientNet-B0.</li>
          <li><strong>Honesty Gap:</strong> Lab 99.35% vs unconstrained field ~31% — never assumes field accuracy without expert validation.</li>
          <li><strong>Traceability:</strong> Lok Sabha Feb 2025 (2.75% spurious) + MoA&amp;FW June 2025 GS1 QR rule. 3-layer prototype returns MATCH / MISMATCH / UNVERIFIED.</li>
          <li><strong>Mysuru Validation Targets:</strong> ICAR JSS KVK Suttur, JSS Agri Clinic Bandipalya, KVK V.C. Farm Mandya.</li>
        </ul>
      </details>
    </aside>
  );
}
