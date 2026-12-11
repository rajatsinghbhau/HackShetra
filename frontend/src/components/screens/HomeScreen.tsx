"use client";

import React, { useState } from "react";
import {
  ArrowRight,
  BookOpen,
  CalendarClock,
  ChevronDown,
  ChevronUp,
  ClipboardList,
  Leaf,
  Mic,
  RotateCcw,
  ScanLine,
  Sparkles,
  Volume2,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { isOfflineCacheFresh } from "@/lib/offline";
import { t } from "@/lib/i18n";

export function HomeScreen() {
  const {
    lang,
    setScreen,
    setVoiceOpen,
    speakText,
    sprayRecords,
    harvestReminders,
    offlineBundle,
    isOffline,
    demoMode,
    runDemoScenario,
    resetDemoData,
  } = useApp();

  const [showDemoTray, setShowDemoTray] = useState(false);
  const cacheFresh = isOfflineCacheFresh(offlineBundle);
  const firstReminder = harvestReminders[0] || null;

  return (
    <div className="space-y-4 animate-fade-up">
      {/* Greeting Hero */}
      <section className="relative overflow-hidden bg-white rounded-3xl p-5 border border-stone-200/80 shadow-xs">
        {/* Subtle decorative botanical accent */}
        <svg
          className="absolute -right-6 -top-6 w-36 h-36 text-[#2E9B62]/10 pointer-events-none"
          viewBox="0 0 120 120"
          fill="currentColor"
          aria-hidden="true"
        >
          <path d="M96 16C58 18 28 46 26 88c28-2 66-24 70-72z" />
        </svg>

        <div className="relative flex items-start justify-between gap-3">
          <div className="space-y-1.5">
            <h1 className="text-2xl font-extrabold text-[#174D35] leading-snug tracking-tight">
              {t("homeGreeting", lang)}
            </h1>
            {lang === "kn" ? (
              <p className="text-xs font-medium text-stone-500">
                ಸಿಂಪಡಣೆ ಮಾಡುವ ಮೊದಲು ಸುರಕ್ಷತೆಯನ್ನು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.
              </p>
            ) : (
              <p className="text-xs font-medium text-stone-500">
                Verify safety, dosage, and waiting period before you spray.
              </p>
            )}
          </div>
          <button
            onClick={() => speakText(`${t("homeGreeting", lang)}`)}
            className="w-9 h-9 rounded-full bg-[#F7F8F3] hover:bg-emerald-50 border border-stone-200 flex items-center justify-center text-[#174D35] shrink-0"
            aria-label="Listen to greeting"
          >
            <Volume2 className="w-4 h-4" />
          </button>
        </div>

        {/* Primary Forest-Green Action Card */}
        <button
          onClick={() => setScreen("scan")}
          className="mt-4 w-full text-left rounded-3xl bg-[#174D35] hover:bg-[#113b28] text-white p-5 shadow-md transition-all active:scale-[0.99] flex items-center justify-between gap-3"
        >
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-white/10 border border-white/20 flex items-center justify-center shrink-0">
              <ScanLine className="w-7 h-7 text-[#6EE7B7]" />
            </div>
            <div>
              <div className="text-lg font-extrabold tracking-wide uppercase">
                {lang === "kn" ? "ಔಷಧಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ" : "SCAN PESTICIDE"}
              </div>
              <div className="text-xs text-emerald-100/90 mt-0.5 font-medium">
                {lang === "kn" ? "ಸಿಂಪಡಿಸುವ ಮೊದಲು ಪರಿಶೀಲಿಸಿ." : "Check before you spray."}
              </div>
            </div>
          </div>
          <div className="w-10 h-10 rounded-full bg-white text-[#174D35] flex items-center justify-center shrink-0 shadow-xs">
            <ArrowRight className="w-5 h-5" />
          </div>
        </button>

        {/* Kannada Mic & Crop Leaf Problem Check */}
        <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          <button
            onClick={() => setScreen("crop-check")}
            className="w-full py-2.5 px-4 rounded-2xl bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-[#174D35] font-bold text-xs sm:text-sm flex items-center justify-center gap-2 transition-colors"
          >
            <Leaf className="w-4 h-4 text-[#2E9B62]" />
            <span>{lang === "kn" ? "ಯಾವುದೇ ಸಸ್ಯ / ಎಲೆ ರೋಗ ಪರಿಶೀಲಿಸಿ" : "Check Any Plant / Leaf Disease"}</span>
          </button>

          <button
            onClick={() => setVoiceOpen(true)}
            className="w-full py-2.5 px-4 rounded-2xl bg-[#F7F8F3] hover:bg-emerald-50 border border-stone-200 text-[#174D35] font-semibold text-xs sm:text-sm flex items-center justify-center gap-2 transition-colors"
          >
            <Mic className="w-4 h-4 text-[#2E9B62]" />
            <span>{t("speakNow", lang)}</span>
          </button>
        </div>
      </section>

      {/* Two Secondary Action Cards */}
      <section className="grid grid-cols-2 gap-3">
        <button
          onClick={() => setScreen("history")}
          className="bg-white hover:bg-stone-50 rounded-3xl p-4 border border-stone-200/80 shadow-xs flex flex-col items-center text-center gap-2 transition-colors"
        >
          <div className="w-11 h-11 rounded-2xl bg-emerald-50 text-[#174D35] flex items-center justify-center">
            <ClipboardList className="w-5 h-5 text-[#2E9B62]" />
          </div>
          <div>
            <div className="font-bold text-sm text-[#18221D]">{t("mySprayRecords", lang)}</div>
            <div className="text-[11px] text-stone-500 mt-0.5">
              {sprayRecords.length} {lang === "kn" ? "ದಾಖಲೆಗಳು" : "saved"}
            </div>
          </div>
        </button>

        <button
          onClick={() => setScreen("history")}
          className="bg-white hover:bg-stone-50 rounded-3xl p-4 border border-stone-200/80 shadow-xs flex flex-col items-center text-center gap-2 transition-colors"
        >
          <div className="w-11 h-11 rounded-2xl bg-emerald-50 text-[#174D35] flex items-center justify-center">
            <CalendarClock className="w-5 h-5 text-[#2E9B62]" />
          </div>
          <div>
            <div className="font-bold text-sm text-[#18221D]">{t("viewHarvestReminder", lang)}</div>
            <div className="text-[11px] text-stone-500 mt-0.5">
              {firstReminder?.status === "CALCULATED" && firstReminder.definitive_harvest_date
                ? firstReminder.definitive_harvest_date
                : lang === "kn"
                ? "PHI ದಿನಾಂಕ ನೋಡಿ"
                : "Check PHI dates"}
            </div>
          </div>
        </button>
      </section>

      {/* Small Online / Offline Status Line */}
      <div className="flex items-center justify-center gap-2 text-xs font-medium text-stone-600 py-0.5">
        <span
          className={`w-2 h-2 rounded-full ${
            isOffline ? "bg-amber-500" : "bg-[#2E9B62]"
          }`}
        />
        <span>
          {isOffline
            ? lang === "kn"
              ? "ಆಫ್‌ಲೈನ್ ಮೋಡ್"
              : "Offline mode"
            : lang === "kn"
            ? "ಆನ್‌ಲೈನ್"
            : "Online"}
        </span>
        <span className="text-stone-300">|</span>
        <span>
          {cacheFresh
            ? lang === "kn"
              ? "ಆಫ್‌ಲೈನ್ ಮೋಡ್ ಲಭ್ಯವಿದೆ"
              : "Offline mode available"
            : lang === "kn"
            ? "ಸಿಂಕ್ ಅಗತ್ಯ"
            : "Sync cache in Profile"}
        </span>
      </div>

      {/* Subtle Verified Library & Collapsible Demo Scenarios */}
      <div className="bg-white rounded-3xl p-3.5 border border-stone-200/80 shadow-xs space-y-2.5">
        <div className="flex items-center justify-between gap-2">
          <button
            onClick={() => setScreen("library")}
            className="inline-flex items-center gap-2 text-xs font-bold text-[#174D35] hover:underline"
          >
            <BookOpen className="w-4 h-4 text-[#2E9B62]" />
            <span>{t("verifiedLibrary", lang)}</span>
          </button>

          {demoMode && (
            <button
              onClick={() => setShowDemoTray((v) => !v)}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-amber-50 border border-amber-200 text-[11px] font-bold text-amber-900"
            >
              <Sparkles className="w-3 h-3" />
              <span>{lang === "kn" ? "ಡೆಮೊ ಪರೀಕ್ಷೆ" : "Demo Scenarios"}</span>
              {showDemoTray ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            </button>
          )}
        </div>

        {demoMode && showDemoTray && (
          <div className="pt-2 border-t border-stone-100 space-y-1.5 text-xs">
            <div className="flex items-center justify-between text-[11px] text-amber-900 font-semibold">
              <span>{lang === "kn" ? "A–E ಪರೀಕ್ಷಾ ಸನ್ನಿವೇಶಗಳು:" : "Quick-Launch Demo Scenarios:"}</span>
              <button
                onClick={resetDemoData}
                className="inline-flex items-center gap-1 text-stone-600 hover:text-[#174D35]"
              >
                <RotateCcw className="w-3 h-3" />
                Reset
              </button>
            </div>
            <div className="grid grid-cols-1 gap-1.5">
              {(
                [
                  ["A", "Scenario A (GREEN)", "Coragen 18.5% SC → Tomato Fruit Borer"],
                  ["B", "Scenario B (RED)", "Monocrotophos 36% SL → Tomato Prohibited"],
                  ["C", "Scenario C (YELLOW)", "Unknown Bottle → Uncertainty Blocks"],
                  ["D", "Scenario D (MEASURE)", "0.3 ml/L × 15 L Tank + Cap Guide"],
                  ["E", "Scenario E (MISSING PHI)", "Mancozeb on Tomato → Date Withheld"],
                ] as const
              ).map(([k, title, sub]) => (
                <button
                  key={k}
                  onClick={() => runDemoScenario(k)}
                  className="p-2.5 rounded-xl bg-[#F7F8F3] hover:bg-emerald-50 border border-stone-200 text-left flex items-center justify-between"
                >
                  <div>
                    <div className="font-bold text-[#174D35]">{title}</div>
                    <div className="text-[11px] text-stone-600">{sub}</div>
                  </div>
                  <ArrowRight className="w-4 h-4 text-[#2E9B62]" />
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
