export type Language = "kn" | "en";

export type ScreenId =
  | "home"
  | "crop-check"
  | "soil-check"
  | "scan"
  | "confirm"
  | "verify"
  | "dosage"
  | "protection"
  | "history"
  | "passport"
  | "library"
  | "settings";

export type VerificationDecision = "GREEN" | "RED" | "YELLOW";

export interface LabelExtraction {
  product_name: string | null;
  formulation: string | null;
  active_ingredients: string[];
  concentration: string | null;
  manufacturer: string | null;
  registration_information: string | null;
  batch_number: string | null;
  manufacturing_date: string | null;
  expiry_date: string | null;
  toxicity_band: string | null;
  dosage_instructions: string[];
  crop_information: string[];
  pest_information: string[];
  ppe_instructions: string[];
  first_aid_instructions: string[];
  pre_harvest_interval: number | null;
  qr_code_payload?: string | null;
  extraction_confidence: number;
}

export interface ScanResponse {
  scan_id: string;
  ocr_provider: string;
  ai_provider: string;
  is_demo_sample: boolean;
  extraction: LabelExtraction;
  rag_candidates: Array<{
    product_id: string;
    product_name: string;
    brand_names: string[];
    formulation: string;
    active_ingredients: string[];
    concentration: string;
    toxicity_band: string;
    record_status: string;
    verified_at: string;
    is_demo: boolean;
    source_title: string;
    source_checked_at: string;
    retrieval_score: number;
  }>;
  warnings: string[];
  warnings_kn: string[];
  uncertainty_blocked: boolean;
}

export interface SourceReference {
  source_id: string;
  publisher: string;
  document_title: string;
  document_url: string;
  publication_date: string;
  checked_at: string;
  document_version: string;
}

export interface VerificationResult {
  decision: VerificationDecision;
  decision_label_en: string;
  decision_label_kn: string;
  reason_en: string;
  reason_kn: string;
  explanation_en: string;
  explanation_kn: string;
  is_confirmed_prohibition: boolean;
  matched_product: Record<string, unknown> | null;
  matched_approved_use: {
    id: string;
    product_id: string;
    crop: string;
    crop_kn: string;
    pest: string;
    pest_kn: string;
    dosage_value: number | null;
    dosage_unit: string | null;
    water_volume_l_per_ha: number | null;
    treated_area_required: boolean;
    application_conditions: string;
    application_conditions_kn: string;
    phi_days: number | null;
    is_prohibited: boolean;
    prohibition_reason: string | null;
    prohibition_reason_kn: string | null;
    verified_at: string;
  } | null;
  supporting_source: SourceReference | null;
  source_date: string | null;
  database_verification_date: string | null;
  missing_information: string[];
  is_demo_data: boolean;
  ai_assist?: {
    enabled: boolean;
    ai_model: string;
    normalization?: {
      original_crop: string;
      original_pest: string;
      canonical_crop: string;
      canonical_pest: string;
      changed: boolean;
      used_llm: boolean;
    } | null;
    summary_en: string;
    summary_kn: string;
    unverified_ai_note?: boolean;
    used_llm_summary: boolean;
    latency_ms: number;
  } | null;
  active_ingredient_alert?: {
    triggered: boolean;
    active_ingredient: string;
    previous_product: string;
    previous_date: string;
    days_ago: number;
    is_demo_record: boolean;
    warning_en: string;
    warning_kn: string;
  } | null;
}

export interface DosageResult {
  allowed: boolean;
  error_code?: string | null;
  message_en: string;
  message_kn: string;
  verified_dosage_value?: number | null;
  verified_dosage_unit?: string | null;
  tank_capacity_l?: number | null;
  treated_area_ha?: number | null;
  calculation_formula?: string | null;
  final_quantity?: number | null;
  final_unit?: string | null;
  total_all_tanks_quantity?: number | null;
  source_reference?: SourceReference | null;
  smart_measure?: {
    calibrated_cap_available: boolean;
    calibrated_cap_ml: number | null;
    caps_per_tank: number | null;
    recommendation_en: string;
    recommendation_kn: string;
  } | null;
}

export interface SafetyInfo {
  product_id: string;
  product_name: string;
  formulation: string;
  is_demo: boolean;
  safety_available: boolean;
  toxicity_band: string;
  toxicity_label_en?: string;
  toxicity_label_kn?: string;
  label_warnings?: string[];
  label_warnings_kn?: string[];
  ppe?: string[];
  ppe_kn?: string[];
  precautions?: string[];
  precautions_kn?: string[];
  first_aid?: string[];
  first_aid_kn?: string[];
  message_en?: string;
  message_kn?: string;
  emergency_notice_en: string;
  emergency_notice_kn: string;
  verified_at?: string;
  source?: {
    publisher: string;
    document_title: string;
    publication_date: string;
    checked_at: string;
  };
}

export interface SprayRecord {
  id: string;
  farmer_alias: string;
  product_id: string | null;
  product_name: string;
  formulation: string;
  active_ingredient: string;
  crop: string;
  pest: string;
  application_date: string;
  quantity_value: number;
  quantity_unit: string;
  tank_capacity_l: number | null;
  phi_days: number | null;
  phi_source: string | null;
  verification_state: VerificationDecision;
  earliest_harvest_date: string | null;
  notes: string | null;
  is_demo: boolean;
  passport_token: string;
  created_at: string;
  pending_sync?: boolean;
}

export interface HarvestReminder {
  crop: string;
  is_demo: boolean;
  status: "CALCULATED" | "PHI_VERIFICATION_REQUIRED";
  definitive_harvest_date: string | null;
  controlling_spray_id?: string;
  controlling_product?: string;
  controlling_phi_days?: number;
  spray_count: number;
  records_requiring_verification: Array<{
    id: string;
    product_name: string;
    application_date: string;
  }>;
  message_en: string;
  message_kn: string;
  disclaimer_en: string;
}

export interface SprayPassport {
  passport_id: string;
  record_id: string;
  is_demo: boolean;
  product: string;
  active_ingredient: string;
  crop: string;
  pest: string;
  application_date: string;
  dosage_applied: string;
  verified_phi_days: number | null;
  phi_source: string | null;
  earliest_harvest_date: string | null;
  verification_status: VerificationDecision;
  disclaimer_en: string;
  disclaimer_kn: string;
  generated_at: string;
}

export interface OfflineBundle {
  synced_at: string;
  max_cache_age_days: number;
  sources: Array<{
    id: string;
    publisher: string;
    document_title: string;
    document_url: string;
    publication_date: string;
    checked_at: string;
    document_version: string;
  }>;
  products: Array<{
    id: string;
    product_name: string;
    brand_names: string[];
    formulation: string;
    active_ingredients: string[];
    concentration: string;
    calibrated_cap_ml: number | null;
    record_status: string;
    verified_at: string;
    source_id: string;
    is_demo: boolean;
  }>;
  approved_uses: Array<{
    id: string;
    product_id: string;
    crop: string;
    crop_kn: string;
    pest: string;
    pest_kn: string;
    dosage_value: number | null;
    dosage_unit: string | null;
    water_volume_l_per_ha: number | null;
    treated_area_required: boolean;
    application_conditions: string;
    application_conditions_kn: string;
    phi_days: number | null;
    is_prohibited: boolean;
    prohibition_reason: string | null;
    prohibition_reason_kn: string | null;
    source_id: string;
    verification_status: string;
    verified_at: string;
  }>;
  safety_information: Array<{
    product_id: string;
    toxicity_band: string;
    label_warnings: string[];
    label_warnings_kn: string[];
    ppe: string[];
    ppe_kn: string[];
    precautions: string[];
    precautions_kn: string[];
    first_aid: string[];
    first_aid_kn: string[];
    verified_at: string;
  }>;
}

export interface CropCandidate {
  disease_name: string;
  disease_name_kn: string;
  canonical_pest_match: string;
  target_category: string;
  likelihood_label: string;
  visual_cues_en: string;
  visual_cues_kn: string;
}

export interface CropDiagnosisResult {
  status: "CANDIDATES_FOUND" | "UNABLE_TO_IDENTIFY";
  provider: string;
  is_demo_sample: boolean;
  is_assistive_only: boolean;
  crop_guess: string | null;
  crop_guess_kn: string | null;
  affected_part_observed: string;
  candidates: CropCandidate[];
  confirmation_questions: Array<{
    id: string;
    question_en: string;
    question_kn: string;
  }>;
  uncertainty_reason_en: string | null;
  uncertainty_reason_kn: string | null;
  disclaimer_en: string;
  disclaimer_kn: string;
  selected_candidate_index?: number;
  farmer_confirmed_symptoms?: boolean;
}

export interface TraceabilityResult {
  overall_status: "MATCH" | "MISMATCH" | "UNVERIFIED";
  headline_en: string;
  headline_kn: string;
  summary_en: string;
  summary_kn: string;
  is_expired: boolean;
  claims_genuine_liquid: boolean;
  layers: Array<{
    name: string;
    status: string;
    details_en?: string;
    details_kn?: string;
    qr_detected?: boolean;
    parsed_qr?: {
      present: boolean;
      format: string | null;
      uid: string | null;
      gtin: string | null;
      batch: string | null;
      expiry: string | null;
      url: string | null;
    };
    is_demo_registry?: boolean;
  }>;
}

export type VisemeCode = "REST" | "MBP" | "AA" | "EE" | "OO" | "CON";

export type AvatarState =
  | "idle"
  | "listening"
  | "thinking"
  | "speaking"
  | "uncertain"
  | "error";

export type LipSyncMode =
  | "word_timestamp_viseme"
  | "audio_amplitude_fallback"
  | "estimated_speech_fallback"
  | "none";

export interface WordTiming {
  text: string;
  offset_ms: number;
  duration_ms: number;
  visemes: VisemeCode[];
}

export interface SpeechTelemetry {
  isSpeaking: boolean;
  viseme: VisemeCode;
  jawOpen: number;
  lipSyncMode: LipSyncMode;
  activeWord: string | null;
}
