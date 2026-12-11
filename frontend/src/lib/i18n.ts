import { Language } from "@/types/krishi";

export const UI_TEXT = {
  appName: { kn: "ಕೃಷಿಕವಚ", en: "KrishiKavach" },
  tagline: {
    kn: "ಬಾಟಲಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ • ಬಳಕೆ ಪರಿಶೀಲಿಸಿ • ಅಳತೆ ಮಾಡಿ • ಸುರಕ್ಷತೆ ಪಡೆಯಿರಿ • ದಾಖಲಿಸಿ",
    en: "Scan • Verify • Measure • Protect • Record",
  },
  corePrinciple: {
    kn: "AI ಓದುತ್ತದೆ. ಪರಿಶೀಲಿತ ದಾಖಲೆ ಸಾಕ್ಷ್ಯ ನೀಡುತ್ತದೆ. ನಿಯಮಗಳು ಲೆಕ್ಕಹಾಕುತ್ತವೆ. ಅನಿಶ್ಚಿತತೆ ಅನುಮೋದನೆಯನ್ನು ತಡೆಯುತ್ತದೆ.",
    en: "AI reads. Verified data provides evidence. Rules calculate. Uncertainty stops approval.",
  },
  homeGreeting: {
    kn: "ನಮಸ್ಕಾರ! ಇಂದು ನಿಮ್ಮ ಬೆಳೆಗೆ ಏನು ಸಹಾಯ ಬೇಕು?",
    en: "Hello! How can we help your crop today?",
  },
  scanCardTitle: {
    kn: "ಔಷಧಿ ಬಾಟಲಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ",
    en: "Scan pesticide bottle",
  },
  scanCardSub: {
    kn: "ಈ ಔಷಧಿಯನ್ನು ನಿಮ್ಮ ಬೆಳೆಗೆ ಬಳಸಬಹುದೇ ಎಂದು ಪರಿಶೀಲಿಸೋಣ.",
    en: "Let's check whether this pesticide is supported for your crop.",
  },
  checkPrevSpray: { kn: "ಹಿಂದಿನ ಸಿಂಪಡಣೆ ನೋಡಿ", en: "Check previous spray" },
  viewHarvestReminder: { kn: "ಕೊಯ್ಲು ಜ್ಞಾಪನೆ ನೋಡಿ", en: "View harvest reminder" },
  mySprayRecords: { kn: "ನನ್ನ ಸಿಂಪಡಣೆ ದಾಖಲೆಗಳು", en: "My spray records" },
  verifiedLibrary: { kn: "ಪರಿಶೀಲಿತ ಔಷಧಿ ಪಟ್ಟಿ", en: "Verified product library" },
  navHome: { kn: "ಮುಖಪುಟ", en: "Home" },
  navScan: { kn: "ಸ್ಕ್ಯಾನ್", en: "Scan" },
  navRecords: { kn: "ದಾಖಲೆ", en: "Records" },
  navProfile: { kn: "ಸೆಟ್ಟಿಂಗ್ಸ್", en: "Profile" },
  speakNow: { kn: "ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡಿ", en: "Speak in Kannada / English" },
  listening: { kn: "ಕೇಳಿಸಿಕೊಳ್ಳುತ್ತಿದೆ...", en: "Listening..." },
  demoBadge: { kn: "ಡೆಮೊ ಮಾಹಿತಿ (DEMO)", en: "DEMO DATA" },
  offlineBadge: { kn: "ಆಫ್‌ಲೈನ್ ಮೋಡ್", en: "OFFLINE MODE" },
  onlineBadge: { kn: "ಆನ್‌ಲೈನ್", en: "ONLINE" },
} as const;

export function t(key: keyof typeof UI_TEXT, lang: Language): string {
  return UI_TEXT[key][lang];
}

export const COMMON_CROPS = [
  { en: "Tomato", kn: "ಟೊಮೆಟೊ" },
  { en: "Paddy", kn: "ಭತ್ತ" },
  { en: "Cotton", kn: "ಹತ್ತಿ" },
  { en: "Potato", kn: "ಆಲೂಗಡ್ಡೆ" },
  { en: "Banana", kn: "ಬಾಳೆ" },
  { en: "Chilli", kn: "ಮೆಣಸಿನಕಾಯಿ" },
  { en: "Cucumber", kn: "ಸೌತೆಕಾಯಿ" },
  { en: "Peach", kn: "ಪೀಚ್" },
];

export const COMMON_PESTS = [
  { en: "Fruit Borer", kn: "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು" },
  { en: "Stem Borer", kn: "ಕಾಂಡ ಕೊರೆಯುವ ಹುಳು" },
  { en: "Aphids and Jassids", kn: "ಹೇನು ಮತ್ತು ಜಿಗಿಹುಳು" },
  { en: "Brown Planthopper (Flowering Stage)", kn: "ಕಂದು ಜಿಗಿಹುಳು (ಹೂವು ಬಿಡುವ ಹಂತ)" },
  { en: "Early Blight", kn: "ಆರಂಭಿಕ ಅಂಗಮಾರಿ ರೋಗ" },
  { en: "Late Blight", kn: "ತಡವಾದ ಅಂಗಮಾರಿ ರೋಗ" },
  { en: "Cercospora Leaf Spot", kn: "ಸರ್ಕೋಸ್ಪೋರಾ ಎಲೆ ಚುಕ್ಕೆ ರೋಗ" },
  { en: "Downy Mildew", kn: "ಬೂಜು ತುಪ್ಪಟ ರೋಗ (ಡೌನಿ ಮಿಲ್ಡ್ಯೂ)" },
  { en: "Black Sigatoka", kn: "ಕಪ್ಪು ಸಿಗಟೋಕಾ ಎಲೆ ಚುಕ್ಕೆ" },
  { en: "Peach Leaf Curl", kn: "ಪೀಚ್ ಎಲೆ ಸುರುಳಿ ರೋಗ" },
  { en: "Septoria leaf spot", kn: "ಸೆಪ್ಟೋರಿಯಾ ಎಲೆ ಚುಕ್ಕೆ" },
];

const EXTRA_CROP_KN: Record<string, string> = {
  mango: "ಮಾವು",
  grapes: "ದ್ರಾಕ್ಷಿ",
  apple: "ಸೇಬು",
  brinjal: "ಬದನೆಕಾಯಿ",
  okra: "ಬೆಂಡೆಕಾಯಿ",
  onion: "ಈರುಳ್ಳಿ",
  cabbage: "ಎಲೆಕೋಸು",
  maize: "ಮೆಕ್ಕೆಜೋಳ",
  wheat: "ಗೋಧಿ",
  sugarcane: "ಕಬ್ಬು",
  groundnut: "ಶೇಂಗಾ",
  "red gram": "ತೊಗರಿ",
  soybean: "ಸೋಯಾಬೀನ್",
  citrus: "ನಿಂಬೆ / ಕಿತ್ತಳೆ",
  coffee: "ಕಾಫಿ",
  rose: "ಗುಲಾಬಿ",
  maple: "ಮೇಪಲ್ ಸಸ್ಯ",
};

const EXTRA_PEST_KN: Record<string, string> = {
  whitefly: "ಬಿಳಿ ನೊಣ",
  thrips: "ನುಸಿ / ಥ್ರಿಪ್ಸ್",
  anthracnose: "ಆಂಥ್ರಾಕ್ನೋಸ್ ಕಪ್ಪು ಚುಕ್ಕೆ",
  "powdery mildew": "ಬೂದಿ ರೋಗ",
  "leaf rust": "ಎಲೆ ತುಕ್ಕು ರೋಗ",
  "leaf blast": "ಭತ್ತದ ಬೆಂಕಿ ರೋಗ",
  "brown spot": "ಕಂದು ಚುಕ್ಕೆ ರೋಗ",
  "tikka leaf spot": "ಟಿಕ್ಕಾ ಎಲೆ ಚುಕ್ಕೆ ರೋಗ",
  "purple blotch": "ನೇರಳೆ ಚುಕ್ಕೆ ರೋಗ",
  "apple scab": "ಸೇಬು ಸ್ಕ್ಯಾಬ್ ರೋಗ",
  "citrus canker": "ನಿಂಬೆ ಕ್ಯಾಂಕರ್ ರೋಗ",
  "black spot": "ಕಪ್ಪು ಚುಕ್ಕೆ ರೋಗ",
  "target spot": "ಟಾರ್ಗೆಟ್ ಎಲೆ ಚುಕ್ಕೆ",
  "brown planthopper": "ಕಂದು ಜಿಗಿಹುಳು",
  "yellow sigatoka": "ಹಳದಿ ಸಿಗಟೋಕಾ ಎಲೆ ಚುಕ್ಕೆ",
};

export function localizeCrop(crop: string, lang: Language): string {
  if (lang !== "kn" || !crop) return crop;
  const hit = COMMON_CROPS.find((c) => c.en.toLowerCase() === crop.trim().toLowerCase());
  if (hit) return `${hit.kn} (${hit.en})`;
  const kn = EXTRA_CROP_KN[crop.trim().toLowerCase()];
  return kn ? `${kn} (${crop})` : crop;
}

export function localizePest(pest: string, lang: Language): string {
  if (lang !== "kn" || !pest) return pest;
  const hit = COMMON_PESTS.find((p) => p.en.toLowerCase() === pest.trim().toLowerCase());
  if (hit) return `${hit.kn} (${hit.en})`;
  const kn = EXTRA_PEST_KN[pest.trim().toLowerCase()];
  return kn ? `${kn} (${pest})` : pest;
}
