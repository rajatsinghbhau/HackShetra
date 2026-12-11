"""Pydantic schemas for KrishiKavach API, OCR extraction, verification, dosage, and spray records."""

from __future__ import annotations

from enum import Enum
from typing import Literal, Optional
from pydantic import BaseModel, Field


class VerificationDecision(str, Enum):
    GREEN = "GREEN"
    RED = "RED"
    YELLOW = "YELLOW"


class DosageUnit(str, Enum):
    ML_PER_LITRE = "ml/L"
    G_PER_LITRE = "g/L"
    ML_PER_TANK = "ml/tank"
    G_PER_TANK = "g/tank"
    ML_PER_HECTARE = "ml/ha"
    G_PER_HECTARE = "g/ha"


class ToxicityBand(str, Enum):
    RED = "Red"
    YELLOW = "Yellow"
    BLUE = "Blue"
    GREEN = "Green"
    UNKNOWN = "Unknown"


class LabelExtractionSchema(BaseModel):
    """Strict JSON schema for AI/OCR label extraction. Missing values stay null/empty."""

    product_name: Optional[str] = None
    formulation: Optional[str] = None
    active_ingredients: list[str] = Field(default_factory=list)
    concentration: Optional[str] = None
    manufacturer: Optional[str] = None
    registration_information: Optional[str] = None
    batch_number: Optional[str] = None
    manufacturing_date: Optional[str] = None
    expiry_date: Optional[str] = None
    toxicity_band: Optional[str] = None
    dosage_instructions: list[str] = Field(default_factory=list)
    crop_information: list[str] = Field(default_factory=list)
    pest_information: list[str] = Field(default_factory=list)
    ppe_instructions: list[str] = Field(default_factory=list)
    first_aid_instructions: list[str] = Field(default_factory=list)
    pre_harvest_interval: Optional[int] = None
    qr_code_payload: Optional[str] = None
    extraction_confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class ScanResponse(BaseModel):
    scan_id: str
    ocr_provider: str
    ai_provider: str
    is_demo_sample: bool = False
    extraction: LabelExtractionSchema
    rag_candidates: list[dict] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    warnings_kn: list[str] = Field(default_factory=list)
    uncertainty_blocked: bool = False


class ConfirmProductRequest(BaseModel):
    scan_id: Optional[str] = None
    product_id: Optional[str] = None
    product_name: str = Field(..., min_length=1, max_length=200)
    formulation: str = Field(..., min_length=1, max_length=100)
    active_ingredients: list[str] = Field(default_factory=list)
    concentration: Optional[str] = None
    farmer_confirmed: bool = False


class ConfirmProductResponse(BaseModel):
    confirmed: bool
    matched_product_id: Optional[str] = None
    match_status: Literal["EXACT_MATCH", "FORMULATION_MISMATCH", "NOT_FOUND", "UNCONFIRMED"]
    decision_hint: VerificationDecision
    message_en: str
    message_kn: str
    product: Optional[dict] = None


class VerifyUseRequest(BaseModel):
    product_id: Optional[str] = None
    product_name: str = Field(..., min_length=1, max_length=200)
    formulation: str = Field(..., min_length=1, max_length=100)
    active_ingredient: Optional[str] = None
    concentration: Optional[str] = None
    crop: str = Field(..., min_length=1, max_length=120)
    pest: str = Field(..., min_length=1, max_length=120)
    farmer_confirmed_product: bool = True
    is_offline_cache: bool = False
    cache_synced_at: Optional[str] = None
    use_ai_assist: bool = False


class AIQuickVerifyRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=400)
    language: Literal["kn", "en"] = "en"


class SourceReference(BaseModel):
    source_id: str
    publisher: str
    document_title: str
    document_url: str
    publication_date: str
    checked_at: str
    document_version: str


class VerificationResult(BaseModel):
    decision: VerificationDecision
    decision_label_en: str
    decision_label_kn: str
    reason_en: str
    reason_kn: str
    explanation_en: str
    explanation_kn: str
    is_confirmed_prohibition: bool = False
    matched_product: Optional[dict] = None
    matched_approved_use: Optional[dict] = None
    supporting_source: Optional[SourceReference] = None
    source_date: Optional[str] = None
    database_verification_date: Optional[str] = None
    missing_information: list[str] = Field(default_factory=list)
    is_demo_data: bool = False
    ai_assist: Optional[dict] = None
    active_ingredient_alert: Optional[dict] = None


class CalculateDoseRequest(BaseModel):
    product_id: str
    approved_use_id: str
    verification_decision: VerificationDecision
    formulation_confirmed: bool
    tank_capacity_l: Optional[float] = Field(default=None, gt=0, le=2000)
    tank_count: int = Field(default=1, ge=1, le=500)
    treated_area_ha: Optional[float] = Field(default=None, gt=0, le=1000)
    water_volume_l_per_ha: Optional[float] = Field(default=None, gt=0, le=5000)
    use_calibrated_cap: bool = False


class DosageCalculationResult(BaseModel):
    allowed: bool
    error_code: Optional[str] = None
    message_en: str
    message_kn: str
    verified_dosage_value: Optional[float] = None
    verified_dosage_unit: Optional[str] = None
    tank_capacity_l: Optional[float] = None
    treated_area_ha: Optional[float] = None
    calculation_formula: Optional[str] = None
    final_quantity: Optional[float] = None
    final_unit: Optional[str] = None
    total_all_tanks_quantity: Optional[float] = None
    source_reference: Optional[SourceReference] = None
    smart_measure: Optional[dict] = None


class SprayRecordCreateRequest(BaseModel):
    product_id: Optional[str] = None
    product_name: str = Field(..., min_length=1, max_length=200)
    formulation: str = Field(..., min_length=1, max_length=100)
    active_ingredient: str = Field(..., min_length=1, max_length=200)
    crop: str = Field(..., min_length=1, max_length=120)
    pest: str = Field(..., min_length=1, max_length=120)
    application_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    quantity_value: float = Field(..., gt=0, le=100000)
    quantity_unit: str = Field(..., min_length=1, max_length=30)
    tank_capacity_l: Optional[float] = Field(default=None, gt=0, le=2000)
    phi_days: Optional[int] = Field(default=None, ge=0, le=365)
    phi_source: Optional[str] = None
    verification_state: VerificationDecision = VerificationDecision.YELLOW
    farmer_alias: str = Field(default="Farmer Field Plot", max_length=80)
    notes: Optional[str] = Field(default=None, max_length=500)
    is_demo: bool = False


class AdminProductCreateRequest(BaseModel):
    product_name: str = Field(..., min_length=2, max_length=200)
    brand_names: list[str] = Field(default_factory=list)
    formulation: str = Field(..., min_length=1, max_length=80)
    active_ingredients: list[str] = Field(..., min_length=1)
    concentration: str = Field(..., min_length=1, max_length=80)
    manufacturer: str = Field(..., min_length=2, max_length=200)
    registration_information: str = Field(..., min_length=2, max_length=200)
    calibrated_cap_ml: Optional[float] = Field(default=None, gt=0, le=250)
    source_id: str
    record_status: Literal["VERIFIED", "OUTDATED", "PENDING"] = "VERIFIED"
    is_demo: bool = False


class AdminProductUpdateRequest(BaseModel):
    product_name: Optional[str] = None
    formulation: Optional[str] = None
    concentration: Optional[str] = None
    manufacturer: Optional[str] = None
    registration_information: Optional[str] = None
    calibrated_cap_ml: Optional[float] = None
    record_status: Optional[Literal["VERIFIED", "OUTDATED", "PENDING"]] = None
    verified_at: Optional[str] = None


class AdminSourceCreateRequest(BaseModel):
    publisher: str = Field(..., min_length=2, max_length=200)
    document_title: str = Field(..., min_length=2, max_length=300)
    document_url: str = Field(..., min_length=4, max_length=500)
    publication_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    document_version: str = Field(default="1.0", max_length=50)


class VoiceUnderstandRequest(BaseModel):
    transcript: str = Field(..., min_length=1, max_length=500)
    language: Literal["kn", "en"] = "kn"
    confirmed_selection: bool = False
    context: Optional[dict] = None


class TraceabilityCheckRequest(BaseModel):
    product_name: Optional[str] = None
    manufacturer: Optional[str] = None
    registration_information: Optional[str] = None
    batch_number: Optional[str] = None
    manufacturing_date: Optional[str] = None
    expiry_date: Optional[str] = None
    qr_payload: Optional[str] = None


class TargetCompatibilityCheckRequest(BaseModel):
    target_category: Optional[str] = None
    active_ingredients: list[str] = Field(default_factory=list)
    product_name: str = ""


class VoiceTTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)
    language: Literal["kn", "en"] = "kn"


class WebLookupRequest(BaseModel):
    product_name: str = Field(..., min_length=1, max_length=200)
    formulation: Optional[str] = None
    crop: Optional[str] = None
    pest: Optional[str] = None


class StagingQueueCreateRequest(BaseModel):
    product_name: str = Field(..., min_length=1, max_length=200)
    formulation: str = Field(default="Unknown", max_length=100)
    active_ingredients: list[str] = Field(default_factory=list)
    crop: Optional[str] = None
    pest: Optional[str] = None
    web_summary: Optional[str] = None
    source_urls: list[str] = Field(default_factory=list)


class IngestedUseItem(BaseModel):
    crop: str = Field(..., min_length=1, max_length=120)
    crop_kn: Optional[str] = None
    pest: str = Field(..., min_length=1, max_length=120)
    pest_kn: Optional[str] = None
    dosage_value: Optional[float] = Field(default=None, gt=0)
    dosage_unit: Optional[str] = None
    water_volume_l_per_ha: Optional[float] = Field(default=None, gt=0)
    treated_area_required: bool = False
    application_conditions: str = ""
    application_conditions_kn: str = ""
    phi_days: Optional[int] = Field(default=None, ge=0, le=365)
    is_prohibited: bool = False
    prohibition_reason: Optional[str] = None
    prohibition_reason_kn: Optional[str] = None


class IngestedProductItem(BaseModel):
    product_name: str = Field(..., min_length=2, max_length=200)
    brand_names: list[str] = Field(default_factory=list)
    formulation: str = Field(..., min_length=1, max_length=100)
    active_ingredients: list[str] = Field(default_factory=list)
    concentration: str = Field(default="", max_length=80)
    manufacturer: str = Field(default="CIB&RC Document Import", max_length=200)
    registration_information: str = Field(default="Imported from Official Document", max_length=200)
    toxicity_band: Literal["Red", "Yellow", "Blue", "Green", "Unknown"] = "Unknown"
    calibrated_cap_ml: Optional[float] = Field(default=None, gt=0, le=250)
    approved_uses: list[IngestedUseItem] = Field(default_factory=list)
    label_warnings: list[str] = Field(default_factory=list)
    ppe: list[str] = Field(default_factory=list)
    precautions: list[str] = Field(default_factory=list)
    first_aid: list[str] = Field(default_factory=list)


class AdminIngestCommitRequest(BaseModel):
    publisher: str = Field(..., min_length=2, max_length=200)
    document_title: str = Field(..., min_length=2, max_length=300)
    document_url: str = Field(default="https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides", max_length=500)
    publication_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    document_version: str = Field(default="1.0", max_length=50)
    products: list[IngestedProductItem] = Field(..., min_length=1)
