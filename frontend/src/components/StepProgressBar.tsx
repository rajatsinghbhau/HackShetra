"use client";

import React from "react";
import { ChevronLeft } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { ScenicFarmBanner } from "@/components/ScenicFarmBanner";
import { ScreenId } from "@/types/krishi";

const STEPS: Array<{ step: number; en: string; kn: string; screens: ScreenId[] }> = [
  { step: 1, en: "Scan", kn: "ಸ್ಕ್ಯಾನ್", screens: ["scan", "confirm"] },
  { step: 2, en: "Verify", kn: "ಪರಿಶೀಲನೆ", screens: ["verify"] },
  { step: 3, en: "Measure", kn: "ಅಳತೆ", screens: ["dosage"] },
  { step: 4, en: "Protect", kn: "ರಕ್ಷಣೆ", screens: ["protection"] },
  { step: 5, en: "Record", kn: "ದಾಖಲೆ", screens: ["history", "passport"] },
];

export function StepProgressBar({
  activeStep,
  title,
  backTo,
  rightSlot,
}: {
  activeStep: 1 | 2 | 3 | 4 | 5;
  title: string;
  backTo: ScreenId;
  rightSlot?: React.ReactNode;
}) {
  const { lang, setScreen } = useApp();

  return (
    <div className="space-y-3 mb-4 -mx-4">
      {/* Scenic Sky-Blue Curved Top Bar — zero overlapping controls */}
      <ScenicFarmBanner compact>
        <div className="flex items-center justify-between gap-2">
          <button
            type="button"
            onClick={() => setScreen(backTo)}
            className="w-9 h-9 rounded-full bg-white/95 shadow-sm flex items-center justify-center text-slate-900 hover:bg-white transition-colors shrink-0"
            aria-label="Go back"
          >
            <ChevronLeft className="w-5 h-5" />
          </button>
          <h1 className="flex-1 min-w-0 px-1 text-[15px] sm:text-base font-extrabold text-white text-center leading-snug">
            {title}
          </h1>
          <div className="w-9 flex justify-end shrink-0">{rightSlot}</div>
        </div>
      </ScenicFarmBanner>

      {/* Clean Floating Pill Progress Indicator (spaced cleanly below banner) */}
      <div className="mx-4 bg-white rounded-3xl px-2.5 py-3 border border-slate-200/90 shadow-sm">
        <div className="relative grid grid-cols-5 gap-1 items-start">
          {/* Background horizontal progress track connecting step centers */}
          <div
            className="absolute top-3.5 left-[10%] right-[10%] h-0.5 bg-slate-200 z-0"
            aria-hidden="true"
          >
            <div
              className="h-full bg-[#22A06B] transition-all duration-300"
              style={{ width: `${((activeStep - 1) / (STEPS.length - 1)) * 100}%` }}
            />
          </div>

          {STEPS.map((s) => {
            const done = s.step < activeStep;
            const current = s.step === activeStep;
            return (
              <button
                key={s.step}
                type="button"
                onClick={() => setScreen(s.screens[0])}
                className="relative z-10 flex flex-col items-center gap-1 min-w-0 px-0.5 group"
              >
                <div
                  className={`w-7 h-7 rounded-full text-[11px] font-extrabold flex items-center justify-center transition-all ${
                    current
                      ? "bg-[#F97316] text-white ring-4 ring-orange-100 shadow-xs"
                      : done
                      ? "bg-[#22A06B] text-white"
                      : "bg-slate-100 text-slate-500 border border-slate-200"
                  }`}
                >
                  {done ? "✓" : s.step}
                </div>
                <span
                  className={`text-[10px] leading-tight text-center font-bold break-words w-full ${
                    current ? "text-[#EA580C]" : done ? "text-[#174D35]" : "text-slate-500"
                  }`}
                >
                  {lang === "kn" ? s.kn : s.en}
                </span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
