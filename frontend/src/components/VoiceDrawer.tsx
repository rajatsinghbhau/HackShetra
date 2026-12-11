"use client";

import React, { useState } from "react";
import { CheckCircle2, Mic, MicOff, Square, Volume2, X } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { KrishiAvatar } from "@/components/KrishiAvatar";
import { apiFetch } from "@/lib/api";
import { AvatarState } from "@/types/krishi";

interface VoiceResult {
  intent: string;
  transcript: string;
  detected_product: string | null;
  detected_crop: { en: string; kn: string } | null;
  detected_pest: { en: string; kn: string } | null;
  requires_confirmation: boolean;
  assistant_answer_kn?: string | null;
  assistant_answer_en?: string | null;
  confirmation_prompt_kn: string;
  confirmation_prompt_en: string;
  ai_generated?: boolean;
  uncertain?: boolean;
}

const QUICK_PHRASES: Record<"kn" | "en", string[]> = {
  kn: [
    "ಈ ಎಲೆಗೆ ಏನಾಗಿದೆ?",
    "ಮಳೆ ಬರುವಾಗ ಸಿಂಪಡಿಸಬಹುದೇ?",
    "ಟೊಮೆಟೊ ಬೆಳೆಗೆ ಕೊರಾಜನ್ ಸಿಂಪಡಿಸಬಹುದೇ?",
    "15 ಲೀಟರ್ ಟ್ಯಾಂಕ್‌ಗೆ ಎಷ್ಟು ಹಾಕಬೇಕು?",
    "ಕೊಯ್ಲು ಯಾವಾಗ ಮಾಡಬಹುದು?",
  ],
  en: [
    "What happened to this leaf?",
    "Can I spray during rain?",
    "Can I spray Coragen on Tomato?",
    "How much for a 15L tank?",
    "When can I harvest?",
  ],
};

export function VoiceDrawer() {
  const {
    voiceOpen,
    setVoiceOpen,
    lang,
    toggleLang,
    speakText,
    stopSpeaking,
    speechTelemetry,
    setSelectedCrop,
    setSelectedPest,
    confirmedProduct,
    setConfirmedProduct,
    verificationResult,
    dosageResult,
    cropDiagnosis,
    setScreen,
    isOffline,
  } = useApp();

  const [listening, setListening] = useState(false);
  const [thinking, setThinking] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [voiceResult, setVoiceResult] = useState<VoiceResult | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!voiceOpen) return null;

  const isUncertainResult =
    Boolean(voiceResult) &&
    (Boolean(voiceResult?.uncertain) ||
      (!voiceResult?.detected_product && !voiceResult?.detected_crop && !voiceResult?.assistant_answer_kn) ||
      voiceResult?.intent === "CHECK_LEAF");

  const avatarState: AvatarState = speechTelemetry.isSpeaking
    ? "speaking"
    : listening
    ? "listening"
    : thinking
    ? "thinking"
    : errorMsg
    ? "error"
    : isUncertainResult
    ? "uncertain"
    : "idle";

  const analyzeTranscript = async (text: string) => {
    setErrorMsg(null);
    if (!text.trim()) return;
    if (isOffline) {
      setErrorMsg(
        lang === "kn"
          ? "ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ ಧ್ವನಿ ವಿಶ್ಲೇಷಣೆ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಕೆಳಗಿನ ಬಟನ್‌ಗಳನ್ನು ಬಳಸಿ."
          : "Cloud voice parsing is unavailable offline. Please use the tap buttons in the app."
      );
      return;
    }
    setThinking(true);
    try {
      const res = await apiFetch<VoiceResult>("/api/voice/understand", {
        method: "POST",
        body: JSON.stringify({
          transcript: text,
          language: lang,
          confirmed_selection: false,
          context: {
            confirmed_product: confirmedProduct,
            verification_result: verificationResult,
            dosage_result: dosageResult,
            crop_diagnosis: cropDiagnosis,
          },
        }),
      });
      setVoiceResult(res);
      setThinking(false);
      speakText(lang === "kn" ? res.confirmation_prompt_kn : res.confirmation_prompt_en);
    } catch (err) {
      setThinking(false);
      setErrorMsg(err instanceof Error ? err.message : "Voice service unavailable.");
    }
  };

  const startRecordedUploadFallback = async () => {
    if (isOffline || typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setErrorMsg(
        lang === "kn"
          ? "ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಮೈಕ್ರೊಫೋನ್ ಸೇವೆ ಬೆಂಬಲಿತವಾಗಿಲ್ಲ. ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಟ್ಯಾಪ್ ಮಾಡಿ."
          : "Browser microphone recording is unavailable. Type or tap a sample phrase below."
      );
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      const chunks: BlobPart[] = [];
      setListening(true);

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunks.push(e.data);
      };

      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        setListening(false);
        setThinking(true);
        const blob = new Blob(chunks, { type: "audio/webm" });
        const fd = new FormData();
        fd.append("audio", blob, "voice.webm");
        fd.append("language", lang);
        try {
          const sttRes = await apiFetch<{
            transcript: string;
            understanding: VoiceResult | null;
            message_kn?: string;
            message_en?: string;
          }>("/api/voice/stt", { method: "POST", body: fd });
          setThinking(false);
          if (sttRes.transcript) {
            setTranscript(sttRes.transcript);
            await analyzeTranscript(sttRes.transcript);
          } else if (sttRes.understanding) {
            setVoiceResult(sttRes.understanding);
            speakText(
              lang === "kn"
                ? sttRes.understanding.confirmation_prompt_kn
                : sttRes.understanding.confirmation_prompt_en
            );
          } else {
            setErrorMsg((lang === "kn" ? sttRes.message_kn : sttRes.message_en) || "Transcription unavailable.");
          }
        } catch (err) {
          setThinking(false);
          setErrorMsg(err instanceof Error ? err.message : "Voice upload failed.");
        }
      };

      recorder.start();
      setTimeout(() => {
        if (recorder.state === "recording") recorder.stop();
      }, 4500);
    } catch {
      setListening(false);
      setErrorMsg(
        lang === "kn"
          ? "ಮೈಕ್ರೊಫೋನ್ ಅನುಮತಿ ನಿರಾಕರಿಸಲಾಗಿದೆ. ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ."
          : "Microphone permission denied. Type or tap below."
      );
    }
  };

  const startMic = () => {
    setErrorMsg(null);
    stopSpeaking();
    if (typeof window === "undefined") return;
    const SpeechRec =
      (window as unknown as { SpeechRecognition?: new () => unknown; webkitSpeechRecognition?: new () => unknown })
        .SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: new () => unknown }).webkitSpeechRecognition;

    if (!SpeechRec) {
      void startRecordedUploadFallback();
      return;
    }

    try {
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      const recognition = new SpeechRec() as any;
      recognition.lang = lang === "kn" ? "kn-IN" : "en-IN";
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;
      setListening(true);
      recognition.onresult = (event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => {
        const spoken = event.results[0][0].transcript;
        setTranscript(spoken);
        setListening(false);
        analyzeTranscript(spoken);
      };
      recognition.onerror = (ev: { error?: string }) => {
        setListening(false);
        const errCode = ev?.error || "";
        if (errCode === "language-not-supported" || errCode === "service-not-allowed") {
          void startRecordedUploadFallback();
          return;
        }
        setErrorMsg(
          lang === "kn"
            ? "ಧ್ವನಿ ಕೇಳಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಬಟನ್ ಅಥವಾ ಟೈಪಿಂಗ್ ಬಳಸಿ."
            : "Could not capture microphone audio. Use text or tap controls below."
        );
      };
      recognition.onend = () => setListening(false);
      recognition.start();
    } catch {
      setListening(false);
    }
  };

  const confirmAndApply = () => {
    if (!voiceResult) return;
    if (voiceResult.detected_crop) setSelectedCrop(voiceResult.detected_crop.en);
    if (voiceResult.detected_pest) setSelectedPest(voiceResult.detected_pest.en);
    if (voiceResult.detected_product) {
      setConfirmedProduct({
        productId: null,
        productName: voiceResult.detected_product,
        formulation:
          voiceResult.detected_product.includes("18.5% SC")
            ? "18.5% SC"
            : voiceResult.detected_product.includes("17.8% SL")
              ? "17.8% SL"
              : voiceResult.detected_product.includes("36% SL")
                ? "36% SL"
                : "75% WP",
        activeIngredients: [],
        concentration: "",
        farmerConfirmed: true,
        isDemo: true,
      });
    }
    setVoiceOpen(false);
    if (voiceResult.intent === "CHECK_HARVEST" || voiceResult.intent === "VIEW_HISTORY") {
      setScreen("history");
    } else if (voiceResult.intent === "CHECK_LEAF") {
      setScreen("crop-check");
    } else if (voiceResult.intent === "ASK_DOSAGE") {
      setScreen(verificationResult?.decision === "GREEN" ? "dosage" : "verify");
    } else if (voiceResult.intent === "ASK_SAFETY") {
      setScreen("protection");
    } else if (voiceResult.intent === "SCAN_BOTTLE") {
      setScreen("scan");
    } else {
      setScreen("verify");
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/50 flex items-end sm:items-center justify-center p-0 sm:p-4">
      <div className="bg-[#F7F8F3] w-full sm:max-w-md rounded-t-3xl sm:rounded-3xl p-5 shadow-2xl space-y-4 max-h-[92vh] overflow-y-auto border border-stone-200">
        {/* Clean Header + Kannada Language Indicator */}
        <div className="flex items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-extrabold text-[#174D35]">
              {lang === "kn" ? "ಕೃಷಿಕವಚ ಸಹಾಯಕ" : "KrishiKavach Assistant"}
            </h2>
            <div className="flex items-center gap-1.5 mt-0.5">
              <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-[#174D35] text-[10px] font-bold">
                {lang === "kn" ? "ಕನ್ನಡ ಧ್ವನಿ" : "English Voice"}
              </span>
              <button
                type="button"
                onClick={toggleLang}
                className="text-[10px] font-bold text-[#2E9B62] underline"
              >
                {lang === "kn" ? "Switch to English" : "ಕನ್ನಡಕ್ಕೆ ಬದಲಾಯಿಸಿ"}
              </button>
            </div>
          </div>
          <button
            onClick={() => {
              stopSpeaking();
              setVoiceOpen(false);
            }}
            className="w-9 h-9 rounded-full bg-white border border-stone-200 flex items-center justify-center text-stone-700"
            aria-label="Close voice assistant"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Central Animated Male Avatar + Mic Controls */}
        <div className="bg-white rounded-3xl border border-stone-200 p-4 flex flex-col items-center gap-3 shadow-xs">
          <KrishiAvatar
            state={avatarState}
            viseme={speechTelemetry.viseme}
            jawOpen={speechTelemetry.jawOpen}
            lipSyncMode={speechTelemetry.lipSyncMode}
            activeWord={speechTelemetry.activeWord}
            lang={lang}
          />

          <div className="flex items-center gap-3 pt-1">
            <button
              onClick={startMic}
              className={`w-16 h-16 rounded-full flex items-center justify-center shadow-md transition-transform active:scale-95 ${
                listening
                  ? "bg-red-600 text-white animate-pulse"
                  : "bg-[#174D35] hover:bg-[#113b28] text-white"
              }`}
              aria-label={listening ? "Stop listening" : "Speak in Kannada"}
            >
              {listening ? <MicOff className="w-7 h-7" /> : <Mic className="w-7 h-7" />}
            </button>

            {speechTelemetry.isSpeaking && (
              <button
                type="button"
                onClick={stopSpeaking}
                className="px-3.5 py-2.5 rounded-2xl bg-stone-100 hover:bg-stone-200 border border-stone-300 text-xs font-bold text-stone-800 inline-flex items-center gap-1.5"
              >
                <Square className="w-3.5 h-3.5 fill-current" />
                {lang === "kn" ? "ನಿಲ್ಲಿಸಿ" : "Stop Audio"}
              </button>
            )}
          </div>
        </div>

        {/* Conversation Area + Tap Fallbacks */}
        <div className="bg-white rounded-3xl border border-stone-200 p-3.5 space-y-2.5">
          <div className="flex gap-2">
            <input
              type="text"
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && transcript.trim()) {
                  analyzeTranscript(transcript);
                }
              }}
              placeholder={lang === "kn" ? "ಯಾವುದೇ ಕೃಷಿ ಪ್ರಶ್ನೆ ಕೇಳಿ..." : "Ask any farming or pesticide question..."}
              className="flex-1 rounded-xl border border-stone-300 px-3 py-2.5 text-sm bg-[#F7F8F3]"
            />
            <button
              onClick={() => analyzeTranscript(transcript)}
              className="px-4 py-2.5 rounded-xl bg-[#174D35] text-white text-sm font-bold"
            >
              {lang === "kn" ? "ಕೇಳಿ" : "Ask"}
            </button>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {QUICK_PHRASES[lang].map((phrase) => (
              <button
                key={phrase}
                onClick={() => {
                  setTranscript(phrase);
                  analyzeTranscript(phrase);
                }}
                className="text-xs px-2.5 py-1.5 rounded-xl bg-[#F7F8F3] hover:bg-emerald-50 text-stone-800 border border-stone-200 text-left font-medium"
              >
                {phrase}
              </button>
            ))}
          </div>
        </div>

        {errorMsg && (
          <div className="p-3 rounded-2xl bg-amber-50 border border-amber-200 text-xs text-amber-900 font-medium">
            {errorMsg}
          </div>
        )}

        {/* Spoken & Text Response + Explicit Confirmation Card */}
        {voiceResult && (
          <div className="p-4 rounded-3xl bg-white border-2 border-[#2E9B62]/40 space-y-3 shadow-xs">
            <div className="flex items-start justify-between gap-2">
              <p className="text-sm font-bold text-[#174D35] leading-relaxed">
                {lang === "kn" ? voiceResult.confirmation_prompt_kn : voiceResult.confirmation_prompt_en}
              </p>
              <button
                onClick={() =>
                  speakText(lang === "kn" ? voiceResult.confirmation_prompt_kn : voiceResult.confirmation_prompt_en)
                }
                className="p-2 rounded-xl bg-emerald-50 border border-emerald-200 text-[#174D35] shrink-0"
                aria-label="Replay audio"
                title={lang === "kn" ? "ಮತ್ತೆ ಕೇಳಿ" : "Replay audio"}
              >
                <Volume2 className="w-4 h-4" />
              </button>
            </div>

            {(voiceResult.detected_product || voiceResult.detected_crop || voiceResult.detected_pest) && (
              <div className="text-xs space-y-1 text-stone-700 bg-[#F7F8F3] p-2.5 rounded-2xl border border-stone-200">
                {voiceResult.detected_product && (
                  <div>
                    <strong>{lang === "kn" ? "ಔಷಧಿ:" : "Product:"}</strong> {voiceResult.detected_product}
                  </div>
                )}
                {voiceResult.detected_crop && (
                  <div>
                    <strong>{lang === "kn" ? "ಬೆಳೆ:" : "Crop:"}</strong> {voiceResult.detected_crop.kn} ({voiceResult.detected_crop.en})
                  </div>
                )}
                {voiceResult.detected_pest && (
                  <div>
                    <strong>{lang === "kn" ? "ಕೀಟ/ರೋಗ:" : "Target:"}</strong> {voiceResult.detected_pest.kn} ({voiceResult.detected_pest.en})
                  </div>
                )}
              </div>
            )}

            <div className="flex gap-2">
              {voiceResult.intent === "GENERAL_AI_QA" ? (
                <button
                  onClick={() => {
                    stopSpeaking();
                    setVoiceOpen(false);
                    setScreen("scan");
                  }}
                  className="flex-1 inline-flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-2xl bg-[#174D35] text-white text-sm font-bold"
                >
                  <CheckCircle2 className="w-4 h-4 text-[#6EE7B7]" />
                  {lang === "kn" ? "ಬಾಟಲಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ →" : "Scan Pesticide Bottle →"}
                </button>
              ) : (
                <button
                  onClick={confirmAndApply}
                  className="flex-1 inline-flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-2xl bg-[#174D35] text-white text-sm font-bold"
                >
                  <CheckCircle2 className="w-4 h-4 text-[#6EE7B7]" />
                  {voiceResult.intent === "CHECK_LEAF"
                    ? lang === "kn"
                      ? "ಎಲೆ ಫೋಟೋ ಕಳುಹಿಸಿ →"
                      : "Upload Leaf Photo →"
                    : lang === "kn"
                    ? "ಸರಿ — ಮುಂದುವರಿಯಿರಿ"
                    : "Confirm & Continue"}
                </button>
              )}
              <button
                onClick={() => {
                  stopSpeaking();
                  setVoiceResult(null);
                }}
                className="px-3 py-2.5 rounded-2xl bg-stone-100 border border-stone-300 text-sm font-semibold text-stone-700"
              >
                {lang === "kn" ? "ರದ್ದು" : "Clear"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
