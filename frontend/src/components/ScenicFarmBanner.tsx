"use client";

import React from "react";

interface ScenicFarmBannerProps {
  compact?: boolean;
  children?: React.ReactNode;
}

export function ScenicFarmBanner({ compact = false, children }: ScenicFarmBannerProps) {
  return (
    <div
      className={`relative overflow-hidden ${
        compact ? "rounded-b-[24px]" : "rounded-b-[28px]"
      } bg-gradient-to-b from-[#1D6CE8] via-[#2E7CF6] to-[#5AA3FA] text-white shadow-sm`}
    >
      {/* Clean Foreground Content Band — strictly above any farm artwork */}
      <div className={`relative z-10 px-4 ${compact ? "pt-3.5 pb-3.5" : "pt-4 pb-3"}`}>
        {children}
      </div>

      {/* Dedicated Farm Landscape Illustration Band (never overlaps foreground text) */}
      {!compact && (
        <div className="relative w-full h-24 leading-none select-none pointer-events-none" aria-hidden="true">
          <svg
            viewBox="0 0 400 100"
            preserveAspectRatio="xMidYMax slice"
            className="w-full h-full block"
          >
            <defs>
              <linearGradient id="agroSkyBand" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#5AA3FA" />
                <stop offset="100%" stopColor="#CBE7FF" />
              </linearGradient>
              <linearGradient id="agroHillBack" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#5AA95B" />
                <stop offset="100%" stopColor="#3E8845" />
              </linearGradient>
              <linearGradient id="agroFieldFront" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stopColor="#94CF58" />
                <stop offset="55%" stopColor="#6BB847" />
                <stop offset="100%" stopColor="#43933A" />
              </linearGradient>
            </defs>

            <rect width="400" height="100" fill="url(#agroSkyBand)" />

            {/* Soft sun & crisp clouds */}
            <circle cx="334" cy="24" r="15" fill="#FFF7D6" opacity="0.7" />
            <path d="M52 24 Q62 14 78 19 Q90 10 104 19 Q114 21 110 30 L52 30 Z" fill="#FFFFFF" opacity="0.55" />
            <path d="M220 20 Q230 12 245 17 Q256 10 268 20 L220 20 Z" fill="#FFFFFF" opacity="0.45" />

            {/* Rolling green hills */}
            <path d="M0 54 Q85 26 175 48 Q265 24 350 44 Q380 38 400 46 L400 100 L0 100 Z" fill="url(#agroHillBack)" />

            {/* Foreground agricultural fields */}
            <path d="M0 68 Q120 48 230 66 Q320 54 400 66 L400 100 L0 100 Z" fill="url(#agroFieldFront)" />
            <path d="M0 84 Q145 72 295 90 L400 84 L400 100 L0 100 Z" fill="#4D9E3F" opacity="0.55" />

            {/* Barn & horizon windmill */}
            <g transform="translate(36, 36)">
              <polygon points="0,16 15,3 30,16" fill="#B93829" />
              <rect x="3" y="16" width="24" height="15" fill="#D9533F" />
              <rect x="11" y="21" width="8" height="10" fill="#F6EFE2" />
            </g>
            <g stroke="#E5F4FF" strokeWidth="1.2" opacity="0.85">
              <line x1="94" y1="26" x2="94" y2="46" />
              <line x1="94" y1="26" x2="88" y2="21" />
              <line x1="94" y1="26" x2="101" y2="23" />
              <line x1="94" y1="26" x2="92" y2="33" />
            </g>
            <circle cx="352" cy="54" r="10" fill="#2E7D32" opacity="0.88" />
            <circle cx="368" cy="58" r="8" fill="#388E3C" opacity="0.88" />
          </svg>
        </div>
      )}
    </div>
  );
}
