"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  Camera,
  ImagePlus,
  Loader2,
  RotateCcw,
  Sparkles,
  Zap,
  ZapOff,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { StepProgressBar } from "@/components/StepProgressBar";
import { apiFetch } from "@/lib/api";
import { ScanResponse } from "@/types/krishi";

const DEMO_SAMPLES = [
  { key: "coragen", labelEn: "Coragen (18.5% SC)", labelKn: "ಕೊರಾಜನ್ (18.5% SC)" },
  { key: "imidacloprid", labelEn: "Confidor (17.8% SL)", labelKn: "ಕಾನ್ಫಿಡಾರ್ (17.8% SL)" },
  { key: "monocrotophos", labelEn: "Monocrotophos (36% SL)", labelKn: "ಮೊನೋಕ್ರೋಟೋಫಾಸ್ (36% SL)" },
  { key: "mancozeb", labelEn: "Mancozeb (75% WP)", labelKn: "ಮ್ಯಾಂಕೋಜೆಬ್ (75% WP)" },
  { key: "unknown", labelEn: "Blurry / Unknown Bottle", labelKn: "ಅಸ್ಪಷ್ಟ ಬಾಟಲಿ" },
];

export function ScanScreen() {
  const {
    lang,
    setScreen,
    setScanResult,
    setEditableExtraction,
    setConfirmedProduct,
    setVerificationResult,
    setDosageResult,
    isOffline,
    demoMode,
    showToast,
  } = useApp();

  const cameraInputRef = useRef<HTMLInputElement>(null);
  const galleryInputRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const [cameraOpen, setCameraOpen] = useState<boolean>(false);
  const [flashOn, setFlashOn] = useState<boolean>(false);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [ocrTextInput, setOcrTextInput] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const stopCameraStream = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setCameraOpen(false);
    setFlashOn(false);
  };

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  useEffect(() => {
    if (cameraOpen && videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
      void videoRef.current.play().catch(() => {});
    }
  }, [cameraOpen]);

  const startLiveCamera = async () => {
    setErrorMsg(null);
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      cameraInputRef.current?.click();
      return;
    }
    try {
      let stream: MediaStream;
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: "environment" } },
          audio: false,
        });
      } catch {
        stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      }
      streamRef.current = stream;
      setCameraOpen(true);
    } catch {
      setErrorMsg(
        lang === "kn"
          ? "ಕ್ಯಾಮೆರಾ ಅನುಮತಿ ಸಿಗಲಿಲ್ಲ. ಗ್ಯಾಲರಿಯಿಂದ ಆಯ್ಕೆಮಾಡಿ ಅಥವಾ ಕೆಳಗಿನ ಡೆಮೊ ಬಾಟಲಿ ಬಳಸಿ."
          : "Camera access was unavailable. Upload an image from Gallery or use a Demo sample below."
      );
    }
  };

  const toggleFlash = async () => {
    if (!streamRef.current) {
      showToast(lang === "kn" ? "ಮೊದಲು ಕ್ಯಾಮೆರಾ ತೆರೆಯಿರಿ" : "Open camera first to toggle flash.");
      return;
    }
    const track = streamRef.current.getVideoTracks()[0];
    if (!track) return;
    const next = !flashOn;
    try {
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      await track.applyConstraints({ advanced: [{ torch: next }] } as any);
      setFlashOn(next);
    } catch {
      showToast(lang === "kn" ? "ಈ ಸಾಧನದಲ್ಲಿ ಫ್ಲ್ಯಾಶ್ ಬೆಂಬಲ ಇಲ್ಲ" : "Hardware flash not supported on this device.");
    }
  };

  const snapAndScan = () => {
    const video = videoRef.current;
    if (!video) {
      void startLiveCamera();
      return;
    }
    const width = video.videoWidth || 1280;
    const height = video.videoHeight || 720;
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, width, height);
    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const captured = new File([blob], `bottle-capture-${Date.now()}.jpg`, {
          type: "image/jpeg",
        });
        stopCameraStream();
        setSelectedFile(captured);
        setPreviewUrl(URL.createObjectURL(captured));
        void runScan(undefined, captured);
      },
      "image/jpeg",
      0.92
    );
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setErrorMsg(null);
    stopCameraStream();
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleRetake = () => {
    setSelectedFile(null);
    setPreviewUrl(null);
    setErrorMsg(null);
    void startLiveCamera();
  };

  const runScan = async (sampleKey?: string, fileOverride?: File) => {
    setErrorMsg(null);
    if (isOffline) {
      setErrorMsg(
        lang === "kn"
          ? "ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ AI ಲೇಬಲ್ ಸ್ಕ್ಯಾನ್ ಕೆಲಸ ಮಾಡುವುದಿಲ್ಲ. ದಯವಿಟ್ಟು 'ಪರಿಶೀಲಿತ ಪಟ್ಟಿ' ಬಳಸಿ."
          : "Cloud AI/OCR bottle scanning requires internet. Use Verified Library offline."
      );
      return;
    }

    const fileToSend = fileOverride || selectedFile;
    setLoading(true);
    try {
      const fd = new FormData();
      if (sampleKey) {
        fd.append("sample_key", sampleKey);
      } else if (fileToSend) {
        fd.append("image", fileToSend);
        if (ocrTextInput.trim()) fd.append("ocr_text", ocrTextInput.trim());
      } else if (ocrTextInput.trim()) {
        fd.append("ocr_text", ocrTextInput.trim());
      } else {
        setLoading(false);
        void startLiveCamera();
        return;
      }

      const res = await apiFetch<ScanResponse>("/api/scan", {
        method: "POST",
        body: fd,
      });
      setScanResult(res);
      setEditableExtraction(res.extraction);
      setConfirmedProduct(null);
      setVerificationResult(null);
      setDosageResult(null);
      showToast(lang === "kn" ? "ಲೇಬಲ್ ಮಾಹಿತಿ ಓದಲಾಗಿದೆ" : "Bottle label read successfully.");
      setScreen("confirm");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Scan failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4 animate-fade-up">
      <StepProgressBar
        activeStep={1}
        title={lang === "kn" ? "ಔಷಧಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ" : "Scan Pesticide"}
        backTo="home"
      />

      <div className="bg-white rounded-3xl p-4 border border-stone-200/80 shadow-xs space-y-4">
        {/* Instruction Pill */}
        <div className="flex items-center justify-center gap-2 px-3 py-2 rounded-2xl bg-[#F7F8F3] border border-stone-200 text-xs sm:text-sm font-semibold text-[#174D35]">
          <Camera className="w-4 h-4 text-[#2E9B62] shrink-0" />
          <span>
            {lang === "kn"
              ? "ಔಷಧಿ ಬಾಟಲಿಯ ಲೇಬಲ್ ಅನ್ನು ಚೌಕಟ್ಟಿನ ಒಳಗೆ ಇರಿಸಿ."
              : "Place the pesticide label inside the frame."}
          </span>
        </div>

        {/* Hidden Inputs */}
        <input
          ref={cameraInputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          capture="environment"
          onChange={handleFileChange}
          className="hidden"
        />
        <input
          ref={galleryInputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={handleFileChange}
          className="hidden"
        />

        {/* Viewfinder / Preview Frame with Corner Guides */}
        <div className="relative rounded-3xl overflow-hidden bg-[#10281D] min-h-[260px] flex items-center justify-center border-2 border-[#174D35]/20">
          {cameraOpen ? (
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className="w-full h-[270px] object-cover"
            />
          ) : previewUrl ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={previewUrl}
              alt="Captured pesticide label"
              className="w-full max-h-[270px] object-contain bg-stone-900"
            />
          ) : (
            <button
              onClick={startLiveCamera}
              className="flex flex-col items-center gap-2 text-emerald-100/90 p-6 text-center"
            >
              <div className="w-16 h-16 rounded-full bg-white/10 border border-white/20 flex items-center justify-center">
                <Camera className="w-8 h-8 text-[#6EE7B7]" />
              </div>
              <span className="text-sm font-bold text-white">
                {lang === "kn" ? "ಕ್ಯಾಮೆರಾ ಪ್ರಾರಂಭಿಸಲು ಒತ್ತಿ" : "Tap to Open Live Camera"}
              </span>
              <span className="text-xs text-emerald-200/80">
                {lang === "kn" ? "ಅಥವಾ ಗ್ಯಾಲರಿಯಿಂದ ಫೋಟೋ ಅಪ್ಲೋಡ್ ಮಾಡಿ" : "Or upload a bottle label image below"}
              </span>
            </button>
          )}

          {/* Viewfinder Corner Brackets */}
          <span className="pointer-events-none absolute top-4 left-4 w-7 h-7 border-t-4 border-l-4 border-white/85 rounded-tl-lg" />
          <span className="pointer-events-none absolute top-4 right-4 w-7 h-7 border-t-4 border-r-4 border-white/85 rounded-tr-lg" />
          <span className="pointer-events-none absolute bottom-4 left-4 w-7 h-7 border-b-4 border-l-4 border-white/85 rounded-bl-lg" />
          <span className="pointer-events-none absolute bottom-4 right-4 w-7 h-7 border-b-4 border-r-4 border-white/85 rounded-br-lg" />

          {/* Extraction Progress Overlay */}
          {loading && (
            <div className="absolute inset-0 bg-[#174D35]/88 backdrop-blur-xs flex flex-col items-center justify-center gap-3 text-white p-4 text-center">
              <Loader2 className="w-10 h-10 animate-spin text-[#6EE7B7]" />
              <div className="font-bold text-base">
                {lang === "kn" ? "AI ಲೇಬಲ್ ಓದುತ್ತಿದೆ..." : "Reading Bottle Label..."}
              </div>
              <div className="text-xs text-emerald-100">
                {lang === "kn"
                  ? "ಹೆಸರು, ಪ್ರಮಾಣ ಮತ್ತು ಸಕ್ರಿಯ ಘಟಕವನ್ನು ಗುರುತಿಸಲಾಗುತ್ತಿದೆ"
                  : "Extracting product name, formulation & active ingredients"}
              </div>
            </div>
          )}
        </div>

        {/* Camera Controls Bar: Gallery | Circular Capture | Flash */}
        <div className="flex items-center justify-around pt-1">
          <button
            onClick={() => galleryInputRef.current?.click()}
            disabled={loading}
            className="flex flex-col items-center gap-1 text-xs font-semibold text-stone-700 hover:text-[#174D35]"
          >
            <div className="w-12 h-12 rounded-2xl bg-[#F7F8F3] border border-stone-200 flex items-center justify-center">
              <ImagePlus className="w-5 h-5 text-[#174D35]" />
            </div>
            <span>{lang === "kn" ? "ಗ್ಯಾಲರಿ" : "Gallery"}</span>
          </button>

          <button
            onClick={() => {
              if (cameraOpen) snapAndScan();
              else if (previewUrl) void runScan();
              else void startLiveCamera();
            }}
            disabled={loading}
            className="w-16 h-16 rounded-full bg-[#174D35] hover:bg-[#113b28] border-4 border-[#2E9B62]/30 text-white shadow-lg flex items-center justify-center active:scale-95 transition-transform"
            aria-label="Capture or Extract"
          >
            <Camera className="w-7 h-7" />
          </button>

          <button
            onClick={toggleFlash}
            disabled={loading}
            className="flex flex-col items-center gap-1 text-xs font-semibold text-stone-700 hover:text-[#174D35]"
          >
            <div
              className={`w-12 h-12 rounded-2xl border flex items-center justify-center ${
                flashOn
                  ? "bg-amber-100 border-amber-300 text-amber-800"
                  : "bg-[#F7F8F3] border-stone-200 text-[#174D35]"
              }`}
            >
              {flashOn ? <Zap className="w-5 h-5" /> : <ZapOff className="w-5 h-5" />}
            </div>
            <span>{lang === "kn" ? "ಫ್ಲ್ಯಾಶ್" : "Flash"}</span>
          </button>
        </div>

        {/* Retake / Extract Actions */}
        {(previewUrl || cameraOpen) && (
          <div className="flex items-center justify-center gap-2 pt-1">
            <button
              onClick={handleRetake}
              disabled={loading}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-stone-100 hover:bg-stone-200 text-xs font-bold text-stone-800"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>{lang === "kn" ? "ಮತ್ತೆ ತೆಗೆಯಿರಿ" : "Retake"}</span>
            </button>
            {previewUrl && !loading && (
              <button
                onClick={() => runScan()}
                className="px-5 py-2 rounded-full bg-[#2E9B62] hover:bg-[#174D35] text-white text-xs font-bold shadow-xs"
              >
                {lang === "kn" ? "ಲೇಬಲ್ ಓದಿ →" : "Read Label →"}
              </button>
            )}
          </div>
        )}

        {/* Optional Raw Text Fallback */}
        <details className="text-xs text-stone-600 pt-1">
          <summary className="cursor-pointer font-semibold text-stone-500">
            {lang === "kn" ? "ಅಥವಾ ಬಾಟಲಿ ಪಠ್ಯವನ್ನು ಟೈಪ್ ಮಾಡಿ" : "Or paste raw label text manually"}
          </summary>
          <div className="mt-2 flex gap-2">
            <input
              type="text"
              value={ocrTextInput}
              onChange={(e) => setOcrTextInput(e.target.value)}
              placeholder="e.g. Coragen Chlorantraniliprole 18.5% SC"
              className="flex-1 rounded-xl border border-stone-300 px-3 py-2 text-xs"
            />
            <button
              onClick={() => runScan()}
              disabled={loading}
              className="px-3.5 py-2 rounded-xl bg-[#174D35] text-white font-bold text-xs"
            >
              Go
            </button>
          </div>
        </details>

        {errorMsg && (
          <div className="p-3 rounded-2xl bg-amber-50 border border-amber-300 text-xs text-amber-950 flex items-start gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-amber-700" />
            <span>{errorMsg}</span>
          </div>
        )}
      </div>

      {/* Clearly Labelled Demo Bottle Presets */}
      {demoMode && (
        <div className="bg-white rounded-3xl p-4 border border-stone-200/80 shadow-xs space-y-2.5">
          <div className="flex items-center gap-1.5 text-xs font-bold text-[#174D35]">
            <Sparkles className="w-4 h-4 text-[#2E9B62]" />
            <span>
              {lang === "kn"
                ? "ಡೆಮೊ ಬಾಟಲಿ ಪರೀಕ್ಷೆ (ಫೋಟೋ ಇಲ್ಲದಿದ್ದರೆ):"
                : "DEMO BOTTLE SAMPLES (1-Tap Test):"}
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {DEMO_SAMPLES.map((s) => (
              <button
                key={s.key}
                disabled={loading}
                onClick={() => runScan(s.key)}
                className="p-2.5 rounded-2xl bg-[#F7F8F3] hover:bg-emerald-50 border border-stone-200 text-left text-xs font-semibold text-[#18221D] flex items-center justify-between"
              >
                <span>{lang === "kn" ? s.labelKn : s.labelEn}</span>
                <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-amber-100 text-amber-900 font-bold">
                  DEMO
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
