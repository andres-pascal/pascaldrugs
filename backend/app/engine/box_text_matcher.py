"""Ephemeral, 0%-PHI medication box OCR text matcher (382 INNs + 134 FDC combos + 34-country global brands).

Receives ONLY short text strings extracted locally on the user's device (NEVER receives images,
NEVER logs or persists the submitted text). Designed to handle real-world OCR noise across ES/EN/PT.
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
from app.i18n.core import SupportedLang
from app.i18n.drug_names import get_drug_display_name, localize_drug_class_or_role
from app.schemas import BoxTextMatchItem, BoxTextMatchResponse

_DOSE_EXTRACT_RE = re.compile(
    r"\b(\d+(?:[.,]\d+)?\s*(?:mcg|µg|ug|mg|g|ui|iu|ml)(?:\s*/\s*\d+(?:[.,]\d+)?\s*(?:ml|mg|mcg|g))?)\b",
    re.IGNORECASE,
)

# Common packaging / box noise tokens across ES, EN & PT that must never be matched as drugs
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
    # Normalize common OCR slip "ug" -> "mcg"
    val = re.sub(r"\bug\b", "mcg", val, flags=re.IGNORECASE)
    return val[:28]


def _extract_candidate_phrases(raw_text: str) -> list[str]:
    """Generate ordered clean lines and 1/2/3-word n-grams from OCR text."""
    phrases: list[str] = []
    seen: set[str] = set()

    def _add(p: str) -> None:
        p = p.strip()
        if len(p) < 3 or p in seen or p in _BOX_STOPWORDS or p.isdigit():
            return
        seen.add(p)
        phrases.append(p)

    for line in re.split(r"[\r\n|,;]+", raw_text):
        norm_line = normalize_text(line)
        if not norm_line:
            continue
        # Strip dose fragments from line copy for clean drug-name matching
        stripped_line = normalize_text(_DOSE_EXTRACT_RE.sub(" ", line))
        if stripped_line:
            _add(stripped_line)
        words = [w for w in stripped_line.split() if len(w) >= 2 and not w.isdigit()]
        # 3-grams, 2-grams, then 1-grams (favor multi-word brands like "puran t4", "aradois h", "advil dual action")
        for n in (3, 2, 1):
            for i in range(0, max(0, len(words) - n + 1)):
                gram = " ".join(words[i : i + n])
                if len(gram) >= 3:
                    _add(gram)
    return phrases[:180]


def match_box_ocr_text(
    raw_text: str,
    country_iso2: str = "CL",
    lang: SupportedLang = "es",
    max_matches: int = 5,
) -> BoxTextMatchResponse:
    """Match locally-OCR'd medication box text against our 382-drug + 134-combo global catalog."""
    iso = (country_iso2 or "CL").strip().upper()
    detected_dose = _extract_first_dose(raw_text)
    phrases = _extract_candidate_phrases(raw_text)

    # priority: 0 = exact combo brand, 1 = country-scoped brand, 2 = exact INN/global brand, 3 = 1-edit OCR rescue
    scored: list[tuple[int, int, str, BoxTextMatchItem]] = []
    seen_keys: set[str] = set()

    combo_prefix = {"es": "Combinación fija", "en": "Fixed-dose combination", "pt": "Combinação fixa"}[lang]

    for phrase in phrases:
        # 1. Country-scoped brands (prevents LATAM/Spain brand collisions!)
        scoped = COUNTRY_SCOPED_BRANDS.get(phrase)
        if scoped and iso in scoped:
            ing_list = scoped[iso]
            key = f"scoped:{'+'.join(ing_list)}"
            if key not in seen_keys:
                seen_keys.add(key)
                ing_disp = [
                    get_drug_display_name(inn, DRUG_BY_INN_EN[inn].inn_es, lang)
                    for inn in ing_list
                    if inn in DRUG_BY_INN_EN
                ]
                is_combo = len(ing_disp) > 1
                first_entry = DRUG_BY_INN_EN.get(ing_list[0])
                scored.append((
                    1,
                    -len(phrase),
                    key,
                    BoxTextMatchItem(
                        display_name=phrase.title() if is_combo else (ing_disp[0] if ing_disp else phrase.title()),
                        inn_en=phrase if is_combo else ing_list[0],
                        is_combo=is_combo,
                        ingredients_display=ing_disp,
                        matched_text_token=phrase,
                        detected_dose_text=detected_dose,
                        therapeutic_class=(
                            f"{combo_prefix} ({' + '.join(ing_disp)})"
                            if is_combo
                            else localize_drug_class_or_role(first_entry.therapeutic_class_es, lang) if first_entry else "Medication"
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
                ing_disp = [
                    get_drug_display_name(inn, DRUG_BY_INN_EN[inn].inn_es, lang)
                    for inn in combo.ingredients_en
                    if inn in DRUG_BY_INN_EN
                ]
                scored.append((
                    0,
                    -len(phrase),
                    key,
                    BoxTextMatchItem(
                        display_name=combo.brand_display,
                        inn_en=combo.brand_display.lower(),
                        is_combo=True,
                        ingredients_display=ing_disp,
                        matched_text_token=phrase,
                        detected_dose_text=detected_dose,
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
                disp = get_drug_display_name(drug.inn_en, drug.inn_es, lang)
                scored.append((
                    2,
                    -len(phrase),
                    key,
                    BoxTextMatchItem(
                        display_name=disp,
                        inn_en=drug.inn_en,
                        is_combo=False,
                        ingredients_display=[disp],
                        matched_text_token=phrase,
                        detected_dose_text=detected_dose,
                        therapeutic_class=localize_drug_class_or_role(drug.therapeutic_class_es, lang),
                        confidence="high",
                    ),
                ))

    # 4. Bounded 1-edit OCR typo rescue ONLY if <2 high-confidence hits were found (e.g. "Levotiroxlna" -> levothyroxine)
    if len(scored) < 2:
        single_words = [p for p in phrases if " " not in p and len(p) >= 6 and p.isalpha()]
        for token in single_words[:25]:
            for cand_key, inn_en in _OCR_FUZZY_KEYS:
                if abs(len(token) - len(cand_key)) > 1:
                    continue
                if token[0] != cand_key[0]:
                    continue
                if _levenshtein_bounded(token, cand_key, 1) == 1:
                    key = f"drug:{inn_en}"
                    if key not in seen_keys:
                        seen_keys.add(key)
                        drug = DRUG_BY_INN_EN[inn_en]
                        disp = get_drug_display_name(drug.inn_en, drug.inn_es, lang)
                        scored.append((
                            3,
                            -len(token),
                            key,
                            BoxTextMatchItem(
                                display_name=disp,
                                inn_en=drug.inn_en,
                                is_combo=False,
                                ingredients_display=[disp],
                                matched_text_token=token,
                                detected_dose_text=detected_dose,
                                therapeutic_class=localize_drug_class_or_role(drug.therapeutic_class_es, lang),
                                confidence="medium",
                            ),
                        ))
                    break

    scored.sort(key=lambda item: (item[0], item[1]))
    matches = [item for _, _, _, item in scored[:max_matches]]

    if matches:
        note = {
            "es": "Revisa y confirma el medicamento detectado antes de agregarlo a tu lista (el texto se procesó de forma efímera, 0 % PHI).",
            "en": "Review and confirm the detected medication before adding it to your list (text processed ephemerally, Zero-PHI).",
            "pt": "Revise e confirme o medicamento identificado antes de adicioná-lo à lista (processamento efêmero, 0% PHI).",
        }[lang]
    else:
        note = {
            "es": "No reconocimos un medicamento claro en el texto de la foto. Intenta acercar más el nombre comercial o escríbelo en el buscador.",
            "en": "No clear medication name was matched in the photo text. Try zooming in on the front label or type the name in the search box.",
            "pt": "Não reconhecemos um medicamento claro no texto da foto. Tente aproximar o nome na frente da caixa ou digite no buscador.",
        }[lang]

    return BoxTextMatchResponse(
        lang=lang,
        detected_dose_text=detected_dose,
        matches=matches,
        note_es=note,
    )
