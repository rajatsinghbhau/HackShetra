"use client";

import React from "react";
import {
  Database,
  Languages,
  RefreshCw,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  WifiOff,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { isOfflineCacheFresh } from "@/lib/offline";
import { t } from "@/lib/i18n";

export function SettingsScreen() {
  const {
    lang,
    setLang,
    demoMode,
    setDemoMode,
    resetDemoData,
    offlineBundle,
    syncOfflineNow,
    simulateOffline,
    setSimulateOffline,
    lastVerifiedDate,
    pendingSyncCount,
  } = useApp();

  const fresh = isOfflineCacheFresh(offlineBundle);

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-3xl p-4 sm:p-5 border border-stone-200/80 shadow-xs space-y-5">
        <h1 className="text-xl font-extrabold text-[#174D35]">
          {lang === "kn" ? "ಸೆಟ್ಟಿಂಗ್ಸ್ ಮತ್ತು ಭಾಷೆ" : "Settings & Profile"}
        </h1>

        {/* Language Toggle */}
        <div className="space-y-2">
          <div className="flex items-center gap-2 text-sm font-bold text-stone-800">
            <Languages className="w-4 h-4 text-[#174D35]" />
            <span>{lang === "kn" ? "ಭಾಷೆ ಆಯ್ಕೆ" : "App Language"}</span>
          </div>
          <div className="grid grid-cols-2 gap-2.5">
            <button
              onClick={() => setLang("kn")}
              className={`p-3 rounded-2xl border font-bold text-sm ${
                lang === "kn"
                  ? "bg-[#174D35] text-white border-[#174D35]"
                  : "bg-[#F7F8F3] text-stone-800 border-stone-200"
              }`}
            >
              ಕನ್ನಡ (ಪ್ರಮುಖ)
            </button>
            <button
              onClick={() => setLang("en")}
              className={`p-3 rounded-2xl border font-bold text-sm ${
                lang === "en"
                  ? "bg-[#174D35] text-white border-[#174D35]"
                  : "bg-[#F7F8F3] text-stone-800 border-stone-200"
              }`}
            >
              English
            </button>
          </div>
        </div>

        {/* Offline Caching & Sync */}
        <div className="p-4 rounded-2xl bg-stone-50 border border-stone-200 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-bold text-sm text-gray-900">
              <Database className="w-4 h-4 text-[#14532D]" />
              <span>{lang === "kn" ? "ಆಫ್‌ಲೈನ್ ಕ್ಯಾಶ್ ಮತ್ತು ಸಿಂಕ್" : "Offline Cache & Sync"}</span>
            </div>
            <span
              className={`px-2 py-0.5 rounded-full text-xs font-bold ${
                fresh ? "bg-emerald-100 text-emerald-900" : "bg-amber-100 text-amber-900"
              }`}
            >
              {fresh ? (lang === "kn" ? "ತಾಜಾ ಇದೆ" : "Fresh") : lang === "kn" ? "ಹಳೆಯದು" : "Stale / Empty"}
            </span>
          </div>

          <div className="text-xs text-stone-600 space-y-1">
            <div>
              {lang === "kn" ? "ಕೊನೆಯ ಸಿಂಕ್:" : "Last synced:"}{" "}
              <strong>{offlineBundle?.synced_at ? offlineBundle.synced_at.slice(0, 19).replace("T", " ") : "Never"}</strong>
            </div>
            <div>
              {lang === "kn" ? "ಡೇಟಾಬೇಸ್ ಪರಿಶೀಲನೆ ದಿನಾಂಕ:" : "DB verification date:"}{" "}
              <strong>{lastVerifiedDate || "Unknown"}</strong>
            </div>
            <div>
              {lang === "kn" ? "ಸಿಂಕ್ ಬಾಕಿ ಇರುವ ಸಿಂಪಡಣೆಗಳು:" : "Pending offline spray sync:"}{" "}
              <strong>{pendingSyncCount}</strong>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              onClick={syncOfflineNow}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#14532D] text-white text-xs font-bold"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              {lang === "kn" ? "ಈಗ ಸಿಂಕ್ ಮಾಡಿ" : "Sync Offline Bundle Now"}
            </button>
            <button
              onClick={() => setSimulateOffline(!simulateOffline)}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold border ${
                simulateOffline
                  ? "bg-amber-100 border-amber-400 text-amber-950"
                  : "bg-white border-stone-300 text-stone-800"
              }`}
            >
              <WifiOff className="w-3.5 h-3.5" />
              {simulateOffline
                ? lang === "kn"
                  ? "ಆಫ್‌ಲೈನ್ ಪರೀಕ್ಷೆ ಚಾಲೂ"
                  : "Simulate Offline: ON"
                : lang === "kn"
                ? "ಆಫ್‌ಲೈನ್ ಪರೀಕ್ಷಿಸಿ"
                : "Simulate Offline: OFF"}
            </button>
          </div>
        </div>

        {/* Demo Mode Controls */}
        <div className="p-4 rounded-2xl bg-amber-50/70 border border-amber-200 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-bold text-sm text-amber-950">
              <Sparkles className="w-4 h-4 text-amber-700" />
              <span>{lang === "kn" ? "ಡೆಮೊ ಮೋಡ್ (Demo Mode)" : "Demo Mode Settings"}</span>
            </div>
            <button
              onClick={() => setDemoMode(!demoMode)}
              className={`px-3 py-1 rounded-full text-xs font-bold ${
                demoMode ? "bg-amber-800 text-white" : "bg-white border border-stone-300 text-stone-700"
              }`}
            >
              {demoMode ? "ON" : "OFF"}
            </button>
          </div>
          <p className="text-xs text-amber-900">
            {lang === "kn"
              ? "ಡೆಮೊ ದಾಖಲೆಗಳು ಸ್ಪಷ್ಟವಾಗಿ [DEMO] ಎಂದು ಗುರುತಿಸಲ್ಪಟ್ಟಿವೆ ಮತ್ತು ರೈತರ ಲೈವ್ ದಾಖಲೆಗಳೊಂದಿಗೆ ಮಿಶ್ರಣವಾಗುವುದಿಲ್ಲ."
              : "Demo records are clearly labelled [DEMO] and kept separate from live farmer spray records."}
          </p>
          <button
            onClick={resetDemoData}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-amber-300 text-xs font-bold text-amber-950 hover:bg-amber-100"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            {lang === "kn" ? "ಡೆಮೊ ಡೇಟಾ ಮರುಹೊಂದಿಸಿ" : "Reset Demo Scenarios"}
          </button>
        </div>

        {/* Safety Architecture Transparency */}
        <div className="p-4 rounded-2xl bg-emerald-50/70 border border-emerald-200 space-y-1.5">
          <div className="flex items-center gap-2 font-bold text-sm text-[#14532D]">
            <ShieldCheck className="w-4 h-4" />
            <span>{lang === "kn" ? "ಕೃಷಿಕವಚ ನಿಯಮ" : "KrishiKavach Safety Architecture"}</span>
          </div>
          <p className="text-xs text-stone-800 font-medium">{t("corePrinciple", lang)}</p>
          <p className="text-xs text-stone-600">
            {lang === "kn"
              ? "AI ಮಾತ್ರ ಲೇಬಲ್ ಓದುತ್ತದೆ. ಅನುಮೋದನೆ ಮತ್ತು ಪ್ರಮಾಣ ಲೆಕ್ಕಾಚಾರ ಸಂಪೂರ್ಣವಾಗಿ ಪರಿಶೀಲಿತ ಡೇಟಾಬೇಸ್ ನಿಯಮಗಳ ಮೇಲೆ ನಡೆಯುತ್ತದೆ."
              : "LLMs never approve pesticides or invent dosages, PHI, or PPE. All approvals are deterministic."}
          </p>
        </div>
      </div>
    </div>
  );
}
