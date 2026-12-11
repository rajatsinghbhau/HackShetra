import { OfflineBundle, SprayRecord, VerificationResult } from "@/types/krishi";

const BUNDLE_KEY = "krishikavach_offline_bundle_v1";
const PENDING_SPRAYS_KEY = "krishikavach_pending_sprays_v1";
const CACHED_SPRAYS_KEY = "krishikavach_cached_sprays_v1";

export function saveOfflineBundle(bundle: OfflineBundle): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(BUNDLE_KEY, JSON.stringify(bundle));
}

export function loadOfflineBundle(): OfflineBundle | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(BUNDLE_KEY);
    return raw ? (JSON.parse(raw) as OfflineBundle) : null;
  } catch {
    return null;
  }
}

export function isOfflineCacheFresh(bundle: OfflineBundle | null): boolean {
  if (!bundle?.synced_at) return false;
  const syncedMs = Date.parse(bundle.synced_at);
  if (Number.isNaN(syncedMs)) return false;
  const ageDays = (Date.now() - syncedMs) / (1000 * 60 * 60 * 24);
  return ageDays <= (bundle.max_cache_age_days || 30);
}

export function saveCachedSprayRecords(records: SprayRecord[]): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(CACHED_SPRAYS_KEY, JSON.stringify(records));
}

export function loadCachedSprayRecords(): SprayRecord[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = localStorage.getItem(CACHED_SPRAYS_KEY);
    return raw ? (JSON.parse(raw) as SprayRecord[]) : [];
  } catch {
    return [];
  }
}

export function queuePendingSprayRecord(record: SprayRecord): void {
  if (typeof window === "undefined") return;
  const existing = loadPendingSprayRecords();
  existing.push({ ...record, pending_sync: true });
  localStorage.setItem(PENDING_SPRAYS_KEY, JSON.stringify(existing));
}

export function loadPendingSprayRecords(): SprayRecord[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = localStorage.getItem(PENDING_SPRAYS_KEY);
    return raw ? (JSON.parse(raw) as SprayRecord[]) : [];
  } catch {
    return [];
  }
}

export function clearPendingSprayRecords(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(PENDING_SPRAYS_KEY);
}

/**
 * Deterministic offline verification using cached verified bundle.
 * Enforces the exact same rule: if cache freshness cannot be established, NEVER return GREEN!
 */
export function verifyUseOffline(
  bundle: OfflineBundle | null,
  params: {
    productId?: string | null;
    productName: string;
    formulation: string;
    crop: string;
    pest: string;
    farmerConfirmed: boolean;
  }
): VerificationResult {
  if (!params.farmerConfirmed) {
    return {
      decision: "YELLOW",
      decision_label_en: "CANNOT VERIFY — Product Confirmation Required",
      decision_label_kn: "ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಉತ್ಪನ್ನ ದೃಢೀಕರಣ ಅಗತ್ಯವಿದೆ",
      reason_en: "Farmer has not confirmed the exact product and formulation.",
      reason_kn: "ರೈತರು ಉತ್ಪನ್ನವನ್ನು ದೃಢೀಕರಿಸಿಲ್ಲ.",
      explanation_en: "Confirm the product before checking crop approval.",
      explanation_kn: "ಮೊದಲು ಔಷಧಿಯನ್ನು ದೃಢೀಕರಿಸಿ.",
      is_confirmed_prohibition: false,
      matched_product: null,
      matched_approved_use: null,
      supporting_source: null,
      source_date: null,
      database_verification_date: bundle?.synced_at || null,
      missing_information: ["farmer_product_confirmation"],
      is_demo_data: false,
    };
  }

  if (!bundle || !isOfflineCacheFresh(bundle)) {
    return {
      decision: "YELLOW",
      decision_label_en: "CANNOT VERIFY — Offline Cache Stale or Missing",
      decision_label_kn: "ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಆಫ್‌ಲೈನ್ ಮಾಹಿತಿ ಹಳೆಯದಾಗಿದೆ ಅಥವಾ ಲಭ್ಯವಿಲ್ಲ",
      reason_en: "Cannot establish that cached safety records are current while offline.",
      reason_kn: "ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿರುವ ದಾಖಲೆಗಳು ಇತ್ತೀಚಿನವಾಗಿವೆ ಎಂದು ಖಚಿತಪಡಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ.",
      explanation_en: "Connect to the internet to sync verified records before spraying.",
      explanation_kn: "ಇಂಟರ್ನೆಟ್ ಸಂಪರ್ಕಿಸಿ ಇತ್ತೀಚಿನ ಮಾಹಿತಿಯನ್ನು ಸಿಂಕ್ ಮಾಡಿ.",
      is_confirmed_prohibition: false,
      matched_product: null,
      matched_approved_use: null,
      supporting_source: null,
      source_date: null,
      database_verification_date: bundle?.synced_at || null,
      missing_information: ["fresh_offline_sync"],
      is_demo_data: false,
    };
  }

  const norm = (v: string) => v.trim().toLowerCase();
  const prod = bundle.products.find(
    (p) =>
      (params.productId && p.id === params.productId) ||
      norm(p.product_name) === norm(params.productName) ||
      p.brand_names.some((b) => norm(b) === norm(params.productName))
  );

  if (!prod) {
    return {
      decision: "YELLOW",
      decision_label_en: "CANNOT VERIFY — Not in Offline Cache",
      decision_label_kn: "ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಆಫ್‌ಲೈನ್ ಪಟ್ಟಿಯಲ್ಲಿಲ್ಲ",
      reason_en: "Product not found in offline cache. New-product verification requires online connection.",
      reason_kn: "ಈ ಔಷಧಿ ಆಫ್‌ಲೈನ್ ಪಟ್ಟಿಯಲ್ಲಿಲ್ಲ. ಹೊಸ ಔಷಧಿ ಪರಿಶೀಲನೆಗೆ ಇಂಟರ್ನೆಟ್ ಅಗತ್ಯ.",
      explanation_en: "Missing record is not a legal prohibition, but Green approval cannot be given offline.",
      explanation_kn: "ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲದ ಕಾರಣ ಹಸಿರು ಅನುಮೋದನೆ ನೀಡಲು ಸಾಧ್ಯವಿಲ್ಲ.",
      is_confirmed_prohibition: false,
      matched_product: null,
      matched_approved_use: null,
      supporting_source: null,
      source_date: null,
      database_verification_date: bundle.synced_at,
      missing_information: ["verified_product_record"],
      is_demo_data: false,
    };
  }

  if (norm(prod.formulation) !== norm(params.formulation)) {
    return {
      decision: "YELLOW",
      decision_label_en: "CANNOT VERIFY — Formulation Mismatch",
      decision_label_kn: "ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಔಷಧಿ ರೂಪ ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ",
      reason_en: `Entered formulation '${params.formulation}' does not match '${prod.formulation}'.`,
      reason_kn: `ನಮೂದಿಸಿದ '${params.formulation}' ದಾಖಲೆಯ '${prod.formulation}' ಜೊತೆ ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ.`,
      explanation_en: "Do not proceed until exact formulation matches.",
      explanation_kn: "ನಿಖರ ರೂಪ ಹೊಂದಿಕೆಯಾಗುವವರೆಗೆ ಸಿಂಪಡಿಸಬೇಡಿ.",
      is_confirmed_prohibition: false,
      matched_product: prod,
      matched_approved_use: null,
      supporting_source: null,
      source_date: null,
      database_verification_date: prod.verified_at,
      missing_information: ["matching_formulation"],
      is_demo_data: prod.is_demo,
    };
  }

  const use =
    bundle.approved_uses.find(
      (u) => u.product_id === prod.id && norm(u.crop) === norm(params.crop) && norm(u.pest) === norm(params.pest)
    ) ||
    bundle.approved_uses.find(
      (u) => u.product_id === prod.id && (norm(u.crop) === norm(params.crop) || norm(u.crop) === "*") && u.is_prohibited
    );
  const src = bundle.sources.find((s) => s.id === (use?.source_id || prod.source_id));
  const sourceRef = src
    ? {
        source_id: src.id,
        publisher: src.publisher,
        document_title: src.document_title,
        document_url: src.document_url,
        publication_date: src.publication_date,
        checked_at: src.checked_at,
        document_version: src.document_version,
      }
    : null;

  if (!use) {
    return {
      decision: "YELLOW",
      decision_label_en: "CANNOT VERIFY — Crop/Pest Not Found (Offline)",
      decision_label_kn: "ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಬೆಳೆ/ಕೀಟದ ದಾಖಲೆ ಇಲ್ಲ",
      reason_en: `No cached record for ${prod.product_name} on ${params.crop} (${params.pest}).`,
      reason_kn: `${params.crop} (${params.pest}) ಬೆಳೆಗೆ ದಾಖಲೆ ಲಭ್ಯವಿಲ್ಲ.`,
      explanation_en: "Check physical bottle leaflet or verify online.",
      explanation_kn: "ಬಾಟಲಿ ಚೀಟಿ ಪರಿಶೀಲಿಸಿ.",
      is_confirmed_prohibition: false,
      matched_product: prod,
      matched_approved_use: null,
      supporting_source: sourceRef,
      source_date: src?.publication_date || null,
      database_verification_date: prod.verified_at,
      missing_information: [`approved_use:${params.crop}:${params.pest}`],
      is_demo_data: prod.is_demo,
    };
  }

  if (use.is_prohibited) {
    return {
      decision: "RED",
      decision_label_en: "NOT SUPPORTED / PROHIBITED (Offline Cache)",
      decision_label_kn: "ಬಳಕೆಗೆ ಅನುಮತಿ ಇಲ್ಲ / ನಿಷೇಧಿತ",
      reason_en: use.prohibition_reason || "Prohibited use in cached verified records.",
      reason_kn: use.prohibition_reason_kn || "ನಿಷೇಧಿತ ಬಳಕೆ.",
      explanation_en: "Do NOT spray this pesticide for the selected crop and pest.",
      explanation_kn: "ಈ ಬೆಳೆಗೆ ಈ ಔಷಧಿಯನ್ನು ಸಿಂಪಡಿಸಬೇಡಿ.",
      is_confirmed_prohibition: true,
      matched_product: prod,
      matched_approved_use: use,
      supporting_source: sourceRef,
      source_date: src?.publication_date || null,
      database_verification_date: use.verified_at,
      missing_information: [],
      is_demo_data: prod.is_demo,
    };
  }

  if (use.phi_days === null || use.dosage_value === null) {
    return {
      decision: "YELLOW",
      decision_label_en: "CANNOT VERIFY — Missing PHI or Dosage",
      decision_label_kn: "ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಅಪೂರ್ಣ ಸುರಕ್ಷತಾ ಮಾಹಿತಿ",
      reason_en: "Cached record is missing Pre-Harvest Interval (PHI) or dosage.",
      reason_kn: "ಕಾಯುವ ಅವಧಿ (PHI) ಅಥವಾ ಪ್ರಮಾಣದ ಮಾಹಿತಿ ಅಪೂರ್ಣವಾಗಿದೆ.",
      explanation_en: "Green approval withheld until PHI is verified.",
      explanation_kn: "PHI ಖಚಿತವಾಗುವವರೆಗೆ ಹಸಿರು ಅನುಮೋದನೆ ನೀಡಲಾಗುವುದಿಲ್ಲ.",
      is_confirmed_prohibition: false,
      matched_product: prod,
      matched_approved_use: use,
      supporting_source: sourceRef,
      source_date: src?.publication_date || null,
      database_verification_date: use.verified_at,
      missing_information: ["pre_harvest_interval (PHI)"],
      is_demo_data: prod.is_demo,
    };
  }

  return {
    decision: "GREEN",
    decision_label_en: "VERIFIED SUPPORT (Offline Cached Record)",
    decision_label_kn: "ಪರಿಶೀಲಿತ ಅನುಮೋದನೆ (ಆಫ್‌ಲೈನ್ ದಾಖಲೆ)",
    reason_en: `Verified cached record: ${use.dosage_value} ${use.dosage_unit} (PHI ${use.phi_days} days).`,
    reason_kn: `ಪರಿಶೀಲಿತ ಮಾಹಿತಿ: ${use.dosage_value} ${use.dosage_unit} (PHI ${use.phi_days} ದಿನಗಳು).`,
    explanation_en: use.application_conditions,
    explanation_kn: use.application_conditions_kn,
    is_confirmed_prohibition: false,
    matched_product: prod,
    matched_approved_use: use,
    supporting_source: sourceRef,
    source_date: src?.publication_date || null,
    database_verification_date: use.verified_at,
    missing_information: [],
    is_demo_data: prod.is_demo,
  };
}
