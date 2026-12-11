"use client";

import React from "react";
import { ChevronLeft } from "lucide-react";
import { useApp } from "@/context/AppContext";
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
    <div className="space-y-3 mb-3">
      <div className="flex items-center justify-between gap-2">
        <button
          onClick={() => setScreen(backTo)}
          className="w-9 h-9 rounded-full bg-white border border-stone-200 shadow-xs flex items-center justify-center text-[#174D35] hover:bg-stone-50 transition-colors"
          aria-label="Go back"
        >
          <ChevronLeft className="w-5 h-5" />
        </button>
        <h1 className="text-base sm:text-lg font-bold text-[#18221D] text-center truncate">
          {title}
        </h1>
        <div className="w-9 flex justify-end">{rightSlot}</div>
      </div>

      {/* 5-Step Progress Indicator */}
      <div className="bg-white rounded-2xl px-3 py-2.5 border border-stone-200/80 shadow-xs">
        <div className="flex items-center justify-between">
          {STEPS.map((s, idx) => {
            const done = s.step < activeStep;
            const current = s.step === activeStep;
            return (
              <React.Fragment key={s.step}>
                <button
                  type="button"
                  onClick={() => setScreen(s.screens[0])}
                  className="flex flex-col items-center gap-1 group"
                >
                  <div
                    className={`w-6 h-6 rounded-full text-[11px] font-bold flex items-center justify-center transition-colors ${
                      current
                        ? "bg-[#174D35] text-white ring-4 ring-[#2E9B62]/20"
                        : done
                        ? "bg-[#2E9B62] text-white"
                        : "bg-stone-200 text-stone-600"
                    }`}
                  >
                    {done ? "✓" : s.step}
                  </div>
                  <span
                    className={`text-[10px] font-semibold ${
                      current ? "text-[#174D35]" : done ? "text-[#2E9B62]" : "text-stone-400"
                    }`}
                  >
                    {lang === "kn" ? s.kn : s.en}
                  </span>
                </button>
                {idx < STEPS.length - 1 && (
                  <div
                    className={`flex-1 h-0.5 mx-1 mb-4 rounded-full ${
                      s.step < activeStep ? "bg-[#2E9B62]" : "bg-stone-200"
                    }`}
                  />
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>
    </div>
  );
}
