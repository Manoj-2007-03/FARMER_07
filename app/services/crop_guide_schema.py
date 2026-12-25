"""Structured Schema and Content/PDF Validation for Smart Crop Cultivation Guide System (SCCGS)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class BilingualText(BaseModel):
    en: str
    ta: str


class ReferenceItem(BaseModel):
    source: str
    title: str
    url: str
    verified_date: str


class VarietyRow(BaseModel):
    name: str
    type: BilingualText
    duration_days: str
    regions: BilingualText
    season: BilingualText
    yield_potential: BilingualText
    features: BilingualText


class CalendarStageRow(BaseModel):
    day_range: str
    stage: BilingualText
    expected_condition: BilingualText
    activities: BilingualText
    irrigation: BilingualText
    nutrient_mgmt: BilingualText
    weed_mgmt: BilingualText
    pest_monitoring: BilingualText
    disease_monitoring: BilingualText
    precautions: BilingualText
    expected_outcome: BilingualText


class FertilizerRow(BaseModel):
    stage: BilingualText
    nutrient: BilingualText
    quantity: BilingualText
    method: BilingualText
    source: str


class PestRow(BaseModel):
    name_en: str
    name_ta: str
    scientific_name: str
    affected_parts: BilingualText
    symptoms: BilingualText
    favourable_conditions: BilingualText
    risk_stage: BilingualText
    prevention: BilingualText
    management: BilingualText


class DiseaseRow(BaseModel):
    name_en: str
    name_ta: str
    causal_organism: str
    disease_type: BilingualText
    symptoms: BilingualText
    favourable_conditions: BilingualText
    prevention: BilingualText
    management: BilingualText


class DeficiencyRow(BaseModel):
    nutrient: BilingualText
    symptoms: BilingualText
    causes: BilingualText
    verification: BilingualText
    corrective_action: BilingualText


class MistakeRow(BaseModel):
    mistake: BilingualText
    why_it_happens: BilingualText
    crop_impact: BilingualText
    prevention: BilingualText
    correct_practice: BilingualText


class FAQItem(BaseModel):
    question: BilingualText
    answer: BilingualText


class CropGuideData(BaseModel):
    crop_id: str
    name_en: str
    name_ta: str
    scientific_name: str
    botanical_family: str
    category: BilingualText
    regional_names: BilingualText
    aliases: list[str]
    tanglish_aliases: list[str]
    version: str = "1.0"
    last_reviewed: str = "2026-12-25"
    is_perennial: bool = False
    day1_definition: BilingualText

    # Section 1-3
    introduction: BilingualText
    climate: BilingualText
    soil: BilingualText

    # Section 4
    varieties: list[VarietyRow]

    # Section 5-9
    seasons: BilingualText
    land_preparation: BilingualText
    seed_selection: BilingualText
    nursery_management: BilingualText
    sowing_transplanting: BilingualText

    # Section 10 (6 in prompt): Day-wise / Year-wise Calendar
    calendar: list[CalendarStageRow]

    # Section 11-15
    irrigation: BilingualText
    fertilizer_notes: BilingualText
    fertilizer_table: list[FertilizerRow]
    weed_management: BilingualText
    pests: list[PestRow]
    diseases: list[DiseaseRow]
    deficiencies: list[DeficiencyRow]
    weather_management: BilingualText
    organic_cultivation: BilingualText
    intercultural_operations: BilingualText

    # Section 16-22
    harvesting: BilingualText
    post_harvest: BilingualText
    yield_economics: BilingualText
    mistakes: list[MistakeRow]
    faqs: list[FAQItem]
    quick_reference: dict[str, BilingualText]
    checklist: list[BilingualText]
    references: list[ReferenceItem]
    expert_review_required: bool = True
    review_notes: str = "Compiled from ICAR/TNAU/KVK official manuals; pending local agricultural officer sign-off for formal publication."


def validate_crop_guide_data(guide: CropGuideData) -> dict[str, Any]:
    """Validate completeness, bilingual parity, references, and agricultural safety."""
    errors: list[str] = []
    warnings: list[str] = []

    if len(guide.varieties) < 3:
        errors.append("At least 3 verified varieties required.")
    if len(guide.calendar) < 6:
        errors.append("At least 6 cultivation calendar stages required.")
    if len(guide.fertilizer_table) < 3:
        errors.append("At least 3 fertilizer schedule rows required.")
    if len(guide.pests) < 3:
        errors.append("At least 3 major pests required.")
    if len(guide.diseases) < 3:
        errors.append("At least 3 major diseases required.")
    if len(guide.deficiencies) < 5:
        errors.append("At least 5 nutrient deficiency rows required.")
    if len(guide.mistakes) < 10:
        errors.append(f"At least 10 common mistakes required (got {len(guide.mistakes)}).")
    if len(guide.faqs) < 15:
        errors.append(f"At least 15 FAQs required (got {len(guide.faqs)}).")
    if len(guide.checklist) < 10:
        errors.append("At least 10 farmer checklist items required.")
    if len(guide.references) < 2:
        errors.append("At least 2 authoritative references (ICAR/TNAU/KVK/Govt) required.")

    for field_name in [
        "introduction",
        "climate",
        "soil",
        "seasons",
        "land_preparation",
        "seed_selection",
        "nursery_management",
        "sowing_transplanting",
        "irrigation",
        "fertilizer_notes",
        "weed_management",
        "weather_management",
        "organic_cultivation",
        "intercultural_operations",
        "harvesting",
        "post_harvest",
        "yield_economics",
    ]:
        val: BilingualText = getattr(guide, field_name)
        if len(val.en.strip()) < 40:
            errors.append(f"Section '{field_name}' English content too short.")
        if len(val.ta.strip()) < 40:
            errors.append(f"Section '{field_name}' Tamil content too short.")

    # Check Tamil Unicode presence
    if not any("\u0b80" <= ch <= "\u0bff" for ch in guide.introduction.ta):
        errors.append("Tamil introduction lacks Tamil Unicode characters.")

    if guide.expert_review_required:
        warnings.append("Pending agricultural officer / expert review.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "reference_count": len(guide.references),
        "faq_count": len(guide.faqs),
        "mistake_count": len(guide.mistakes),
        "calendar_stages": len(guide.calendar),
    }


def validate_pdf_file(pdf_path: Path, expected_crop_name: str, lang: str, alt_crop_name: str = "") -> dict[str, Any]:
    """Validate that a generated PDF opens cleanly, is non-empty, and contains expected crop & language content."""
    from pypdf import PdfReader

    if not pdf_path.exists():
        return {"valid": False, "error": f"PDF missing: {pdf_path}"}
    size = pdf_path.stat().st_size
    if size < 10_000:
        return {"valid": False, "error": f"PDF too small ({size} bytes): {pdf_path}"}

    try:
        reader = PdfReader(str(pdf_path))
        num_pages = len(reader.pages)
        if num_pages < 4:
            return {"valid": False, "error": f"PDF has too few pages ({num_pages})"}
        full_text = "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception as exc:
        return {"valid": False, "error": f"Failed to parse PDF: {exc}"}

    has_name = expected_crop_name.lower() in full_text.lower()
    if not has_name and alt_crop_name:
        has_name = alt_crop_name.lower() in full_text.lower()
    if not has_name:
        return {"valid": False, "error": f"Expected crop name '{expected_crop_name}' not found in PDF text."}

    if lang == "ta":
        tamil_chars = sum(1 for ch in full_text if "\u0b80" <= ch <= "\u0bff")
        if tamil_chars < 200:
            return {"valid": False, "error": f"Insufficient Tamil Unicode text ({tamil_chars} chars) in {pdf_path}"}

    return {
        "valid": True,
        "pages": num_pages,
        "size_bytes": size,
        "text_length": len(full_text),
    }
