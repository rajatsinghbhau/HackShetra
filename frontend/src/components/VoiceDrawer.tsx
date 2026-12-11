"use client";

import React, { useState } from "react";
import { CheckCircle2, Mic, MicOff, Volume2, X } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch } from "@/lib/api";

interface VoiceResult {
  intent: string;
  transcript: string;
  detected_product: string | null;
  detected_crop: { en: string; kn: string } | null;
  detected_pest: { en: string; kn: string } | null;
  requires_confirmation: boolean;
  confirmation_prompt_kn: string;
  confirmation_prompt_en: string;
}

const QUICK_KANNADA_PHRASES = [
  "ಟೊಮೆಟೊ ಬೆಳೆಗೆ ಕೊರಾಜನ್ ಸಿಂಪಡಿಸಬಹುದೇ?",
  "ಹತ್ತಿ ಬೆಳೆಗೆ ಇಮಿಡಾಕ್ಲೋಪ್ರಿಡ್ ಬಳಸಬಹುದೇ?",
  "ಕೊಯ್ಲು ಯಾವಾಗ ಮಾಡಬಹುದು?",
];

export function VoiceDrawer() {
  const {
    voiceOpen,
    setVoiceOpen,
    lang,
    speakText,
    setSelectedCrop,
    setSelectedPest,
    setConfirmedProduct,
    setScreen,
    isOffline,
  } = useApp();

  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [voiceResult, setVoiceResult] = useState<VoiceResult | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!voiceOpen) return null;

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
    try {
      const res = await apiFetch<VoiceResult>("/api/voice/understand", {
        method: "POST",
        body: JSON.stringify({ transcript: text, language: lang, confirmed_selection: false }),
      });
      setVoiceResult(res);
      speakText(lang === "kn" ? res.confirmation_prompt_kn : res.confirmation_prompt_en);
    } catch (err) {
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
          if (sttRes.transcript) setTranscript(sttRes.transcript);
          if (sttRes.understanding) {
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
      recognition.onerror = () => {
        setListening(false);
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
    } else if (voiceResult.intent === "SCAN_BOTTLE") {
      setScreen("scan");
    } else {
      setScreen("verify");
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/50 flex items-end sm:items-center justify-center p-0 sm:p-4">
      <div className="bg-white w-full sm:max-w-md rounded-t-3xl sm:rounded-3xl p-5 shadow-2xl space-y-4 max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-bold text-[#14532D]">
              {lang === "kn" ? "ಕನ್ನಡ ಧ್ವನಿ ಸಹಾಯಕ" : "Kannada & English Voice Helper"}
            </h2>
            <p className="text-xs text-stone-500">
              {lang === "kn"
                ? "ಧ್ವನಿ ಗುರುತಿಸಿದ ನಂತರ ನಿಮ್ಮ ದೃಢೀಕರಣ ಕಡ್ಡಾಯವಾಗಿದೆ."
                : "Voice suggestions always require your tap confirmation."}
            </p>
          </div>
          <button
            onClick={() => setVoiceOpen(false)}
            className="w-9 h-9 rounded-full bg-stone-100 flex items-center justify-center text-stone-700"
            aria-label="Close voice assistant"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Large Microphone Button */}
        <div className="flex flex-col items-center py-3">
          <button
            onClick={startMic}
            className={`w-20 h-20 rounded-full flex items-center justify-center shadow-md transition-transform active:scale-95 ${listening
              ? "bg-red-600 text-white animate-pulse"
              : "bg-[#14532D] hover:bg-[#0f3f22] text-white"
              }`}
          >
            {listening ? <MicOff className="w-9 h-9" /> : <Mic className="w-9 h-9" />}
          </button>
          <span className="mt-2 text-sm font-semibold text-stone-700">
            {listening
              ? lang === "kn"
                ? "ಕೇಳಿಸಿಕೊಳ್ಳುತ್ತಿದೆ... ಮಾತನಾಡಿ"
                : "Listening... Speak now"
              : lang === "kn"
                ? "ಮಾತನಾಡಲು ಮೈಕ್ ಒತ್ತಿ"
                : "Tap mic to speak"}
          </span>
        </div>

        {/* Manual / Fallback Text Input */}
        <div className="space-y-2">
          <label className="block text-xs font-semibold text-stone-600">
            {lang === "kn" ? "ಅಥವಾ ಇಲ್ಲಿ ಟೈಪ್ ಮಾಡಿ / ಉದಾಹರಣೆ ಒತ್ತಿ:" : "Or type / tap a Kannada sample phrase:"}
          </label>
          <div className="flex gap-2">
            <input
              type="text"
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              placeholder={lang === "kn" ? "ಉದಾ: ಟೊಮೆಟೊ ಬೆಳೆಗೆ ಕೊರಾಜನ್..." : "e.g. Coragen for Tomato..."}
              className="flex-1 rounded-xl border border-stone-300 px-3 py-2.5 text-sm"
            />
            <button
              onClick={() => analyzeTranscript(transcript)}
              className="px-4 py-2.5 rounded-xl bg-[#14532D] text-white text-sm font-semibold"
            >
              {lang === "kn" ? "ತಿಳಿ" : "Go"}
            </button>
          </div>
          <div className="flex flex-wrap gap-1.5 pt-1">
            {QUICK_KANNADA_PHRASES.map((phrase) => (
              <button
                key={phrase}
                onClick={() => {
                  setTranscript(phrase);
                  analyzeTranscript(phrase);
                }}
                className="text-xs px-2.5 py-1.5 rounded-lg bg-stone-100 hover:bg-emerald-50 text-stone-800 border border-stone-200 text-left"
              >
                {phrase}
              </button>
            ))}
          </div>
        </div>

        {errorMsg && (
          <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">
            {errorMsg}
          </div>
        )}

        {/* Explicit Confirmation Card */}
        {voiceResult && (
          <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 space-y-3">
            <div className="flex items-start justify-between gap-2">
              <p className="text-sm font-semibold text-emerald-950">
                {lang === "kn" ? voiceResult.confirmation_prompt_kn : voiceResult.confirmation_prompt_en}
              </p>
              <button
                onClick={() =>
                  speakText(lang === "kn" ? voiceResult.confirmation_prompt_kn : voiceResult.confirmation_prompt_en)
                }
                className="p-2 rounded-lg bg-white border border-emerald-200 text-[#14532D] shrink-0"
                aria-label="Read aloud"
              >
                <Volume2 className="w-4 h-4" />
              </button>
            </div>

            {(voiceResult.detected_product || voiceResult.detected_crop || voiceResult.detected_pest) && (
              <div className="text-xs space-y-1 text-stone-700 bg-white p-2.5 rounded-xl border border-emerald-100">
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
                    <strong>{lang === "kn" ? "ಕೀಟ:" : "Pest:"}</strong> {voiceResult.detected_pest.kn} ({voiceResult.detected_pest.en})
                  </div>
                )}
              </div>
            )}

            <div className="flex gap-2">
              <button
                onClick={confirmAndApply}
                className="flex-1 inline-flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-xl bg-[#14532D] text-white text-sm font-semibold"
              >
                <CheckCircle2 className="w-4 h-4" />
                {lang === "kn" ? "ಸರಿ — ಮುಂದುವರಿಯಿರಿ" : "Confirm & Continue"}
              </button>
              <button
                onClick={() => setVoiceResult(null)}
                className="px-3 py-2.5 rounded-xl bg-white border border-stone-300 text-sm font-semibold text-stone-700"
              >
                {lang === "kn" ? "ರದ್ದು" : "Cancel"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
