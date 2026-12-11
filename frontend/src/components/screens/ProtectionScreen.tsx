"use client";

import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  BookOpenCheck,
  Check,
  ChevronDown,
  ChevronUp,
  ClipboardPlus,
  Eye,
  Hand,
  PhoneCall,
  Shield,
  Shirt,
  Volume2,
  Wind,
} from "lucide-react";
import { useApp } from "@/context/AppContext";
import { StepProgressBar } from "@/components/StepProgressBar";
import { apiFetch } from "@/lib/api";
import { SafetyInfo } from "@/types/krishi";

const BAND_COLORS: Record<string, string> = {
  Red: "bg-red-50 border-red-300 text-red-950",
  Yellow: "bg-amber-50 border-amber-300 text-amber-950",
  Blue: "bg-blue-50 border-blue-300 text-blue-950",
  Green: "bg-emerald-50 border-emerald-300 text-emerald-950",
  Unknown: "bg-stone-100 border-stone-300 text-stone-900",
};

function getPpeIcon(text: string) {
  const l = text.toLowerCase();
  if (l.includes("glove") || l.includes("ಕೈಗವಸು")) return Hand;
  if (l.includes("goggle") || l.includes("eye") || l.includes("face") || l.includes("ಕನ್ನಡಕ") || l.includes("ಕವಚ")) return Eye;
  if (l.includes("mask") || l.includes("respirator") || l.includes("ಮಾಸ್ಕ್") || l.includes("ಧೂಳು")) return Wind;
  return Shirt;
}

export function ProtectionScreen() {
  const {
    lang,
    confirmedProduct,
    verificationResult,
    setScreen,
    isOffline,
    offlineBundle,
    speakText,
  } = useApp();

  const [safety, setSafety] = useState<SafetyInfo | null>(null);
  const [loading, setLoading] = useState(false);
  const [showSource, setShowSource] = useState(false);

  const productId =
    confirmedProduct?.productId ||
    (verificationResult?.matched_product as { id?: string } | null)?.id ||
    null;

  useEffect(() => {
    if (!productId) {
      setSafety(null);
      return;
    }

    if (isOffline && offlineBundle) {
      const cached = offlineBundle.safety_information.find((s) => s.product_id === productId);
      const prod = offlineBundle.products.find((p) => p.id === productId);
      if (cached && prod) {
        setSafety({
          product_id: productId,
          product_name: prod.product_name,
          formulation: prod.formulation,
          is_demo: prod.is_demo,
          safety_available: true,
          toxicity_band: cached.toxicity_band,
          toxicity_label_en: `${cached.toxicity_band} Toxicity Band`,
          toxicity_label_kn: cached.toxicity_band,
          label_warnings: cached.label_warnings,
          label_warnings_kn: cached.label_warnings_kn,
          ppe: cached.ppe,
          ppe_kn: cached.ppe_kn,
          precautions: cached.precautions,
          precautions_kn: cached.precautions_kn,
          first_aid: cached.first_aid,
          first_aid_kn: cached.first_aid_kn,
          emergency_notice_en:
            "If exposure is suspected, seek urgent medical assistance immediately. Call 108 if needed.",
          emergency_notice_kn:
            "ವಿಷಬಾಧೆ ಶಂಕೆ ಇದ್ದರೆ ತಕ್ಷಣ ವೈದ್ಯಕೀಯ ಸಹಾಯ ಪಡೆಯಿರಿ (108 ಗೆ ಕರೆ ಮಾಡಿ).",
          verified_at: cached.verified_at,
        });
      }
      return;
    }

    setLoading(true);
    apiFetch<SafetyInfo>(`/api/safety/${productId}`)
      .then(setSafety)
      .catch(() => setSafety(null))
      .finally(() => setLoading(false));
  }, [productId, isOffline, offlineBundle]);

  const ppeItems = (lang === "kn" ? safety?.ppe_kn : safety?.ppe) || [];

  return (
    <div className="space-y-4 animate-fade-up">
      <StepProgressBar
        activeStep={4}
        title={lang === "kn" ? "ಸುರಕ್ಷತಾ ಕ್ರಮಗಳು" : "Safety Guidelines"}
        backTo="dosage"
        rightSlot={
          safety?.safety_available ? (
            <button
              onClick={() => speakText(`${ppeItems.join(". ")}`)}
              className="w-9 h-9 rounded-full bg-white border border-stone-200 flex items-center justify-center text-[#174D35]"
              aria-label="Listen to safety instructions"
            >
              <Volume2 className="w-4 h-4" />
            </button>
          ) : null
        }
      />

      <div className="bg-white rounded-3xl p-4 sm:p-5 border border-stone-200/80 shadow-xs space-y-4">
        {loading && (
          <div className="p-4 text-xs text-stone-500 text-center">
            {lang === "kn" ? "ಸುರಕ್ಷತಾ ಮಾಹಿತಿ ಲೋಡ್ ಆಗುತ್ತಿದೆ..." : "Loading product safety details..."}
          </div>
        )}

        {!productId && (
          <div className="p-4 rounded-2xl bg-amber-50 border border-amber-300 text-xs text-amber-950 space-y-2">
            <p>
              {lang === "kn"
                ? "ನಿರ್ದಿಷ್ಟ ಉತ್ಪನ್ನ ಆಯ್ಕೆಯಾಗಿಲ್ಲ. ಬಾಟಲಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ ಅಥವಾ ಪರಿಶೀಲಿತ ಪಟ್ಟಿಯಿಂದ ಆಯ್ಕೆಮಾಡಿ."
                : "No verified product selected yet. Scan a bottle or pick from Library to view verified PPE."}
            </p>
            <button
              onClick={() => setScreen("library")}
              className="px-4 py-2 rounded-xl bg-[#174D35] text-white font-bold"
            >
              {lang === "kn" ? "ಪಟ್ಟಿ ತೆರೆಯಿರಿ" : "Open Verified Library"}
            </button>
          </div>
        )}

        {safety && !safety.safety_available && (
          <div className="p-4 rounded-2xl bg-amber-50 border border-amber-300 text-xs sm:text-sm text-amber-950">
            {lang === "kn" ? safety.message_kn : safety.message_en}
          </div>
        )}

        {safety && safety.safety_available && (
          <>
            {/* Toxicity Band Banner */}
            <div
              className={`p-3.5 rounded-2xl border flex items-center gap-3 ${
                BAND_COLORS[safety.toxicity_band] || BAND_COLORS.Unknown
              }`}
            >
              <AlertTriangle className="w-6 h-6 shrink-0" />
              <div>
                <div className="font-extrabold text-sm">
                  {lang === "kn" ? safety.toxicity_label_kn : safety.toxicity_label_en}
                </div>
                <div className="text-xs opacity-85">
                  {((lang === "kn" ? safety.label_warnings_kn : safety.label_warnings) || [])[0] || safety.product_name}
                </div>
              </div>
            </div>

            {/* Required PPE Icon Grid */}
            <div className="space-y-2">
              <h2 className="text-sm font-extrabold text-[#174D35]">
                {lang === "kn" ? "ಅಗತ್ಯ ಸುರಕ್ಷತಾ ಕವಚ (Required PPE)" : "Required PPE"}
              </h2>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                {ppeItems.map((item, idx) => {
                  const Icon = getPpeIcon(item);
                  return (
                    <div
                      key={idx}
                      className="p-2.5 rounded-2xl bg-[#F7F8F3] border border-stone-200 flex flex-col items-center text-center gap-1.5"
                    >
                      <div className="w-10 h-10 rounded-full bg-white border border-stone-200 flex items-center justify-center text-[#174D35]">
                        <Icon className="w-5 h-5 text-[#2E9B62]" />
                      </div>
                      <span className="text-[11px] font-semibold text-[#18221D] leading-tight">
                        {item}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Precautions */}
            <div className="space-y-1.5">
              <h2 className="text-sm font-extrabold text-[#174D35]">
                {lang === "kn" ? "ಮುನ್ನೆಚ್ಚರಿಕೆಗಳು" : "Precautions"}
              </h2>
              <ul className="space-y-1.5 text-xs sm:text-sm text-stone-800">
                {((lang === "kn" ? safety.precautions_kn : safety.precautions) || []).map((p, i) => (
                  <li key={i} className="flex items-start gap-2">
                    <Check className="w-4 h-4 text-[#2E9B62] shrink-0 mt-0.5" />
                    <span>{p}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* First Aid (if exposed) */}
            <div className="p-3.5 rounded-2xl bg-red-50 border border-red-200 space-y-2">
              <div className="flex items-center gap-2 font-extrabold text-xs sm:text-sm text-red-900">
                <PhoneCall className="w-4 h-4 text-red-600 shrink-0" />
                <span>
                  {lang === "kn"
                    ? "ಪ್ರಥಮ ಚಿಕಿತ್ಸೆ (ವಿಷದ ಸಂಪರ್ಕವಾದರೆ)"
                    : "First Aid (if exposed)"}
                </span>
              </div>
              <p className="text-xs font-bold text-red-800">
                {lang === "kn" ? safety.emergency_notice_kn : safety.emergency_notice_en}
              </p>
              <ul className="list-disc pl-4 space-y-1 text-xs text-red-950">
                {((lang === "kn" ? safety.first_aid_kn : safety.first_aid) || []).map((f, i) => (
                  <li key={i}>{f}</li>
                ))}
              </ul>
            </div>

            {/* Expandable View Evidence */}
            {safety.source && (
              <div className="rounded-2xl border border-stone-200 bg-[#F7F8F3]">
                <button
                  type="button"
                  onClick={() => setShowSource((v) => !v)}
                  className="w-full px-3.5 py-2.5 flex items-center justify-between text-xs font-bold text-[#174D35]"
                >
                  <span className="inline-flex items-center gap-1.5">
                    <BookOpenCheck className="w-4 h-4 text-[#2E9B62]" />
                    <span>{lang === "kn" ? "ಮೂಲ ದಾಖಲೆ ನೋಡಿ" : "View evidence"}</span>
                  </span>
                  {showSource ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                </button>
                {showSource && (
                  <div className="px-3.5 pb-3 text-xs text-stone-600">
                    {safety.source.publisher} — {safety.source.document_title} (Verified {safety.source.checked_at})
                  </div>
                )}
              </div>
            )}

            <button
              onClick={() => setScreen("history")}
              className="w-full py-3.5 px-4 rounded-2xl bg-[#174D35] hover:bg-[#113b28] text-white font-bold text-sm sm:text-base flex items-center justify-center gap-2 shadow-sm"
            >
              <ClipboardPlus className="w-5 h-5 text-[#6EE7B7]" />
              <span>{lang === "kn" ? "ಮುಂದೆ: ಸಿಂಪಡಣೆ ದಾಖಲಿಸಿ →" : "Next: Record Spray →"}</span>
            </button>
          </>
        )}
      </div>
    </div>
  );
}
