"""Ephemeral, 0%-PHI medication box & multi-line prescription OCR text matcher
(382 INNs + 134 FDC combos + 34-country global brands).

Receives ONLY short text strings extracted locally on the user's device (NEVER receives images,
NEVER logs or persists the submitted text). Handles both single-box labels and multi-drug
prescription photos line-by-line across ES / EN / PT.
"""

from __future__ import annotations

import re

from app.data.drugs_es import (
    COMBO_BY_ALIAS,
    COUNTRY_SCOPED_BRANDS,
    DRUG_BY_ALIAS,
    DRUG_BY_INN_EN,
    DRUG_CATALOG,
    _levenshtein_bounded,
    normalize_text,
)
from app.data.supplements_catalog import get_product_category, get_supplement_subtype
from app.i18n.core import SupportedLang
from app.i18n.drug_names import get_drug_display_name, localize_drug_class_or_role
from app.schemas import BoxTextMatchItem, BoxTextMatchResponse

_DOSE_EXTRACT_RE = re.compile(
    r"\b(\d+(?:[.,]\d+)?\s*(?:mcg|µg|ug|mg|g|ui|iu|ml)(?:\s*/\s*\d+(?:[.,]\d+)?\s*(?:ml|mg|mcg|g))?)\b",
    re.IGNORECASE,
)

# Common packaging / box / prescription noise tokens across ES, EN & PT that must never be matched as drugs
_BOX_STOPWORDS = frozenset({
    "comprimido", "comprimidos", "comprimido recubierto", "recubiertos", "recubierto",
    "revestido", "revestidos", "capsula", "capsulas", "tableta", "tabletas", "tablet", "tablets",
    "caplet", "caplets", "pill", "pills", "via oral", "oral", "uso oral", "uso adulto",
    "adulto", "adultos", "pediatrico", "solucion", "suspension", "jarabe", "gotas", "crema",
    "gel", "pomada", "inyectable", "inhalador", "spray", "sobres", "blister", "caja", "envase",
    "contiene", "contains", "contem", "cada", "each", "lote", "lot", "exp", "cad", "caducidad",
    "venc", "vencimiento", "val", "validade", "registro", "reg", "isp", "anvisa", "invima",
    "cofepris", "aemps", "fda", "receta", "medica", "prescription", "venta", "libre", "bajo",
    "generico", "generic", "bioequivalente", "laboratorio", "laboratorios", "pharma", "farma",
    "bayer", "pfizer", "novartis", "roche", "sanofi", "merck", "msd", "gsk", "astrazeneca",
    "abbott", "sandoz", "teva", "cinfa", "normon", "kern", "stada", "bagó", "bago", "saval",
    "chile", "eurofarma", "ems", "medley", "ache", "neo quimica", "cimed", "extra strength",
    "rapid release", "extended release", "liberacion prolongada", "accion prolongada",
    "sodica", "sodico", "potasica", "potasico", "clorhidrato", "cloridrato", "maleato",
    "besilato", "tartrato", "fumarato", "succinato", "mesilato", "citrato", "monoidratada",
    "dihidrato", "anidra", "anhidra", "calcio", "magnesio", "hierro", "sodio", "potasio",
    "pain reliever", "fever reducer", "antipiretico", "analgesico", "antiinflamatorio",
    "mantener fuera", "alcance", "ninos", "children", "criancas", "conservar", "temperatura",
    "tomar", "manana", "noche", "desayuno", "almuerzo", "cena", "horas", "dias", "semanas",
    "paciente", "doctor", "medico", "clinica", "hospital", "fecha", "indicaciones", "posologia",
})

# Precomputed safe single-word keys >=6 chars for bounded 1-edit OCR rescue
_OCR_FUZZY_KEYS: list[tuple[str, str]] = []
for _entry in DRUG_CATALOG:
    _inn_low = _entry.inn_en.lower()
    _cands = {normalize_text(_entry.inn_en), normalize_text(_entry.inn_es.split("(")[0])}
    for _al in _entry.aliases:
        _na = normalize_text(_al)
        if _na and " " not in _na and len(_na) >= 6:
            _cands.add(_na)
    for _ck in _cands:
        if _ck and " " not in _ck and len(_ck) >= 6 and _ck not in _BOX_STOPWORDS:
            _OCR_FUZZY_KEYS.append((_ck, _inn_low))


def _extract_first_dose(raw_text: str) -> str | None:
    m = _DOSE_EXTRACT_RE.search(raw_text)
    if not m:
        return None
    val = " ".join(m.group(1).split())
    val = re.sub(r"\bug\b", "mcg", val, flags=re.IGNORECASE)
    return val[:28]


def _extract_line_phrases(line: str) -> list[str]:
    """Generate clean candidate phrases (full stripped line + 3/2/1-word n-grams) for a single line."""
    phrases: list[str] = []
    seen: set[str] = set()

    def _add(p: str) -> None:
        p = p.strip()
        if len(p) < 3 or p in seen or p in _BOX_STOPWORDS or p.isdigit():
            return
        seen.add(p)
        phrases.append(p)

    stripped_line = normalize_text(_DOSE_EXTRACT_RE.sub(" ", line))
    if not stripped_line:
        return phrases
    _add(stripped_line)
    words = [w for w in stripped_line.split() if len(w) >= 2 and not w.isdigit()]
    for n in (3, 2, 1):
        for i in range(0, max(0, len(words) - n + 1)):
            gram = " ".join(words[i : i + n])
            if len(gram) >= 3:
                _add(gram)
    return phrases[:40]


def match_box_ocr_text(
    raw_text: str,
    country_iso2: str = "CL",
    lang: SupportedLang = "es",
    max_matches: int = 18,
) -> BoxTextMatchResponse:
    """Match locally-OCR'd medication box or multi-line prescription text against our global catalog."""
    iso = (country_iso2 or "CL").strip().upper()
    global_dose = _extract_first_dose(raw_text)
    raw_lines = [ln.strip() for ln in re.split(r"[\r\n|;]+", raw_text) if ln.strip()][:60]

    # tuple: (line_idx, priority, -len(phrase), key, item)
    # priority: 0 = exact combo brand, 1 = country-scoped brand, 2 = exact INN/global brand, 3 = 1-edit OCR rescue
    scored: list[tuple[int, int, int, str, BoxTextMatchItem]] = []
    seen_keys: set[str] = set()
    matched_lines: set[int] = set()

    combo_prefix = {"es": "Combinación fija", "en": "Fixed-dose combination", "pt": "Combinação fixa"}[lang]

    for line_idx, line in enumerate(raw_lines):
        line_dose = _extract_first_dose(line)
        phrases = _extract_line_phrases(line)
        line_had_exact = False

        for phrase in phrases:
            # 1. Country-scoped brands (prevents LATAM/Spain brand collisions!)
            scoped = COUNTRY_SCOPED_BRANDS.get(phrase)
            if scoped and iso in scoped:
                ing_list = scoped[iso]
                key = f"scoped:{'+'.join(ing_list)}"
                if key not in seen_keys:
                    seen_keys.add(key)
                    matched_lines.add(line_idx)
                    line_had_exact = True
                    ing_disp = [
                        get_drug_display_name(inn, DRUG_BY_INN_EN[inn].inn_es, lang)
                        for inn in ing_list
                        if inn in DRUG_BY_INN_EN
                    ]
                    is_combo = len(ing_disp) > 1
                    first_entry = DRUG_BY_INN_EN.get(ing_list[0])
                    scored.append((
                        line_idx,
                        1,
                        -len(phrase),
                        key,
                        BoxTextMatchItem(
                            display_name=phrase.title() if is_combo else (ing_disp[0] if ing_disp else phrase.title()),
                            inn_en=phrase if is_combo else ing_list[0],
                            product_category="medication" if is_combo else get_product_category(ing_list[0]),
                            supplement_subtype=None if is_combo else get_supplement_subtype(ing_list[0]),
                            is_combo=is_combo,
                            ingredients_display=ing_disp,
                            matched_text_token=phrase,
                            detected_dose_text=line_dose,
                            therapeutic_class=(
                                f"{combo_prefix} ({' + '.join(ing_disp)})"
                                if is_combo
                                else localize_drug_class_or_role(first_entry.therapeutic_class_es, lang)
                                if first_entry
                                else ("Medication" if lang == "en" else "Medicamento")
                            ),
                            confidence="high",
                        ),
                    ))
                continue

            # 2. Exact FDC combo brand
            combo = COMBO_BY_ALIAS.get(phrase)
            if combo is not None:
                key = f"combo:{combo.brand_display}"
                if key not in seen_keys:
                    seen_keys.add(key)
                    matched_lines.add(line_idx)
                    line_had_exact = True
                    ing_disp = [
                        get_drug_display_name(inn, DRUG_BY_INN_EN[inn].inn_es, lang)
                        for inn in combo.ingredients_en
                        if inn in DRUG_BY_INN_EN
                    ]
                    scored.append((
                        line_idx,
                        0,
                        -len(phrase),
                        key,
                        BoxTextMatchItem(
                            display_name=combo.brand_display,
                            inn_en=combo.brand_display.lower(),
                            is_combo=True,
                            ingredients_display=ing_disp,
                            matched_text_token=phrase,
                            detected_dose_text=line_dose,
                            therapeutic_class=f"{combo_prefix} ({' + '.join(ing_disp)})",
                            confidence="high",
                        ),
                    ))
                continue

            # 3. Exact single-drug INN or global brand
            drug = DRUG_BY_ALIAS.get(phrase) or DRUG_BY_INN_EN.get(phrase)
            if drug is not None:
                key = f"drug:{drug.inn_en}"
                if key not in seen_keys:
                    seen_keys.add(key)
                    matched_lines.add(line_idx)
                    line_had_exact = True
                    disp = get_drug_display_name(drug.inn_en, drug.inn_es, lang)
                    scored.append((
                        line_idx,
                        2,
                        -len(phrase),
                        key,
                        BoxTextMatchItem(
                            display_name=disp,
                            inn_en=drug.inn_en,
                            product_category=get_product_category(drug.inn_en),
                            supplement_subtype=get_supplement_subtype(drug.inn_en),
                            is_combo=False,
                            ingredients_display=[disp],
                            matched_text_token=phrase,
                            detected_dose_text=line_dose,
                            therapeutic_class=localize_drug_class_or_role(drug.therapeutic_class_es, lang),
                            confidence="high",
                        ),
                    ))

        # 4. Bounded 1-edit OCR typo rescue on lines with no exact hit (e.g. "Levotiroxlna 100 mcg")
        if not line_had_exact:
            single_words = [p for p in phrases if " " not in p and len(p) >= 6 and p.isalpha()]
            for token in single_words[:6]:
                for cand_key, inn_en in _OCR_FUZZY_KEYS:
                    if abs(len(token) - len(cand_key)) > 1:
                        continue
                    if token[0] != cand_key[0]:
                        continue
                    if _levenshtein_bounded(token, cand_key, 1) == 1:
                        key = f"drug:{inn_en}"
                        if key not in seen_keys:
                            seen_keys.add(key)
                            matched_lines.add(line_idx)
                            drug = DRUG_BY_INN_EN[inn_en]
                            disp = get_drug_display_name(drug.inn_en, drug.inn_es, lang)
                            scored.append((
                                line_idx,
                                3,
                                -len(token),
                                key,
                                BoxTextMatchItem(
                                    display_name=disp,
                                    inn_en=drug.inn_en,
                                    product_category=get_product_category(drug.inn_en),
                                    supplement_subtype=get_supplement_subtype(drug.inn_en),
                                    is_combo=False,
                                    ingredients_display=[disp],
                                    matched_text_token=token,
                                    detected_dose_text=line_dose,
                                    therapeutic_class=localize_drug_class_or_role(drug.therapeutic_class_es, lang),
                                    confidence="medium",
                                ),
                            ))
                        break

    # Multi-line prescription vs single-box ordering & dose fallback:
    # - Single-box photo (all hits share 1 line or only 1 distinct match): prioritize combo/brand & inherit global_dose if line lacked dose
    # - Multi-line prescription (>=2 distinct lines matched): preserve top-to-bottom order and NEVER cross-contaminate doses between drugs!
    is_multi_line_rx = len(matched_lines) >= 2 and len(scored) >= 2
    if is_multi_line_rx:
        scored.sort(key=lambda item: (item[0], item[1], item[2]))
    else:
        scored.sort(key=lambda item: (item[1], item[2], item[0]))
        if global_dose:
            for _, _, _, _, item in scored:
                if not item.detected_dose_text:
                    item.detected_dose_text = global_dose

    matches = [item for _, _, _, _, item in scored[:max_matches]]

    if matches:
        note = {
            "es": (
                f"Detectamos {len(matches)} medicamentos en la receta/foto (cada uno con su dosis). Revisa y confirma antes de agregar (procesamiento efímero, 0 % PHI)."
                if len(matches) > 1
                else "Revisa y confirma el medicamento detectado antes de agregarlo a tu lista (el texto se procesó de forma efímera, 0 % PHI)."
            ),
            "en": (
                f"Detected {len(matches)} medications from your prescription/photo (each with its own strength). Review and confirm before adding (ephemeral, Zero-PHI)."
                if len(matches) > 1
                else "Review and confirm the detected medication before adding it to your list (text processed ephemerally, Zero-PHI)."
            ),
            "pt": (
                f"Identificamos {len(matches)} medicamentos na receita/foto (cada um com sua dose). Revise e confirme antes de adicionar (processamento efêmero, 0% PHI)."
                if len(matches) > 1
                else "Revise e confirme o medicamento identificado antes de adicioná-lo à lista (processamento efêmero, 0% PHI)."
            ),
        }[lang]
    else:
        note = {
            "es": "No reconocimos un medicamento claro en el texto de la foto. Intenta acercar más el nombre comercial o escríbelo en el buscador.",
            "en": "No clear medication name was matched in the photo text. Try zooming in on the front label or type the name in the search box.",
            "pt": "Não reconhecemos um medicamento claro no texto da foto. Tente aproximar o nome na frente da caixa ou digite no buscador.",
        }[lang]

    return BoxTextMatchResponse(
        lang=lang,
        detected_dose_text=global_dose,
        matches=matches,
        note_es=note,
    )
