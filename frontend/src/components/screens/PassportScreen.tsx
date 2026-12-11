"use client";

import React, { useEffect, useState } from "react";
import QRCode from "qrcode";
import { Check, QrCode, ShieldAlert } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { StepProgressBar } from "@/components/StepProgressBar";
import { apiFetch } from "@/lib/api";
import { SprayPassport } from "@/types/krishi";

export function PassportScreen() {
  const { lang, selectedPassportId, sprayRecords } = useApp();
  const [passport, setPassport] = useState<SprayPassport | null>(null);
  const [qrSvg, setQrSvg] = useState<string>("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const targetId = selectedPassportId || sprayRecords.find((r) => !r.pending_sync)?.id || null;

  useEffect(() => {
    if (!targetId) return;
    setErrorMsg(null);
    apiFetch<SprayPassport>(`/api/spray-passport/${targetId}`)
      .then(async (data) => {
        setPassport(data);
        const qrPayload = JSON.stringify({
          passport_id: data.passport_id,
          product: data.product,
          crop: data.crop,
          application_date: data.application_date,
          verified_phi_days: data.verified_phi_days,
          earliest_harvest_date: data.earliest_harvest_date,
          verification_status: data.verification_status,
          disclaimer: "Spray-history record, NOT a laboratory pesticide-residue certificate.",
        });
        const svg = await QRCode.toString(qrPayload, { type: "svg", margin: 1, width: 190 });
        setQrSvg(svg);
      })
      .catch((err) => setErrorMsg(err instanceof Error ? err.message : "Could not load passport"));
  }, [targetId]);

  return (
    <div className="space-y-4 animate-fade-up">
      <StepProgressBar
        activeStep={5}
        title={lang === "kn" ? "ಸಿಂಪಡಣೆ ಪಾಸ್‌ಪೋರ್ಟ್" : "QR Spray Passport"}
        backTo="history"
      />

      <div className="bg-white rounded-3xl p-5 border border-stone-200/80 shadow-xs space-y-4 text-center">
        <div className="w-14 h-14 mx-auto rounded-full bg-[#2E9B62] text-white flex items-center justify-center shadow-sm">
          <Check className="w-8 h-8 stroke-[3]" />
        </div>

        <div>
          <div className="inline-flex items-center gap-1 text-[11px] font-bold uppercase tracking-wider text-[#2E9B62]">
            <QrCode className="w-3.5 h-3.5" />
            <span>{passport?.passport_id || "Spray-History Record"}</span>
          </div>
          <h2 className="text-xl font-extrabold text-[#174D35] mt-0.5">
            {lang === "kn" ? "ಸಿಂಪಡಣೆ ಇತಿಹಾಸ ಪಾಸ್‌ಪೋರ್ಟ್" : "Spray-History Passport"}
          </h2>
          <p className="text-xs text-stone-500 mt-0.5">
            {lang === "kn"
              ? "ನಿಮ್ಮ ಸಿಂಪಡಣೆ ದಾಖಲೆಯ ಸಾರಾಂಶ"
              : "Read-only summary of your recorded spray application."}
          </p>
        </div>

        {errorMsg && (
          <div className="p-3 rounded-2xl bg-amber-50 border border-amber-300 text-xs text-amber-950">
            {errorMsg}
          </div>
        )}

        {passport && (
          <>
            {qrSvg && (
              <div
                className="mx-auto w-52 h-52 p-3 rounded-3xl bg-[#F7F8F3] border border-stone-200 flex items-center justify-center"
                dangerouslySetInnerHTML={{ __html: qrSvg }}
              />
            )}

            <div className="bg-[#F7F8F3] rounded-2xl p-4 border border-stone-200 text-xs sm:text-sm space-y-2 text-left">
              <div className="flex justify-between gap-2">
                <span className="text-stone-500">{lang === "kn" ? "ಬೆಳೆ:" : "Crop:"}</span>
                <span className="font-bold">{passport.crop}</span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-stone-500">{lang === "kn" ? "ಔಷಧಿ:" : "Product:"}</span>
                <span className="font-bold text-right">{passport.product}</span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-stone-500">{lang === "kn" ? "ಕೊನೆಯ ಸಿಂಪಡಣೆ:" : "Spray Date:"}</span>
                <span className="font-semibold">{passport.application_date}</span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-stone-500">{lang === "kn" ? "ಪರಿಶೀಲಿತ PHI:" : "Verified PHI:"}</span>
                <span className="font-semibold">
                  {passport.verified_phi_days !== null
                    ? `${passport.verified_phi_days} days`
                    : lang === "kn"
                    ? "ಪರಿಶೀಲನೆ ಬಾಕಿ"
                    : "Unverified / Missing"}
                </span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-stone-500">{lang === "kn" ? "ಮುಂಚಿತ ಕೊಯ್ಲು:" : "Earliest Harvest:"}</span>
                <span className="font-extrabold text-[#174D35]">
                  {passport.earliest_harvest_date || (lang === "kn" ? "ನೀಡಲಾಗಿಲ್ಲ" : "Withheld (PHI missing)")}
                </span>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-stone-500">{lang === "kn" ? "ಸ್ಥಿತಿ:" : "Status:"}</span>
                <span className="font-bold">{passport.verification_status}</span>
              </div>
            </div>

            <div className="p-3.5 rounded-2xl bg-amber-50 border border-amber-300 text-xs text-amber-950 flex items-start gap-2 text-left">
              <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5 text-amber-700" />
              <p className="font-bold">
                {lang === "kn" ? passport.disclaimer_kn : passport.disclaimer_en}
              </p>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
