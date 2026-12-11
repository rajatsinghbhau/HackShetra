"use client";

import React, { useEffect, useState } from "react";
import { AvatarState, LipSyncMode, VisemeCode } from "@/types/krishi";

interface KrishiAvatarProps {
  state: AvatarState;
  viseme?: VisemeCode;
  jawOpen?: number;
  lipSyncMode?: LipSyncMode;
  activeWord?: string | null;
  lang?: "kn" | "en";
}

const STATE_LABELS: Record<AvatarState, { kn: string; en: string; pillCls: string }> = {
  idle: {
    kn: "ಸಿದ್ಧವಾಗಿದೆ • ಸಹಾಯಕ್ಕೆ ಕೇಳಿ",
    en: "Ready • Tap mic to ask",
    pillCls: "bg-emerald-50 text-[#174D35] border-emerald-200",
  },
  listening: {
    kn: "ಕೇಳಿಸಿಕೊಳ್ಳುತ್ತಿದ್ದೇನೆ...",
    en: "Listening carefully...",
    pillCls: "bg-emerald-600 text-white border-emerald-700",
  },
  thinking: {
    kn: "ಪರಿಶೀಲಿಸುತ್ತಿದ್ದೇನೆ...",
    en: "Checking verified data...",
    pillCls: "bg-sky-50 text-sky-900 border-sky-200",
  },
  speaking: {
    kn: "ಮಾತನಾಡುತ್ತಿದ್ದೇನೆ",
    en: "Speaking",
    pillCls: "bg-[#174D35] text-white border-[#174D35]",
  },
  uncertain: {
    kn: "ಇನ್ನಷ್ಟು ಮಾಹಿತಿ / ಫೋಟೋ ಅಗತ್ಯವಿದೆ",
    en: "Needs clearer photo / verification",
    pillCls: "bg-amber-50 text-amber-950 border-amber-300",
  },
  error: {
    kn: "ಮತ್ತೊಮ್ಮೆ ಪ್ರಯತ್ನಿಸಿ",
    en: "Could not hear clearly — try again",
    pillCls: "bg-stone-100 text-stone-800 border-stone-300",
  },
};

export function KrishiAvatar({
  state,
  viseme = "REST",
  jawOpen = 0,
  lipSyncMode = "none",
  activeWord = null,
  lang = "kn",
}: KrishiAvatarProps) {
  const [blinking, setBlinking] = useState(false);

  // Natural non-robotic eye blink interval across calm/active states
  useEffect(() => {
    let alive = true;
    let blinkTimeout: number | null = null;
    const scheduleBlink = () => {
      const wait = 2600 + Math.random() * 2200;
      blinkTimeout = window.setTimeout(() => {
        if (!alive) return;
        setBlinking(true);
        window.setTimeout(() => {
          if (alive) setBlinking(false);
          if (alive) scheduleBlink();
        }, 145);
      }, wait);
    };
    scheduleBlink();
    return () => {
      alive = false;
      if (blinkTimeout !== null) window.clearTimeout(blinkTimeout);
    };
  }, []);

  // Only animate mouth during speaking state — strictly closed/smile otherwise
  const effectiveViseme: VisemeCode = state === "speaking" ? viseme : "REST";
  const openAmt = state === "speaking" ? Math.max(0, Math.min(1, jawOpen)) : 0;

  const headTilt =
    state === "listening"
      ? "rotate(4deg) translateY(-1px)"
      : state === "thinking"
      ? "rotate(-4deg) translateY(1px)"
      : state === "uncertain"
      ? "rotate(-2.5deg)"
      : state === "speaking"
      ? `translateY(${-(openAmt * 1.4).toFixed(1)}px) rotate(${(openAmt > 0.35 ? 1.2 : -0.6).toFixed(1)}deg)`
      : "rotate(0deg)";

  const pupilShiftX = state === "thinking" ? 2.4 : state === "uncertain" ? -1.5 : 0;
  const pupilShiftY = state === "thinking" ? -2.2 : 0;
  const browLift = state === "listening" ? -2.2 : state === "uncertain" ? -1.2 : state === "speaking" ? -openAmt * 1.6 : 0;

  const meta = STATE_LABELS[state];

  const renderMouth = () => {
    if (effectiveViseme === "MBP") {
      // Lips gently pressed closed for bilabial sounds (ಮ, ಬ, ಪ, m, b, p)
      return (
        <g>
          <path
            d="M116 141 Q130 143 144 141"
            fill="none"
            stroke="#5D2D24"
            strokeWidth="2.8"
            strokeLinecap="round"
          />
        </g>
      );
    }

    if (effectiveViseme === "OO") {
      const rx = 6.5 + openAmt * 2.5;
      const ry = 5 + openAmt * 3.5;
      return (
        <g>
          <ellipse cx="130" cy="143" rx={rx} ry={ry} fill="#6E2623" stroke="#9B4E42" strokeWidth="1.6" />
          <ellipse cx="130" cy="146.5" rx={rx * 0.6} ry={ry * 0.38} fill="#C6675F" />
        </g>
      );
    }

    if (effectiveViseme === "AA" || effectiveViseme === "EE" || effectiveViseme === "CON") {
      const halfW = effectiveViseme === "EE" ? 16 : effectiveViseme === "AA" ? 13.5 : 12;
      const drop =
        effectiveViseme === "AA"
          ? 7 + openAmt * 7
          : effectiveViseme === "EE"
          ? 4.5 + openAmt * 4.5
          : 3.5 + openAmt * 4;
      return (
        <g>
          <path
            d={`M${130 - halfW} 140 Q130 ${139} ${130 + halfW} 140 Q130 ${141 + drop * 1.45} ${130 - halfW} 140 Z`}
            fill="#692220"
            stroke="#9B4E42"
            strokeWidth="1.4"
          />
          {/* Subtle upper teeth row */}
          <path
            d={`M${130 - halfW * 0.68} 140 Q130 140.5 ${130 + halfW * 0.68} 140 L${130 + halfW * 0.56} ${140 + Math.min(3.5, drop * 0.36)} Q130 ${140 + Math.min(4, drop * 0.42)} ${130 - halfW * 0.56} ${140 + Math.min(3.5, drop * 0.36)} Z`}
            fill="#FAF7F0"
          />
          {/* Soft tongue curve */}
          {drop > 5 && (
            <ellipse
              cx="130"
              cy={140 + drop * 0.78}
              rx={halfW * 0.48}
              ry={Math.min(3.8, drop * 0.3)}
              fill="#C8685E"
            />
          )}
        </g>
      );
    }

    // REST — friendly warm smile (slightly softer in uncertain/error)
    const smileCurve = state === "uncertain" || state === "error" ? 142.5 : 146;
    return (
      <g>
        <path
          d={`M114 140 Q130 ${smileCurve} 146 140`}
          fill="none"
          stroke="#7A342B"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        {state === "idle" || state === "listening" ? (
          <path
            d="M119 140.5 Q130 143.5 141 140.5"
            fill="#FAF7F0"
            opacity="0.72"
          />
        ) : null}
      </g>
    );
  };

  return (
    <div className="flex flex-col items-center select-none">
      {/* Avatar Medallion Stage */}
      <div className="relative flex items-center justify-center">
        {/* Listening acoustic aura */}
        {state === "listening" && (
          <>
            <span className="absolute inset-0 rounded-full border-4 border-[#2E9B62]/45 animate-ping pointer-events-none" />
            <span className="absolute -inset-2 rounded-full border-2 border-[#2E9B62]/60 animate-pulse pointer-events-none" />
          </>
        )}

        {/* Thinking indicator bubble */}
        {state === "thinking" && (
          <div className="absolute -right-2 top-2 z-20 px-2.5 py-1.5 rounded-2xl bg-white border border-sky-200 shadow-md flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-[#2E9B62] animate-bounce" />
            <span className="w-1.5 h-1.5 rounded-full bg-[#2E9B62] animate-bounce [animation-delay:120ms]" />
            <span className="w-1.5 h-1.5 rounded-full bg-[#2E9B62] animate-bounce [animation-delay:240ms]" />
          </div>
        )}

        <div
          className={`relative w-44 h-44 sm:w-48 sm:h-48 rounded-full overflow-hidden border-4 shadow-md transition-colors duration-300 ${
            state === "listening"
              ? "border-[#2E9B62] ring-4 ring-emerald-200"
              : state === "speaking"
              ? "border-[#174D35] ring-4 ring-emerald-100"
              : state === "uncertain"
              ? "border-amber-400 ring-4 ring-amber-100"
              : "border-[#174D35]/80"
          }`}
        >
          <svg viewBox="0 0 260 260" className="w-full h-full" role="img" aria-label="KrishiKavach Male Farmer Assistant">
            <defs>
              {/* Fresh outdoor farm daylight backdrop matching reference */}
              <linearGradient id="kkSkyBg" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#CBE8F7" />
                <stop offset="56%" stopColor="#E6F4E8" />
                <stop offset="100%" stopColor="#86B95E" />
              </linearGradient>
              <linearGradient id="kkSkin" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#E9AF88" />
                <stop offset="75%" stopColor="#DC9A71" />
                <stop offset="100%" stopColor="#CE875E" />
              </linearGradient>
              <linearGradient id="kkHair" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stopColor="#2B211E" />
                <stop offset="55%" stopColor="#1B1513" />
                <stop offset="100%" stopColor="#120E0D" />
              </linearGradient>
              <linearGradient id="kkShirt" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#F6F1E5" />
                <stop offset="100%" stopColor="#E4DAC6" />
              </linearGradient>
              {/* Signature green & white checkered farmer scarf pattern */}
              <pattern id="kkScarfCheck" width="16" height="16" patternUnits="userSpaceOnUse">
                <rect width="16" height="16" fill="#F4F8F4" />
                <rect x="0" y="0" width="8" height="16" fill="#1F7A47" opacity="0.88" />
                <rect x="0" y="0" width="16" height="8" fill="#1F7A47" opacity="0.72" />
                <rect x="0" y="0" width="8" height="8" fill="#175D36" opacity="0.92" />
              </pattern>
            </defs>

            {/* Farm backdrop */}
            <rect width="260" height="260" fill="url(#kkSkyBg)" />
            <ellipse cx="45" cy="170" rx="75" ry="26" fill="#A6CE83" opacity="0.65" />
            <ellipse cx="215" cy="172" rx="85" ry="28" fill="#7EB458" opacity="0.75" />

            {/* Breathing torso group: cream collared shirt + green-white checkered scarf */}
            <g className="animate-[krishiBreath_3.6s_ease-in-out_infinite] origin-bottom">
              {/* Shoulders / Cream Shirt */}
              <path
                d="M44 260 C46 212 72 186 106 180 L154 180 C188 186 214 212 216 260 Z"
                fill="url(#kkShirt)"
                stroke="#CBBFA9"
                strokeWidth="1.5"
              />
              {/* Center shirt placket & wooden buttons */}
              <rect x="124" y="182" width="12" height="78" fill="#ECE4D2" stroke="#D3C7B0" strokeWidth="1" />
              <circle cx="130" cy="200" r="2.6" fill="#9E7E5D" />
              <circle cx="130" cy="222" r="2.6" fill="#9E7E5D" />
              <circle cx="130" cy="244" r="2.6" fill="#9E7E5D" />

              {/* Neck */}
              <path d="M113 156 L113 187 Q130 198 147 187 L147 156 Z" fill="#CF8A63" />
              {/* Shirt Collar */}
              <path d="M111 174 L128 193 L103 196 Z" fill="#FAF6EC" stroke="#CCC0A8" strokeWidth="1.2" />
              <path d="M149 174 L132 193 L157 196 Z" fill="#FAF6EC" stroke="#CCC0A8" strokeWidth="1.2" />

              {/* Green & white checked scarf draped across both shoulders */}
              <path
                d="M84 181 C92 174 106 172 114 177 C110 202 108 232 107 260 L75 260 C77 230 80 202 84 181 Z"
                fill="url(#kkScarfCheck)"
                stroke="#14532D"
                strokeWidth="1.3"
              />
              <path
                d="M176 181 C168 174 154 172 146 177 C150 202 152 232 153 260 L185 260 C183 230 180 202 176 181 Z"
                fill="url(#kkScarfCheck)"
                stroke="#14532D"
                strokeWidth="1.3"
              />
            </g>

            {/* Head Rig Group (Tilts & Nods smoothly across states) */}
            <g
              style={{
                transform: headTilt,
                transformOrigin: "130px 168px",
                transition: "transform 220ms cubic-bezier(0.22, 1, 0.36, 1)",
              }}
            >
              {/* Ears */}
              <ellipse cx="78" cy="112" rx="9" ry="15" fill="#D58E66" stroke="#BA744F" strokeWidth="1" />
              <ellipse cx="182" cy="112" rx="9" ry="15" fill="#D58E66" stroke="#BA744F" strokeWidth="1" />

              {/* Head & Jaw Contour */}
              <path
                d="M80 96 C80 56 102 44 130 44 C158 44 180 56 180 96 C180 138 158 164 130 165 C102 164 80 138 80 96 Z"
                fill="url(#kkSkin)"
              />
              {/* Soft warm cheek glow */}
              <ellipse cx="97" cy="122" rx="10" ry="6" fill="#DC8368" opacity="0.32" />
              <ellipse cx="163" cy="122" rx="10" ry="6" fill="#DC8368" opacity="0.32" />

              {/* Thick Wavy Dark Hair + Temple Sideburns */}
              <path
                d="M77 104 C74 78 78 52 98 37 C115 24 146 23 166 36 C185 49 186 76 182 104 C178 90 174 75 166 66 C152 57 136 62 122 57 C106 52 94 64 87 78 C83 86 80 96 77 104 Z"
                fill="url(#kkHair)"
              />
              <path
                d="M95 45 C115 31 142 32 158 43"
                fill="none"
                stroke="#3E2F29"
                strokeWidth="3.5"
                strokeLinecap="round"
                opacity="0.55"
              />

              {/* Expressive Eyebrows */}
              <g style={{ transform: `translateY(${browLift}px)`, transition: "transform 160ms ease-out" }}>
                <path
                  d={state === "uncertain" ? "M93 85 Q105 80 116 84" : "M93 84 Q105 77 117 82"}
                  fill="none"
                  stroke="#1C1411"
                  strokeWidth="4.4"
                  strokeLinecap="round"
                />
                <path
                  d={state === "thinking" ? "M143 81 Q155 75 167 82" : "M143 82 Q155 77 167 84"}
                  fill="none"
                  stroke="#1C1411"
                  strokeWidth="4.4"
                  strokeLinecap="round"
                />
              </g>

              {/* Friendly Warm Eyes with Natural Blink */}
              {blinking ? (
                <g>
                  <path d="M94 100 Q105 104 116 100" fill="none" stroke="#3D261D" strokeWidth="2.8" strokeLinecap="round" />
                  <path d="M144 100 Q155 104 166 100" fill="none" stroke="#3D261D" strokeWidth="2.8" strokeLinecap="round" />
                </g>
              ) : (
                <g>
                  {/* Left eye */}
                  <ellipse cx="105" cy="99" rx="11.5" ry="9.5" fill="#FFFFFF" />
                  <circle cx={105 + pupilShiftX} cy={99 + pupilShiftY} r="6.6" fill="#3B2316" />
                  <circle cx={105 + pupilShiftX} cy={99 + pupilShiftY} r="3.4" fill="#140B07" />
                  <circle cx={102.5 + pupilShiftX} cy={96 + pupilShiftY} r="2.2" fill="#FFFFFF" />
                  <path d="M93.5 98 Q105 88.5 116.5 98" fill="none" stroke="#241610" strokeWidth="2.2" strokeLinecap="round" />

                  {/* Right eye */}
                  <ellipse cx="155" cy="99" rx="11.5" ry="9.5" fill="#FFFFFF" />
                  <circle cx={155 + pupilShiftX} cy={99 + pupilShiftY} r="6.6" fill="#3B2316" />
                  <circle cx={155 + pupilShiftX} cy={99 + pupilShiftY} r="3.4" fill="#140B07" />
                  <circle cx={152.5 + pupilShiftX} cy={96 + pupilShiftY} r="2.2" fill="#FFFFFF" />
                  <path d="M143.5 98 Q155 88.5 166.5 98" fill="none" stroke="#241610" strokeWidth="2.2" strokeLinecap="round" />
                </g>
              )}

              {/* Friendly Rounded Nose */}
              <path
                d="M128 102 Q132 117 136 122 Q130 126 124 122"
                fill="#D48B62"
                stroke="#B8714D"
                strokeWidth="1.4"
                strokeLinecap="round"
              />

              {/* Mouth & Lip-Sync Jaw */}
              {renderMouth()}

              {/* Signature Thick Curved Moustache (lifts slightly when speaking) */}
              <path
                d="M107 134 C115 126 124 126 130 130 C136 126 145 126 153 134 C147 137 138 135 130 133 C122 135 113 137 107 134 Z"
                fill="#1E1613"
                style={{
                  transform: `translateY(${-(openAmt * 1.4).toFixed(1)}px)`,
                  transition: "transform 60ms linear",
                }}
              />
            </g>
          </svg>
        </div>
      </div>

      {/* Clear Listening / Speaking / State Badge */}
      <div className="mt-2.5 flex flex-col items-center gap-1">
        <span className={`px-3 py-1 rounded-full border text-xs font-bold ${meta.pillCls}`}>
          {lang === "kn" ? meta.kn : meta.en}
        </span>

        {state === "speaking" && (
          <div className="flex items-center gap-1.5 text-[10px] font-semibold text-stone-500">
            <span className="px-2 py-0.5 rounded-md bg-stone-100 border border-stone-200">
              {lipSyncMode === "word_timestamp_viseme"
                ? lang === "kn"
                  ? "ಪದ-ಸಮಯ ತುಟಿ ಚಲನೆ"
                  : "Word-Timestamp Viseme Sync"
                : lipSyncMode === "audio_amplitude_fallback"
                ? lang === "kn"
                  ? "ಧ್ವನಿ ತರಂಗ ಆಧಾರಿತ ಚಲನೆ"
                  : "Audio-Amplitude Sync"
                : lang === "kn"
                ? "ಅಂದಾಜು ತುಟಿ ಚಲನೆ (Fallback)"
                : "Estimated Speech Fallback"}
            </span>
            {activeWord && (
              <span className="px-2 py-0.5 rounded-md bg-emerald-50 text-[#174D35] border border-emerald-200 font-bold">
                {activeWord}
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
