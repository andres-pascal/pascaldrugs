"""Localizer for all 17 Dual-Lens No-SaMD Laboratory Exams (ES / EN / PT)."""

from __future__ import annotations

from app.i18n.core import SupportedLang
from app.i18n.labs_en_data import LABS_EN
from app.i18n.labs_pt_data import LABS_PT
from app.schemas import LabExamReferenceItem, LabThresholdBracket

NO_SAMD_LAB_NOTICE_BY_LANG: dict[SupportedLang, str] = {
    "es": (
        "Referencia bibliográfica de guías y fichas técnicas (No-SaMD). "
        "Concomitant Pascal no solicita, recibe ni calcula sobre resultados numéricos personales de laboratorio; "
        "la interpretación corresponde siempre al profesional tratante."
    ),
    "en": (
        "Bibliographic guideline and regulatory-label reference (Non-SaMD). "
        "Concomitant Pascal does not ask for, receive, or compute on personal numeric lab values; "
        "clinical interpretation always belongs to your treating professional."
    ),
    "pt": (
        "Referência bibliográfica de diretrizes e bulas oficiais (Não-SaMD). "
        "O Concomitant Pascal não solicita, recebe nem calcula sobre valores numéricos pessoais de exames; "
        "a interpretação clínica cabe sempre ao profissional assistente."
    ),
}


def localize_lab_reason(
    linked_drugs: list[str],
    has_ckd: bool,
    has_hepatic: bool,
    has_older_poly: bool,
    lang: SupportedLang,
) -> str:
    if lang == "es":
        parts = []
        if has_ckd:
            parts.append("función renal reducida (ERC)")
        if has_hepatic:
            parts.append("perfil hepático sensible")
        if has_older_poly and linked_drugs:
            parts.append("polifarmacia en adulto mayor")
        if linked_drugs and parts:
            return f"Relacionado con {', '.join(linked_drugs[:3])} y {', '.join(parts)}."
        if linked_drugs:
            return f"Relacionado con {', '.join(linked_drugs[:4])} en tu esquema actual."
        if parts:
            return f"Recomendado en vigilancia por {', '.join(parts)}."
        return "Control recomendado según el objetivo terapéutico del esquema."

    if lang == "en":
        parts = []
        if has_ckd:
            parts.append("reduced kidney function (CKD)")
        if has_hepatic:
            parts.append("sensitive liver profile")
        if has_older_poly and linked_drugs:
            parts.append("older-adult polypharmacy")
        if linked_drugs and parts:
            return f"Linked to {', '.join(linked_drugs[:3])} and {', '.join(parts)}."
        if linked_drugs:
            return f"Linked to {', '.join(linked_drugs[:4])} in your current regimen."
        if parts:
            return f"Suggested for monitoring given {', '.join(parts)}."
        return "Suggested follow-up aligned with your regimen's therapeutic goal."

    # Portuguese
    parts = []
    if has_ckd:
        parts.append("função renal reduzida (DRC)")
    if has_hepatic:
        parts.append("perfil hepático sensível")
    if has_older_poly and linked_drugs:
        parts.append("polifarmácia em idoso")
    if linked_drugs and parts:
        return f"Relacionado a {', '.join(linked_drugs[:3])} e {', '.join(parts)}."
    if linked_drugs:
        return f"Relacionado a {', '.join(linked_drugs[:4])} no seu esquema atual."
    if parts:
        return f"Recomendado na vigilância por {', '.join(parts)}."
    return "Controle sugerido conforme o objetivo terapêutico do esquema."


def localize_lab_exam_item(item: LabExamReferenceItem, lang: SupportedLang) -> LabExamReferenceItem:
    """Apply full EN or PT dual-lens overlay to a LabExamReferenceItem."""
    if lang == "es":
        return item
    table = LABS_EN if lang == "en" else LABS_PT
    override = table.get(item.exam_id)
    if not override:
        return item.model_copy(update={"no_samd_note_es": NO_SAMD_LAB_NOTICE_BY_LANG[lang]})

    bracket_map: dict[str, tuple[str, str, str, str]] = override.get("brackets", {})
    localized_brackets: list[LabThresholdBracket] = []
    for b in item.reference_brackets:
        b_ov = bracket_map.get(b.bracket_id)
        if b_ov:
            localized_brackets.append(
                b.model_copy(
                    update={
                        "bracket_label_es": b_ov[0],
                        "clinical_meaning_es": b_ov[1],
                        "drug_considerations_es": b_ov[2],
                        "source_citation_es": b_ov[3],
                    }
                )
            )
        else:
            localized_brackets.append(b)

    updates = {k: v for k, v in override.items() if k != "brackets"}
    updates["reference_brackets"] = localized_brackets
    updates["no_samd_note_es"] = NO_SAMD_LAB_NOTICE_BY_LANG[lang]
    return item.model_copy(update=updates)


def _hydrate_labs_i18n_packs() -> None:
    from app.data.guideline_registry import apply_packs_to_labs_i18n

    apply_packs_to_labs_i18n(LABS_EN, LABS_PT)


_hydrate_labs_i18n_packs()
