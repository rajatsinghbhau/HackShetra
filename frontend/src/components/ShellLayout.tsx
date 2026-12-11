"use client";

import React, { useState } from "react";
import {
  Camera,
  ClipboardList,
  Home,
  Languages,
  Mic,
  Monitor,
  ShieldCheck,
  Smartphone,
  User,
  WifiOff,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { t } from "@/lib/i18n";
import { JudgePresentationPanel } from "./JudgePresentationPanel";

export function ShellLayout({ children }: { children: React.ReactNode }) {
  const {
    screen,
    setScreen,
    lang,
    toggleLang,
    isOffline,
    setVoiceOpen,
    statusToast,
  } = useApp();

  const [judgeMode, setJudgeMode] = useState<boolean>(false);

  const phoneShell = (
    <div
      className={`flex flex-col bg-[#F7F8F3] text-[#18221D] ${
        judgeMode
          ? "w-[390px] h-[790px] rounded-[42px] border-[10px] border-[#174D35] shadow-2xl overflow-hidden relative shrink-0"
          : "min-h-screen w-full"
      }`}
    >
      {/* Top Header */}
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-stone-200/80 shrink-0">
        <div
          className={`${
            judgeMode ? "px-3.5 h-14" : "max-w-md mx-auto px-4 h-16"
          } flex items-center justify-between gap-2`}
        >
          <button
            onClick={() => setScreen("home")}
            className="flex items-center gap-2 text-left"
            aria-label="KrishiKavach Home"
          >
            <div className="w-9 h-9 rounded-xl bg-[#174D35] flex items-center justify-center shadow-xs shrink-0">
              <ShieldCheck className="w-5 h-5 text-[#6EE7B7]" />
            </div>
            <div className="leading-tight">
              <div className="font-extrabold text-base text-[#174D35] tracking-tight">
                {t("appName", lang)}
              </div>
              <div className="text-[10px] font-medium text-stone-500">
                {lang === "kn" ? "ಸ್ಕ್ಯಾನ್ • ಪರಿಶೀಲನೆ • ರಕ್ಷಣೆ" : "Scan. Verify. Protect."}
              </div>
            </div>
          </button>

          <div className="flex items-center gap-1.5">
            {isOffline && (
              <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-[10px] font-bold bg-amber-100 text-amber-900">
                <WifiOff className="w-3 h-3" />
              </span>
            )}
            <button
              onClick={() => setVoiceOpen(true)}
              className="w-9 h-9 rounded-full bg-[#F7F8F3] hover:bg-emerald-50 border border-stone-200 flex items-center justify-center text-[#174D35] transition-colors"
              aria-label={t("speakNow", lang)}
            >
              <Mic className="w-4 h-4" />
            </button>
            <button
              onClick={toggleLang}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-full border border-stone-200 bg-white hover:bg-stone-50 text-xs font-bold text-[#174D35] shadow-2xs transition-colors"
              aria-label="Toggle language Kannada / English"
            >
              <Languages className="w-3.5 h-3.5 text-[#2E9B62]" />
              <span>{lang === "kn" ? "ಕನ್ನಡ" : "EN"}</span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main
        className={`flex-1 w-full ${
          judgeMode ? "overflow-y-auto px-3.5 pt-3 pb-24" : "max-w-md mx-auto px-4 pt-4 pb-28"
        }`}
      >
        {children}
      </main>

      {/* 4-Item Bottom Navigation (Scan Most Prominent) */}
      <nav
        className={`${
          judgeMode ? "sticky bottom-0" : "fixed bottom-0 inset-x-0"
        } z-30 bg-white/95 backdrop-blur border-t border-stone-200 shadow-[0_-6px_20px_rgba(23,77,53,0.06)]`}
        aria-label="Bottom navigation"
      >
        <div className={`${judgeMode ? "px-2" : "max-w-md mx-auto px-3"} grid grid-cols-4 items-end pt-1.5 pb-2.5`}>
          <button
            onClick={() => setScreen("home")}
            className={`flex flex-col items-center gap-0.5 py-1 text-[11px] font-semibold transition-colors ${
              screen === "home" ? "text-[#174D35]" : "text-stone-400 hover:text-stone-600"
            }`}
          >
            <Home className="w-5 h-5" />
            <span>{t("navHome", lang)}</span>
          </button>

          {/* Prominent Scan Button */}
          <button
            onClick={() => setScreen("scan")}
            className="flex flex-col items-center -mt-6 group"
            aria-label={t("navScan", lang)}
          >
            <div
              className={`w-14 h-14 rounded-full flex items-center justify-center shadow-lg border-4 border-[#F7F8F3] transition-transform group-active:scale-95 ${
                screen === "scan" || screen === "confirm"
                  ? "bg-[#2E9B62] text-white"
                  : "bg-[#174D35] text-white"
              }`}
            >
              <Camera className="w-6 h-6" />
            </div>
            <span className="text-[11px] font-bold text-[#174D35] mt-0.5">
              {t("navScan", lang)}
            </span>
          </button>

          <button
            onClick={() => setScreen("history")}
            className={`flex flex-col items-center gap-0.5 py-1 text-[11px] font-semibold transition-colors ${
              screen === "history" || screen === "passport"
                ? "text-[#174D35]"
                : "text-stone-400 hover:text-stone-600"
            }`}
          >
            <ClipboardList className="w-5 h-5" />
            <span>{t("navRecords", lang)}</span>
          </button>

          <button
            onClick={() => setScreen("settings")}
            className={`flex flex-col items-center gap-0.5 py-1 text-[11px] font-semibold transition-colors ${
              screen === "settings" || screen === "library"
                ? "text-[#174D35]"
                : "text-stone-400 hover:text-stone-600"
            }`}
          >
            <User className="w-5 h-5" />
            <span>{t("navProfile", lang)}</span>
          </button>
        </div>
      </nav>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#F7F8F3]">
      {/* Desktop Top Utility Bar for Judge Presentation Mode */}
      <div className="hidden lg:flex items-center justify-between max-w-6xl mx-auto px-6 py-2.5 text-xs border-b border-stone-200/70">
        <div className="text-stone-500 font-medium">
          KRISHIKAVACH • AI reads. Verified data provides evidence. Rules calculate. Uncertainty stops approval.
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setScreen("library")}
            className="px-3 py-1.5 rounded-full bg-white border border-stone-200 font-semibold text-[#174D35] hover:bg-stone-50"
          >
            Verified Library & Admin
          </button>
          <button
            onClick={() => setJudgeMode((v) => !v)}
            className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full font-bold transition-colors ${
              judgeMode
                ? "bg-[#174D35] text-white"
                : "bg-white border border-stone-300 text-[#174D35] hover:bg-emerald-50"
            }`}
          >
            {judgeMode ? <Smartphone className="w-3.5 h-3.5" /> : <Monitor className="w-3.5 h-3.5" />}
            <span>{judgeMode ? "Standard Mobile View" : "Judge Presentation Mode"}</span>
          </button>
        </div>
      </div>

      {statusToast && (
        <div className="fixed top-16 left-1/2 -translate-x-1/2 z-50 px-4 py-2.5 rounded-2xl bg-[#174D35] text-white text-xs sm:text-sm font-semibold shadow-xl max-w-[90vw] text-center">
          {statusToast}
        </div>
      )}

      {judgeMode ? (
        <div className="hidden lg:grid lg:grid-cols-[410px_1fr] gap-8 max-w-6xl mx-auto px-6 py-6 items-start">
          <div className="flex justify-center">{phoneShell}</div>
          <JudgePresentationPanel />
        </div>
      ) : (
        phoneShell
      )}

      {/* Fallback if judgeMode is active and window shrinks below lg */}
      {judgeMode && <div className="lg:hidden">{phoneShell}</div>}
    </div>
  );
}
