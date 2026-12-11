"use client";

import React, { useEffect, useState } from "react";
import {
  ArrowRight,
  BookOpen,
  CalendarClock,
  ChevronDown,
  ChevronRight,
  ChevronUp,
  ClipboardList,
  CloudSun,
  Globe,
  Layers,
  Leaf,
  Mic,
  RotateCcw,
  ScanLine,
  ShieldCheck,
  Sparkles,
  Volume2,
  WifiOff,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";
import { t } from "@/lib/i18n";
import { isOfflineCacheFresh } from "@/lib/offline";
import { ScenicFarmBanner } from "@/components/ScenicFarmBanner";

interface WeatherAdvisory {
  available: boolean;
  location: string;
  status: string;
  max_rain_prob_6h: number | null;
  temperature_c: number | null;
  message_en: string;
  message_kn: string;
}

export function HomeScreen() {
  const {
    lang,
    toggleLang,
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

  const [demoOpen, setDemoOpen] = useState(false);
  const [weather, setWeather] = useState<WeatherAdvisory | null>(null);

  useEffect(() => {
    if (isOffline) return;
    let active = true;
    apiFetch<WeatherAdvisory>("/api/weather-advisory?district=Bengaluru")
      .then((res) => {
        if (active) setWeather(res);
      })
      .catch(() => {
        if (active) setWeather(null);
      });
    return () => {
      active = false;
    };
  }, [isOffline]);

  const cacheFresh = isOfflineCacheFresh(offlineBundle);
  const latestSpray = sprayRecords[0] ?? null;
  const firstReminder = harvestReminders[0] ?? null;

  const scenarioLabels: Record<"A" | "B" | "C" | "D" | "E", string> = {
    A: lang === "kn" ? "A • ಹಸಿರು ಅನುಮೋದನೆ (ಟೊಮೇಟೊ)" : "A • Green Verified (Tomato)",
    B: lang === "kn" ? "B • ಕೆಂಪು ನಿಷೇಧ (ತರಕಾರಿ)" : "B • Red Prohibited (Veg)",
    C: lang === "kn" ? "C • ಹಳದಿ ಅನಿಶ್ಚಿತತೆ (ಹತ್ತಿ)" : "C • Yellow Uncertain (Cotton)",
    D: lang === "kn" ? "D • ಪ್ರಮಾಣ ಲೆಕ್ಕಾಚಾರ (30 ml)" : "D • Dosage Math (30 ml)",
    E: lang === "kn" ? "E • PHI ಕಾಣೆಯಾಗಿದೆ (ಸ್ವಚ್ಛ ದಿನಾಂಕ ಇಲ್ಲ)" : "E • Missing PHI (Blocked Date)",
  };

  const verifiedCount = offlineBundle?.products.length ?? 0;

  return (
    <div className="space-y-4 pb-2">
      {/* HERO SCENIC HEADER — Edge-to-edge AgroPulse aesthetic (zero overlap with artwork) */}
      <div className="-mx-4">
        <ScenicFarmBanner>
          {/* Top Profile & Control Row */}
          <div className="flex items-center justify-between gap-2">
            <button
              type="button"
              onClick={() => setVoiceOpen(true)}
              className="flex items-center gap-2.5 text-left group"
              aria-label="KrishiKavach Assistant"
            >
              {/* Mini farmer avatar portrait badge */}
              <div className="w-10 h-10 rounded-full bg-white/95 border-2 border-white shadow-md overflow-hidden shrink-0 flex items-center justify-center">
                <svg viewBox="0 0 40 40" className="w-full h-full" aria-hidden="true">
                  <rect width="40" height="40" fill="#E6F4EC" />
                  <path d="M5 40 C6 30 34 30 35 40 Z" fill="#F5EEDB" />
                  <path d="M13 30 L17 40 L12 40 Z" fill="#2E9B62" />
                  <path d="M27 30 L23 40 L28 40 Z" fill="#2E9B62" />
                  <circle cx="20" cy="18" r="8.5" fill="#C68652" />
                  <path d="M11 16 C11 8 29 8 29 16 C26 12 14 12 11 16 Z" fill="#1C1917" />
                  <circle cx="17" cy="17.5" r="1.1" fill="#1C1917" />
                  <circle cx="23" cy="17.5" r="1.1" fill="#1C1917" />
                  <path d="M16.5 21.5 Q20 20 23.5 21.5" stroke="#1C1917" strokeWidth="1.2" fill="none" strokeLinecap="round" />
                  <path d="M17.5 23.5 Q20 25 22.5 23.5" stroke="#5C2D16" strokeWidth="1" fill="none" strokeLinecap="round" />
                </svg>
              </div>
              <div className="min-w-0">
                <p className="text-[11px] font-semibold text-white/90 leading-tight drop-shadow-sm">
                  {lang === "kn" ? "ನಮಸ್ಕಾರ, ರೈತ ಬಂಧು" : "Hi, Welcome back"}
                </p>
                <p className="text-[15px] font-extrabold text-white leading-tight tracking-tight drop-shadow-sm truncate">
                  KrishiKavach
                </p>
              </div>
            </button>

            <div className="flex items-center gap-1.5 shrink-0">
              <button
                type="button"
                onClick={toggleLang}
                className="flex items-center gap-1 px-2.5 py-1.5 rounded-full bg-white/95 text-[#111827] text-xs font-bold shadow-sm border border-white hover:bg-white transition-colors"
                aria-label="Toggle language"
              >
                <Globe className="w-3.5 h-3.5 text-[#2E7CF6]" />
                <span>{lang === "kn" ? "EN" : "ಕನ್ನಡ"}</span>
              </button>

              <button
                type="button"
                onClick={() => setVoiceOpen(true)}
                className="w-9 h-9 rounded-full bg-white/95 text-[#174D35] flex items-center justify-center shadow-sm border border-white hover:bg-white transition-colors"
                aria-label={t("speakNow", lang)}
              >
                <Mic className="w-4 h-4 text-[#F97316]" />
              </button>
            </div>
          </div>

          {/* Greeting Banner Copy */}
          <div className="mt-4 pr-2">
            <div className="flex items-start justify-between gap-2">
              <h1 className="text-[19px] sm:text-[21px] font-extrabold text-white leading-snug drop-shadow-[0_1px_6px_rgba(15,23,42,0.35)]">
                {t("homeGreeting", lang)}
              </h1>
              <button
                type="button"
                onClick={() => speakText(`${t("homeGreeting", lang)}. ${t("scanCardSub", lang)}`)}
                className="p-2 rounded-full bg-white/25 backdrop-blur-sm text-white border border-white/40 hover:bg-white/35 transition-colors shrink-0"
                aria-label="Listen"
              >
                <Volume2 className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs font-semibold text-white/95 mt-1 drop-shadow-sm">
              {t("corePrinciple", lang)}
            </p>
          </div>
        </ScenicFarmBanner>
      </div>

      {/* 2-COLUMN STATUS PILL CARDS (Clean spacing below scenic banner, zero text overlap) */}
      <div className="grid grid-cols-2 gap-2.5">
        {/* Left Tile: Verified DB / Offline Cache */}
        <button
          type="button"
          onClick={() => setScreen("library")}
          className="text-left rounded-2xl bg-[#EDF7EE] border border-emerald-200/90 px-3 py-2.5 shadow-sm hover:shadow-md transition-all active:scale-[0.99]"
        >
          <div className="flex items-center gap-2">
            <span className="w-8 h-8 rounded-full bg-white border border-emerald-200 flex items-center justify-center shrink-0">
              {isOffline ? (
                <WifiOff className="w-4 h-4 text-amber-600" />
              ) : (
                <ShieldCheck className="w-4 h-4 text-[#22A06B]" />
              )}
            </span>
            <div className="min-w-0">
              <p className="text-[11px] font-semibold text-slate-600 truncate">
                {isOffline ? t("offlineBadge", lang) : lang === "kn" ? "ಅಧಿಕೃತ ಡೇಟಾ" : "Verified DB"}
              </p>
              <p className="text-[13px] font-extrabold text-[#111827] truncate">
                {isOffline
                  ? cacheFresh
                    ? lang === "kn"
                      ? "ಸಿದ್ಧವಿದೆ"
                      : "Cache Fresh"
                    : lang === "kn"
                    ? "ಹಳೆಯದು"
                    : "Stale Cache"
                  : lang === "kn"
                  ? `${verifiedCount} ದಾಖಲೆಗಳು`
                  : `${verifiedCount > 0 ? `${verifiedCount} Cached` : "Online · Ready"}`}
              </p>
            </div>
          </div>
        </button>

        {/* Right Tile: Live Open-Meteo Weather Advisory (or Offline note) */}
        <button
          type="button"
          onClick={() => {
            if (weather?.available) {
              speakText(lang === "kn" ? weather.message_kn : weather.message_en);
            } else {
              setScreen("scan");
            }
          }}
          className="text-left rounded-2xl bg-[#FEF9E6] border border-amber-200/90 px-3 py-2.5 shadow-sm hover:shadow-md transition-all active:scale-[0.99]"
        >
          <div className="flex items-center gap-2">
            <span className="w-8 h-8 rounded-full bg-white border border-amber-200 flex items-center justify-center shrink-0">
              <CloudSun className="w-4 h-4 text-[#F97316]" />
            </span>
            <div className="min-w-0">
              <p className="text-[11px] font-semibold text-slate-600 truncate">
                {lang === "kn" ? "ಹವಾಮಾನ ಸಲಹೆ" : "Weather"}
              </p>
              <p className="text-[13px] font-extrabold text-[#111827] truncate">
                {isOffline
                  ? lang === "kn"
                    ? "ಆಫ್‌ಲೈನ್"
                    : "Offline"
                  : weather?.available && weather.temperature_c !== null
                  ? `${Math.round(weather.temperature_c)}°C · ${
                      weather.max_rain_prob_6h !== null ? `${weather.max_rain_prob_6h}% rain` : weather.status
                    }`
                  : lang === "kn"
                  ? "ಲೈವ್ ಸಲಹೆ"
                  : "Live Advisory"}
              </p>
            </div>
          </div>
        </button>
      </div>

      {/* QUICK ACTIONS CARD LIST (AgroPulse style clean white card with rows + pill badges) */}
      <section className="space-y-2">
        <div className="flex items-center justify-between px-0.5">
          <h2 className="text-[15px] font-extrabold text-[#111827]">
            {lang === "kn" ? "ತ್ವರಿತ ಕ್ರಿಯೆಗಳು" : "Quick Actions"}
          </h2>
          <span className="text-[11px] font-semibold text-slate-500">
            {lang === "kn" ? "ಹಂತ 1 ರಿಂದ ಪ್ರಾರಂಭಿಸಿ" : "5-Step Safe Flow"}
          </span>
        </div>

        <div className="rounded-3xl bg-white border border-slate-200/90 shadow-sm divide-y divide-slate-100 overflow-hidden">
          {/* Action 1 (Primary): Scan Pesticide Bottle */}
          <button
            type="button"
            onClick={() => setScreen("scan")}
            className="w-full p-3.5 flex items-center justify-between gap-3 hover:bg-slate-50/80 active:bg-slate-100/70 transition-colors text-left"
          >
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-11 h-11 rounded-full bg-orange-50 border border-orange-200 flex items-center justify-center shrink-0">
                <ScanLine className="w-5 h-5 text-[#F97316]" />
              </div>
              <div className="min-w-0">
                <p className="text-[14px] font-extrabold text-[#111827] leading-snug">
                  {t("scanCardTitle", lang)}
                </p>
                <p className="text-xs text-slate-500 mt-0.5 leading-snug">
                  {t("scanCardSub", lang)}
                </p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-[#F97316] text-white text-xs font-bold shadow-sm shrink-0">
              <span>{lang === "kn" ? "ಸ್ಕ್ಯಾನ್" : "Scan"}</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </span>
          </button>

          {/* Action 2: Check Any Plant Leaf */}
          <button
            type="button"
            onClick={() => setScreen("crop-check")}
            className="w-full p-3.5 flex items-center justify-between gap-3 hover:bg-slate-50/80 active:bg-slate-100/70 transition-colors text-left"
          >
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-11 h-11 rounded-full bg-[#EDF7EE] border border-emerald-200 flex items-center justify-center shrink-0">
                <Leaf className="w-5 h-5 text-[#22A06B]" />
              </div>
              <div className="min-w-0">
                <p className="text-[14px] font-extrabold text-[#111827] leading-snug">
                  {lang === "kn" ? "ಬೆಳೆ ಎಲೆ ಪರೀಕ್ಷೆ" : "Check Plant Leaf"}
                </p>
                <p className="text-xs text-slate-500 mt-0.5 leading-snug">
                  {lang === "kn"
                    ? "ಯಾವುದೇ ಬೆಳೆ ರೋಗ ಮತ್ತು ಔಷಧಿ ಹೊಂದಾಣಿಕೆ"
                    : "All crops • AI disease + bottle match"}
                </p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-[#EDF7EE] border border-emerald-200 text-[#174D35] text-[11px] font-bold shrink-0">
              <span>{lang === "kn" ? "ಎಲೆ" : "AI Leaf"}</span>
            </span>
          </button>

          {/* Action 3: Soil Photo & Location Efficiency */}
          <button
            type="button"
            onClick={() => setScreen("soil-check")}
            className="w-full p-3.5 flex items-center justify-between gap-3 hover:bg-slate-50/80 active:bg-slate-100/70 transition-colors text-left"
          >
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-11 h-11 rounded-full bg-[#FEF9E6] border border-amber-200 flex items-center justify-center shrink-0">
                <Layers className="w-5 h-5 text-[#D97706]" />
              </div>
              <div className="min-w-0">
                <p className="text-[14px] font-extrabold text-[#111827] leading-snug">
                  {lang === "kn" ? "ಮಣ್ಣು ಮತ್ತು ಸ್ಥಳ ವಿಶ್ಲೇಷಣೆ" : "Soil & Location Check"}
                </p>
                <p className="text-xs text-slate-500 mt-0.5 leading-snug">
                  {lang === "kn"
                    ? "ಮಣ್ಣಿನ ಫೋಟೋ + ಸ್ಥಳದ ತೇವಾಂಶದಿಂದ ಸೂಕ್ತ ಔಷಧಿ ದಕ್ಷತೆ"
                    : "Soil photo + GPS moisture -> best spray efficiency"}
                </p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-[#FEF9E6] border border-amber-200 text-amber-900 text-[11px] font-bold shrink-0">
              <span>{lang === "kn" ? "ಮಣ್ಣು" : "Soil AI"}</span>
            </span>
          </button>

          {/* Action 4: Kannada Voice Assistant */}
          <button
            type="button"
            onClick={() => setVoiceOpen(true)}
            className="w-full p-3.5 flex items-center justify-between gap-3 hover:bg-slate-50/80 active:bg-slate-100/70 transition-colors text-left"
          >
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-11 h-11 rounded-full bg-sky-50 border border-sky-200 flex items-center justify-center shrink-0">
                <Mic className="w-5 h-5 text-[#2E7CF6]" />
              </div>
              <div className="min-w-0">
                <p className="text-[14px] font-extrabold text-[#111827] leading-snug">
                  {t("speakNow", lang)}
                </p>
                <p className="text-xs text-slate-500 mt-0.5 leading-snug">
                  {lang === "kn"
                    ? "ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡಿ, ತಕ್ಷಣ ಸಲಹೆ ಪಡೆಯಿರಿ"
                    : "Speak in Kannada or English anytime"}
                </p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-sky-50 border border-sky-200 text-[#2E7CF6] text-[11px] font-bold shrink-0">
              <span>{lang === "kn" ? "ಮಾತನಾಡಿ" : "Speak"}</span>
            </span>
          </button>
        </div>
      </section>

      {/* 2-COLUMN SCENIC ILLUSTRATED CARDS (Spray Records/Harvest & Verified Library) */}
      <section className="space-y-2">
        <div className="flex items-center justify-between px-0.5">
          <h2 className="text-[15px] font-extrabold text-[#111827]">
            {lang === "kn" ? "ದಾಖಲೆಗಳು ಮತ್ತು ಲೈಬ್ರರಿ" : "Records & Library"}
          </h2>
          {offlineBundle?.synced_at && (
            <span className="text-[11px] text-slate-500">
              {lang === "kn" ? "ಸಿಂಕ್:" : "Synced:"} {offlineBundle.synced_at.slice(0, 10)}
            </span>
          )}
        </div>

        <div className="grid grid-cols-2 gap-3">
          {/* Card 1: Spray Records & Harvest Reminder */}
          <button
            type="button"
            onClick={() => setScreen("history")}
            className="rounded-3xl bg-white border border-slate-200/90 shadow-sm overflow-hidden text-left hover:shadow-md transition-all flex flex-col"
          >
            {/* Mini scenic crop banner (unobstructed artwork) */}
            <div className="relative h-20 w-full bg-gradient-to-b from-[#4993FA] via-[#8EC6FF] to-[#D9F0FF] overflow-hidden">
              <svg viewBox="0 0 200 80" preserveAspectRatio="xMidYMax slice" className="w-full h-full block" aria-hidden="true">
                <circle cx="164" cy="20" r="12" fill="#FFF7D6" opacity="0.75" />
                <path d="M0 52 Q55 34 115 48 Q160 40 200 50 L200 80 L0 80 Z" fill="#52A354" />
                <path d="M0 62 Q75 52 150 64 L200 58 L200 80 L0 80 Z" fill="#7AC54F" />
                <g transform="translate(22, 36)">
                  <polygon points="0,12 12,2 24,12" fill="#B93829" />
                  <rect x="2" y="12" width="20" height="12" fill="#D9533F" />
                  <rect x="9" y="15" width="6" height="9" fill="#F6EFE2" />
                </g>
              </svg>
            </div>

            <div className="p-3 flex-1 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between gap-1.5 mb-1.5">
                  <span className="px-2 py-0.5 rounded-full bg-[#EDF7EE] border border-emerald-200 text-[#174D35] text-[10px] font-bold inline-flex items-center gap-1">
                    <ClipboardList className="w-3 h-3 text-[#22A06B]" />
                    {sprayRecords.length} {lang === "kn" ? "ದಾಖಲೆ" : "Saved"}
                  </span>
                </div>
                <p className="text-[13px] font-extrabold text-[#111827] leading-snug">
                  {t("mySprayRecords", lang)}
                </p>
                <p className="text-[11px] text-slate-500 mt-1 line-clamp-2">
                  {firstReminder?.status === "CALCULATED" && firstReminder.definitive_harvest_date
                    ? `${lang === "kn" ? "ಕಟಾವು:" : "Harvest:"} ${firstReminder.definitive_harvest_date}`
                    : latestSpray
                    ? `${latestSpray.product_name}`
                    : lang === "kn"
                    ? "ಸಿಂಪಡಣೆ ಇತಿಹಾಸ ಮತ್ತು PHI"
                    : "Track sprays & PHI"}
                </p>
              </div>
              <span className="mt-2 inline-flex items-center gap-0.5 text-[11px] font-bold text-[#F97316]">
                <span>{t("viewHarvestReminder", lang)}</span>
                <ChevronRight className="w-3.5 h-3.5 shrink-0" />
              </span>
            </div>
          </button>

          {/* Card 2: Verified Product Library */}
          <button
            type="button"
            onClick={() => setScreen("library")}
            className="rounded-3xl bg-white border border-slate-200/90 shadow-sm overflow-hidden text-left hover:shadow-md transition-all flex flex-col"
          >
            {/* Mini scenic golden-field banner (unobstructed artwork) */}
            <div className="relative h-20 w-full bg-gradient-to-b from-[#FFE6B3] via-[#FFD79A] to-[#FCE6C5] overflow-hidden">
              <svg viewBox="0 0 200 80" preserveAspectRatio="xMidYMax slice" className="w-full h-full block" aria-hidden="true">
                <circle cx="145" cy="26" r="16" fill="#FFFDF2" opacity="0.88" />
                <path d="M0 52 Q60 38 125 48 Q170 40 200 50 L200 80 L0 80 Z" fill="#6B9E44" />
                <path d="M0 62 Q90 54 200 64 L200 80 L0 80 Z" fill="#3B6E3A" />
                <rect x="26" y="38" width="22" height="16" rx="2" fill="#FFFFFF" opacity="0.92" />
                <path d="M30 44 H44 M30 48 H40" stroke="#174D35" strokeWidth="1.8" strokeLinecap="round" />
              </svg>
            </div>

            <div className="p-3 flex-1 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between gap-1.5 mb-1.5">
                  <span className="px-2 py-0.5 rounded-full bg-sky-50 border border-sky-200 text-[#2E7CF6] text-[10px] font-bold inline-flex items-center gap-1">
                    <BookOpen className="w-3 h-3 text-[#2E7CF6]" />
                    {verifiedCount > 0 ? `${verifiedCount}+` : "CIB&RC"}
                  </span>
                </div>
                <p className="text-[13px] font-extrabold text-[#111827] leading-snug">
                  {t("verifiedLibrary", lang)}
                </p>
                <p className="text-[11px] text-slate-500 mt-1 line-clamp-2">
                  {lang === "kn"
                    ? "ಅಧಿಕೃತ CIB&RC ಮತ್ತು ಲೇಬಲ್ ಮೂಲಗಳು"
                    : "Official CIB&RC & label records"}
                </p>
              </div>
              <span className="mt-2 inline-flex items-center gap-0.5 text-[11px] font-bold text-[#2E7CF6]">
                <span>{lang === "kn" ? "ತೆರೆಯಿರಿ" : "Browse Library"}</span>
                <ChevronRight className="w-3.5 h-3.5 shrink-0" />
              </span>
            </div>
          </button>
        </div>
      </section>

      {/* HARVEST REMINDER BANNER (shown concisely only when an active/blocked reminder exists) */}
      {firstReminder && (
        <button
          type="button"
          onClick={() => setScreen("history")}
          className={`w-full p-3.5 rounded-2xl border text-left flex items-center justify-between gap-3 shadow-sm transition-colors ${
            firstReminder.status === "PHI_VERIFICATION_REQUIRED"
              ? "bg-amber-50 border-amber-200"
              : "bg-emerald-50 border-emerald-200"
          }`}
        >
          <div className="flex items-center gap-2.5 min-w-0">
            <CalendarClock
              className={`w-5 h-5 shrink-0 ${
                firstReminder.status === "PHI_VERIFICATION_REQUIRED" ? "text-amber-700" : "text-[#22A06B]"
              }`}
            />
            <div className="min-w-0">
              <p className="text-xs font-bold text-[#111827] truncate">
                {t("viewHarvestReminder", lang)} — {firstReminder.crop}
              </p>
              <p className="text-[11px] text-slate-600 truncate">
                {firstReminder.status === "CALCULATED" && firstReminder.definitive_harvest_date
                  ? `${lang === "kn" ? "ಕನಿಷ್ಠ ಕಟಾವು:" : "Earliest Harvest:"} ${firstReminder.definitive_harvest_date}`
                  : lang === "kn"
                  ? "PHI ಪರಿಶೀಲನೆ ಬಾಕಿ ಇದೆ"
                  : "PHI verification needed"}
              </p>
            </div>
          </div>
          <ChevronRight className="w-4 h-4 text-slate-400 shrink-0" />
        </button>
      )}

      {/* JUDGE DEMO SCENARIOS TRAY (Preserved 100%) */}
      <div className="rounded-3xl bg-white border border-slate-200 shadow-sm overflow-hidden">
        <button
          type="button"
          onClick={() => setDemoOpen((o) => !o)}
          className="w-full p-3.5 flex items-center justify-between text-left hover:bg-slate-50 transition-colors"
        >
          <div className="flex items-center gap-2">
            <span className="w-7 h-7 rounded-full bg-amber-50 border border-amber-200 flex items-center justify-center">
              <Sparkles className="w-3.5 h-3.5 text-[#F97316]" />
            </span>
            <span className="text-xs font-extrabold text-[#111827] tracking-wide">
              {demoMode
                ? lang === "kn"
                  ? "ಡೆಮೋ ಪರೀಕ್ಷೆಗಳು (A–E)"
                  : "DEMO MODE • Judge Scenarios (A–E)"
                : lang === "kn"
                ? "ಡೆಮೋ ಸನ್ನಿವೇಶಗಳು"
                : "Judge Scenarios"}
            </span>
          </div>
          {demoOpen ? (
            <ChevronUp className="w-4 h-4 text-slate-400" />
          ) : (
            <ChevronDown className="w-4 h-4 text-slate-400" />
          )}
        </button>

        {demoOpen && (
          <div className="px-3.5 pb-3.5 space-y-2 border-t border-slate-100 pt-2.5">
            <div className="grid grid-cols-1 gap-1.5">
              {(["A", "B", "C", "D", "E"] as const).map((k) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => runDemoScenario(k)}
                  className="text-left px-3 py-2 rounded-xl bg-slate-50 hover:bg-emerald-50 border border-slate-200 hover:border-emerald-200 text-xs font-semibold text-[#111827] transition-colors flex items-center justify-between"
                >
                  <span>{scenarioLabels[k]}</span>
                  <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
                </button>
              ))}
            </div>
            <button
              type="button"
              onClick={resetDemoData}
              className="w-full py-2 rounded-xl border border-amber-300 bg-amber-50 hover:bg-amber-100 text-xs font-bold text-amber-900 flex items-center justify-center gap-1.5 transition-colors"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>{lang === "kn" ? "ಡೆಮೋ ಡೇಟಾ ಮರುಹೊಂದಿಸಿ" : "Reset Demo Data"}</span>
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
