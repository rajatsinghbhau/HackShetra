"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import {
  clearPendingSprayRecords,
  loadCachedSprayRecords,
  loadOfflineBundle,
  loadPendingSprayRecords,
  queuePendingSprayRecord,
  saveCachedSprayRecords,
  saveOfflineBundle,
} from "@/lib/offline";
import {
  DosageResult,
  HarvestReminder,
  LabelExtraction,
  Language,
  OfflineBundle,
  ScanResponse,
  ScreenId,
  SprayRecord,
  VerificationResult,
} from "@/types/krishi";

interface ConfirmedProductState {
  productId: string | null;
  productName: string;
  formulation: string;
  activeIngredients: string[];
  concentration: string;
  farmerConfirmed: boolean;
  isDemo: boolean;
  matchStatus?: string;
}

interface AppContextValue {
  screen: ScreenId;
  setScreen: (s: ScreenId) => void;
  lang: Language;
  setLang: (l: Language) => void;
  toggleLang: () => void;
  demoMode: boolean;
  setDemoMode: (v: boolean) => void;
  isOffline: boolean;
  simulateOffline: boolean;
  setSimulateOffline: (v: boolean) => void;
  offlineBundle: OfflineBundle | null;
  syncOfflineNow: () => Promise<void>;
  lastVerifiedDate: string | null;
  pendingSyncCount: number;

  // 5-stage workflow state
  scanResult: ScanResponse | null;
  setScanResult: (r: ScanResponse | null) => void;
  editableExtraction: LabelExtraction | null;
  setEditableExtraction: (e: LabelExtraction | null) => void;
  confirmedProduct: ConfirmedProductState | null;
  setConfirmedProduct: (p: ConfirmedProductState | null) => void;
  selectedCrop: string;
  setSelectedCrop: (c: string) => void;
  selectedPest: string;
  setSelectedPest: (p: string) => void;
  verificationResult: VerificationResult | null;
  setVerificationResult: (v: VerificationResult | null) => void;
  dosageResult: DosageResult | null;
  setDosageResult: (d: DosageResult | null) => void;
  selectedPassportId: string | null;
  setSelectedPassportId: (id: string | null) => void;

  // Records & Reminders
  sprayRecords: SprayRecord[];
  harvestReminders: HarvestReminder[];
  refreshRecords: () => Promise<void>;
  saveSprayRecord: (payload: Record<string, unknown>) => Promise<{ saved: SprayRecord; queuedOffline: boolean }>;

  // Voice modal & TTS
  voiceOpen: boolean;
  setVoiceOpen: (open: boolean) => void;
  speakText: (text: string, langOverride?: Language) => void;

  // Demo Scenario Quick Launcher
  runDemoScenario: (scenario: "A" | "B" | "C" | "D" | "E") => Promise<void>;
  resetDemoData: () => Promise<void>;
  statusToast: string | null;
  showToast: (msg: string) => void;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [screen, setScreen] = useState<ScreenId>("home");
  const [lang, setLang] = useState<Language>("kn");
  const [demoMode, setDemoMode] = useState<boolean>(true);
  const [browserOnline, setBrowserOnline] = useState<boolean>(true);
  const [simulateOffline, setSimulateOffline] = useState<boolean>(false);
  const [offlineBundle, setOfflineBundle] = useState<OfflineBundle | null>(null);
  const [lastVerifiedDate, setLastVerifiedDate] = useState<string | null>(null);
  const [pendingSyncCount, setPendingSyncCount] = useState<number>(0);

  const [scanResult, setScanResult] = useState<ScanResponse | null>(null);
  const [editableExtraction, setEditableExtraction] = useState<LabelExtraction | null>(null);
  const [confirmedProduct, setConfirmedProduct] = useState<ConfirmedProductState | null>(null);
  const [selectedCrop, setSelectedCrop] = useState<string>("");
  const [selectedPest, setSelectedPest] = useState<string>("");
  const [verificationResult, setVerificationResult] = useState<VerificationResult | null>(null);
  const [dosageResult, setDosageResult] = useState<DosageResult | null>(null);
  const [selectedPassportId, setSelectedPassportId] = useState<string | null>(null);

  const [sprayRecords, setSprayRecords] = useState<SprayRecord[]>([]);
  const [harvestReminders, setHarvestReminders] = useState<HarvestReminder[]>([]);
  const [voiceOpen, setVoiceOpen] = useState<boolean>(false);
  const [statusToast, setStatusToast] = useState<string | null>(null);

  const isOffline = !browserOnline || simulateOffline;

  const showToast = useCallback((msg: string) => {
    setStatusToast(msg);
    setTimeout(() => setStatusToast(null), 4000);
  }, []);

  const toggleLang = useCallback(() => {
    setLang((prev) => (prev === "kn" ? "en" : "kn"));
  }, []);

  const speakText = useCallback(
    async (text: string, langOverride?: Language) => {
      if (typeof window === "undefined") return;
      const activeLang = langOverride || lang;

      if (!isOffline) {
        try {
          const ttsRes = await apiFetch<{
            mode: string;
            audio_base64: string | null;
            mime_type?: string | null;
          }>("/api/voice/tts", {
            method: "POST",
            body: JSON.stringify({ text, language: activeLang }),
          });
          if (ttsRes.audio_base64 && ttsRes.mode === "edge_tts_mp3") {
            const audio = new Audio(`data:${ttsRes.mime_type || "audio/mpeg"};base64,${ttsRes.audio_base64}`);
            await audio.play();
            return;
          }
        } catch {
          // Fall back cleanly to browser Web Speech synthesis
        }
      }

      if (!("speechSynthesis" in window)) return;
      try {
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(text);
        utter.lang = activeLang === "kn" ? "kn-IN" : "en-IN";
        utter.rate = 0.92;
        window.speechSynthesis.speak(utter);
      } catch {
        // Ignore browser TTS unavailability gracefully
      }
    },
    [isOffline, lang]
  );

  const refreshRecords = useCallback(async () => {
    const pending = loadPendingSprayRecords();
    setPendingSyncCount(pending.length);

    if (isOffline) {
      const cached = loadCachedSprayRecords();
      const filtered = [...pending, ...cached].filter((r) => (demoMode ? r.is_demo || !r.is_demo : !r.is_demo));
      setSprayRecords(filtered);
      return;
    }

    try {
      // Flush pending offline spray records first
      if (pending.length > 0) {
        for (const p of pending) {
          await apiFetch("/api/spray-records", {
            method: "POST",
            body: JSON.stringify({
              product_id: p.product_id,
              product_name: p.product_name,
              formulation: p.formulation,
              active_ingredient: p.active_ingredient,
              crop: p.crop,
              pest: p.pest,
              application_date: p.application_date,
              quantity_value: p.quantity_value,
              quantity_unit: p.quantity_unit,
              tank_capacity_l: p.tank_capacity_l,
              phi_days: p.phi_days,
              phi_source: p.phi_source,
              verification_state: p.verification_state,
              farmer_alias: p.farmer_alias,
              notes: p.notes,
              is_demo: p.is_demo,
            }),
          });
        }
        clearPendingSprayRecords();
        setPendingSyncCount(0);
        showToast(lang === "kn" ? "ಆಫ್‌ಲೈನ್ ದಾಖಲೆಗಳು ಸಿಂಕ್ ಆಗಿವೆ" : "Pending offline spray records synced.");
      }

      const [recRes, remRes] = await Promise.all([
        apiFetch<{ records: SprayRecord[] }>(`/api/spray-records?include_demo=${demoMode}`),
        apiFetch<{ reminders: HarvestReminder[] }>(`/api/harvest-reminders?include_demo=${demoMode}`),
      ]);
      setSprayRecords(recRes.records);
      setHarvestReminders(remRes.reminders);
      saveCachedSprayRecords(recRes.records);
    } catch {
      const cached = loadCachedSprayRecords();
      setSprayRecords([...pending, ...cached]);
    }
  }, [demoMode, isOffline, lang, showToast]);

  const syncOfflineNow = useCallback(async () => {
    if (isOffline) {
      showToast(lang === "kn" ? "ಸಿಂಕ್ ಮಾಡಲು ಇಂಟರ್ನೆಟ್ ಸಂಪರ್ಕಿಸಿ" : "Connect to internet to sync verified database.");
      return;
    }
    try {
      const bundle = await apiFetch<OfflineBundle>("/api/offline-bundle");
      saveOfflineBundle(bundle);
      setOfflineBundle(bundle);
      const health = await apiFetch<{ database: { last_verified_at: string | null } }>("/api/health");
      setLastVerifiedDate(health.database.last_verified_at);
      await refreshRecords();
      showToast(lang === "kn" ? "ಆಫ್‌ಲೈನ್ ಮಾಹಿತಿ ಯಶಸ್ವಿಯಾಗಿ ಸಿಂಕ್ ಆಗಿದೆ" : "Offline database synced cleanly.");
    } catch {
      showToast(lang === "kn" ? "ಸರ್ವರ್ ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ" : "Could not reach backend server.");
    }
  }, [isOffline, lang, refreshRecords, showToast]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    setBrowserOnline(navigator.onLine);
    const onOnline = () => setBrowserOnline(true);
    const onOffline = () => setBrowserOnline(false);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);

    const cachedBundle = loadOfflineBundle();
    if (cachedBundle) setOfflineBundle(cachedBundle);
    setPendingSyncCount(loadPendingSprayRecords().length);

    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  useEffect(() => {
    if (!isOffline) {
      syncOfflineNow();
    } else {
      refreshRecords();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [demoMode, isOffline]);

  const saveSprayRecord = useCallback(
    async (payload: Record<string, unknown>) => {
      if (isOffline) {
        const localRecord: SprayRecord = {
          id: `offline-${Date.now()}`,
          farmer_alias: String(payload.farmer_alias || "Farmer Plot"),
          product_id: (payload.product_id as string) || null,
          product_name: String(payload.product_name),
          formulation: String(payload.formulation),
          active_ingredient: String(payload.active_ingredient),
          crop: String(payload.crop),
          pest: String(payload.pest),
          application_date: String(payload.application_date),
          quantity_value: Number(payload.quantity_value),
          quantity_unit: String(payload.quantity_unit),
          tank_capacity_l: payload.tank_capacity_l ? Number(payload.tank_capacity_l) : null,
          phi_days: payload.phi_days !== undefined && payload.phi_days !== null ? Number(payload.phi_days) : null,
          phi_source: (payload.phi_source as string) || null,
          verification_state: (payload.verification_state as "GREEN" | "RED" | "YELLOW") || "YELLOW",
          earliest_harvest_date: null,
          notes: String(payload.notes || "Saved offline; pending server sync."),
          is_demo: Boolean(payload.is_demo),
          passport_token: `OFFLINE-${Date.now().toString(36).toUpperCase()}`,
          created_at: new Date().toISOString(),
          pending_sync: true,
        };
        queuePendingSprayRecord(localRecord);
        setPendingSyncCount(loadPendingSprayRecords().length);
        setSprayRecords((prev) => [localRecord, ...prev]);
        return { saved: localRecord, queuedOffline: true };
      }

      const saved = await apiFetch<SprayRecord>("/api/spray-records", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      await refreshRecords();
      return { saved, queuedOffline: false };
    },
    [isOffline, refreshRecords]
  );

  const runDemoScenario = useCallback(
    async (scenario: "A" | "B" | "C" | "D" | "E") => {
      setDemoMode(true);
      if (scenario === "A" || scenario === "D") {
        // Coragen on Tomato Fruit Borer -> GREEN + Dosage Calculation
        const fd = new FormData();
        fd.append("sample_key", "coragen");
        const scan = await apiFetch<ScanResponse>("/api/scan", { method: "POST", body: fd });
        setScanResult(scan);
        setEditableExtraction(scan.extraction);
        setConfirmedProduct({
          productId: "demo-prod-coragen",
          productName: "Chlorantraniliprole 18.5% SC",
          formulation: "18.5% SC",
          activeIngredients: ["Chlorantraniliprole"],
          concentration: "18.5% w/w",
          farmerConfirmed: true,
          isDemo: true,
          matchStatus: "EXACT_MATCH",
        });
        setSelectedCrop("Tomato");
        setSelectedPest("Fruit Borer");
        const ver = await apiFetch<VerificationResult>("/api/verify-use", {
          method: "POST",
          body: JSON.stringify({
            product_id: "demo-prod-coragen",
            product_name: "Chlorantraniliprole 18.5% SC",
            formulation: "18.5% SC",
            crop: "Tomato",
            pest: "Fruit Borer",
            farmer_confirmed_product: true,
          }),
        });
        setVerificationResult(ver);
        if (scenario === "D" && ver.matched_approved_use) {
          const dose = await apiFetch<DosageResult>("/api/calculate-dose", {
            method: "POST",
            body: JSON.stringify({
              product_id: "demo-prod-coragen",
              approved_use_id: ver.matched_approved_use.id,
              verification_decision: ver.decision,
              formulation_confirmed: true,
              tank_capacity_l: 15,
              tank_count: 1,
            }),
          });
          setDosageResult(dose);
          setScreen("dosage");
        } else {
          setDosageResult(null);
          setScreen("verify");
        }
      } else if (scenario === "B") {
        // Monocrotophos on Tomato -> RED
        setConfirmedProduct({
          productId: "demo-prod-monocrotophos",
          productName: "Monocrotophos 36% SL",
          formulation: "36% SL",
          activeIngredients: ["Monocrotophos"],
          concentration: "36.0% w/w",
          farmerConfirmed: true,
          isDemo: true,
          matchStatus: "EXACT_MATCH",
        });
        setSelectedCrop("Tomato");
        setSelectedPest("Fruit Borer");
        const ver = await apiFetch<VerificationResult>("/api/verify-use", {
          method: "POST",
          body: JSON.stringify({
            product_id: "demo-prod-monocrotophos",
            product_name: "Monocrotophos 36% SL",
            formulation: "36% SL",
            crop: "Tomato",
            pest: "Fruit Borer",
            farmer_confirmed_product: true,
          }),
        });
        setVerificationResult(ver);
        setDosageResult(null);
        setScreen("verify");
      } else if (scenario === "C") {
        // Unknown / Uncertain product -> YELLOW
        const fd = new FormData();
        fd.append("sample_key", "unknown");
        const scan = await apiFetch<ScanResponse>("/api/scan", { method: "POST", body: fd });
        setScanResult(scan);
        setEditableExtraction(scan.extraction);
        setConfirmedProduct({
          productId: null,
          productName: "Unknown Agro Bottle (Blurry Label)",
          formulation: "Unknown",
          activeIngredients: [],
          concentration: "",
          farmerConfirmed: true,
          isDemo: true,
        });
        setSelectedCrop("Tomato");
        setSelectedPest("Fruit Borer");
        const ver = await apiFetch<VerificationResult>("/api/verify-use", {
          method: "POST",
          body: JSON.stringify({
            product_name: "Unknown Agro Bottle (Blurry Label)",
            formulation: "Unknown",
            crop: "Tomato",
            pest: "Fruit Borer",
            farmer_confirmed_product: true,
          }),
        });
        setVerificationResult(ver);
        setDosageResult(null);
        setScreen("verify");
      } else if (scenario === "E") {
        // Missing PHI (Mancozeb on Tomato) -> No definitive harvest date
        setConfirmedProduct({
          productId: "demo-prod-mancozeb",
          productName: "Mancozeb 75% WP",
          formulation: "75% WP",
          activeIngredients: ["Mancozeb"],
          concentration: "75.0% w/w",
          farmerConfirmed: true,
          isDemo: true,
        });
        setSelectedCrop("Tomato");
        setSelectedPest("Early Blight");
        await refreshRecords();
        setScreen("history");
      }
    },
    [refreshRecords]
  );

  const resetDemoData = useCallback(async () => {
    await apiFetch("/api/demo/reset", { method: "POST" });
    await refreshRecords();
    showToast(lang === "kn" ? "ಡೆಮೊ ಮಾಹಿತಿ ಮರುಹೊಂದಿಸಲಾಗಿದೆ" : "Demo scenario data reset cleanly.");
  }, [lang, refreshRecords, showToast]);

  return (
    <AppContext.Provider
      value={{
        screen,
        setScreen,
        lang,
        setLang,
        toggleLang,
        demoMode,
        setDemoMode,
        isOffline,
        simulateOffline,
        setSimulateOffline,
        offlineBundle,
        syncOfflineNow,
        lastVerifiedDate,
        pendingSyncCount,
        scanResult,
        setScanResult,
        editableExtraction,
        setEditableExtraction,
        confirmedProduct,
        setConfirmedProduct,
        selectedCrop,
        setSelectedCrop,
        selectedPest,
        setSelectedPest,
        verificationResult,
        setVerificationResult,
        dosageResult,
        setDosageResult,
        selectedPassportId,
        setSelectedPassportId,
        sprayRecords,
        harvestReminders,
        refreshRecords,
        saveSprayRecord,
        voiceOpen,
        setVoiceOpen,
        speakText,
        runDemoScenario,
        resetDemoData,
        statusToast,
        showToast,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}
