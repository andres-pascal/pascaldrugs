"""Ephemeral, 0%-PHI medication box, medical prescription & pharmacy receipt OCR text matcher
(1,000+ INNs + 300+ FDC combos + 34-country global brands).

Receives ONLY short scrubbed text strings extracted locally on the user's device (NEVER receives images
or PDFs, NEVER logs or persists the submitted text). Handles single-box labels, multi-drug electronic/printed
prescriptions, and pharmacy purchase receipts line-by-line across ES / EN / PT.
"""

from __future__ import annotations

import re
from typing import Literal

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

# Captures single strengths ("50 mcg"), dual unit ratios ("140 mg / 125 mg"), and slash combo ratios ("500/12.5 mg", "850/50 mg")
_DOSE_EXTRACT_RE = re.compile(
    r"\b("
    r"\d+(?:[.,]\d+)?\s*/\s*\d+(?:[.,]\d+)?\s*(?:mcg|µg|ug|mg|g|ui|iu|ml)"
    r"|"
    r"\d+(?:[.,]\d+)?\s*(?:mcg|µg|ug|mg|g|ui|iu|ml)(?:\s*/\s*\d+(?:[.,]\d+)?\s*(?:ml|mg|mcg|g))?"
    r")\b",
    re.IGNORECASE,
)

# Frequency / schedule cue extractor (ES / EN / PT) — unlocks weekly-as-daily safety checks from scanned Rx!
_FREQ_EXTRACT_RE = re.compile(
    r"\b("
    r"(?:cada|c/|every|a\s+cada)\s*\d{1,2}\s*(?:h|hs|hrs|horas?|hours?)"
    r"|(?:1|una|uma|2|dos|duas|3|tres|três|4|cuatro)\s*(?:ve(?:z|ces)|x)\s*(?:al\s*d[íi]a|ao\s*dia|por\s*d[íi]a|por\s*semana|a\s*la\s*semana|daily|weekly)"
    r"|(?:once|twice|three\s+times)\s+(?:daily|a\s+day|weekly|a\s+week)"
    r"|(?:q\d{1,2}h|q24h|qd|bid|tid|qid|qod|prn)"
    r"|(?:en\s+ayunas|em\s+jejum|on\s+empty\s+stomach)"
    r"|(?:en\s+la\s+noche|por\s+la\s+noche|al\s+acostarse|[àa]\s+noite|at\s+bedtime)"
    r"|(?:cada\s+ma[ñn]ana|por\s+la\s+ma[ñn]ana|pela\s+manh[ãa]|every\s+morning)"
    r"|(?:diario|diariamente|todos\s+los\s+d[íi]as|todo\s+dia|semanal|semanalmente|cada\s+semana)"
    r")\b",
    re.IGNORECASE,
)

# Defensive server-side stripping of fiscal / receipt / stray PII tokens (secondary layer behind client 0%-PHI redactor)
_DEFENSIVE_SCRUB_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"\b\d{1,2}\.\d{3}\.\d{3}-[\dkK]\b"),  # CL RUT formatted
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),  # BR CPF formatted
    re.compile(r"\b(?:R\$|US\$|S/|\$|€|£)\s*\d[\d.,]*\b", re.IGNORECASE),  # Currency prices
    re.compile(r"\b\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{2})?\b"),  # Thousands-formatted prices (4.990 / 12,500.00)
    re.compile(r"\b\d{8,14}\b"),  # EAN/SKU/folio barcodes
    re.compile(r"^\s*\d{1,2}\s*[xX*]\s+"),  # Receipt quantity prefix "1 X LOSARTAN"
    re.compile(r"\b(?:c/|x\s*)\d{1,3}\s*(?:comp|tab|caps|un|und|u)?\b", re.IGNORECASE),  # Pack count "C/30", "X60"
)

_RECEIPT_SIGNAL_RE = re.compile(
    r"\b(boleta|factura|subtotal|total\s+a\s+pagar|iva\b|igv\b|icms\b|vuelto|efectivo|transbank|redcompra|nf-?e|cfdi|drogasil|cruz\s+verde|salcobrand|ahumada|farmacity|inkafarma|mifarma)\b",
    re.IGNORECASE,
)
_RX_SIGNAL_RE = re.compile(
    r"\b(receta|rx\b|rp\.?|prescripci[óo]n|indicaciones|posolog[íi]a|tomar\s+\d|cada\s+\d{1,2}\s*h|c/\d{1,2}h|en\s+ayunas|en\s+la\s+noche)\b",
    re.IGNORECASE,
)

# Common packaging / box / prescription / receipt noise tokens across ES, EN & PT that must never be matched as drugs
_BOX_STOPWORDS = frozenset({
    "comprimido", "comprimidos", "comprimido recubierto", "recubiertos", "recubierto", "comp", "comps", "cpr",
    "revestido", "revestidos", "capsula", "capsulas", "caps", "cap", "tableta", "tabletas", "tab", "tabs",
    "tablet", "tablets", "caplet", "caplets", "pill", "pills", "via oral", "oral", "uso oral", "uso adulto",
    "adulto", "adultos", "pediatrico", "solucion", "suspension", "jarabe", "gotas", "crema", "fco", "frasco",
    "gel", "pomada", "inyectable", "inhalador", "spray", "sobres", "blister", "caja", "cajas", "envase",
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
    # Receipt & pharmacy chain noise
    "boleta", "electronica", "factura", "subtotal", "total", "iva", "igv", "icms", "neto", "exento",
    "descuento", "dcto", "desc", "vuelto", "cambio", "efectivo", "debito", "credito", "tarjeta",
    "visa", "mastercard", "transbank", "redcompra", "cajero", "sucursal", "folio", "unid", "unidad",
    "unidades", "und", "cant", "cantidad", "precio", "valor", "importe", "farmacia", "farmacias",
    "drogaria", "drogueria", "botica", "cruz verde", "salcobrand", "ahumada", "simi", "drogasil",
    "raia", "farmacity", "inkafarma", "mifarma", "guadalajara", "benavides", "fybeca", "cruz azul",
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


def _scrub_line_noise(line: str) -> str:
    cleaned = line
    for pat in _DEFENSIVE_SCRUB_PATTERNS:
        cleaned = pat.sub(" ", cleaned)
    return " ".join(cleaned.split())


def _extract_first_dose(raw_text: str) -> str | None:
    m = _DOSE_EXTRACT_RE.search(raw_text)
    if not m:
        return None
    val = " ".join(m.group(1).split())
    val = re.sub(r"\bug\b", "mcg", val, flags=re.IGNORECASE)
    return val[:28]


def _extract_line_frequency(line: str) -> str | None:
    m = _FREQ_EXTRACT_RE.search(line)
    if not m:
        return None
    return " ".join(m.group(1).split())[:32]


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

    stripped_line = normalize_text(_FREQ_EXTRACT_RE.sub(" ", _DOSE_EXTRACT_RE.sub(" ", line)))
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
    max_matches: int = 40,
    document_kind: Literal["auto", "box", "prescription", "receipt"] = "auto",
) -> BoxTextMatchResponse:
    """Match locally-OCR'd box, medical prescription, Kardex/MAR, or pharmacy receipt text against our global catalog."""
    iso = (country_iso2 or "CL").strip().upper()
    raw_lines_raw = [ln.strip() for ln in re.split(r"[\r\n|;]+", raw_text) if ln.strip()][:180]
    raw_lines = [_scrub_line_noise(ln) for ln in raw_lines_raw]
    raw_lines = [ln for ln in raw_lines if ln]
    scrubbed_all = "\n".join(raw_lines)
    global_dose = _extract_first_dose(scrubbed_all) or _extract_first_dose(raw_text)

    # tuple: (line_idx, priority, -len(phrase), key, item, covered_inns_en)
    # priority: 0 = exact combo brand, 1 = country-scoped brand, 2 = exact INN/global brand, 3 = 1-edit OCR rescue
    scored: list[tuple[int, int, int, str, BoxTextMatchItem, tuple[str, ...]]] = []
    seen_keys: set[str] = set()
    matched_lines: set[int] = set()
    combo_covered_inns_by_line: dict[int, set[str]] = {}
    all_combo_covered_inns: set[str] = set()

    combo_prefix = {"es": "Combinación fija", "en": "Fixed-dose combination", "pt": "Combinação fixa"}[lang]

    for line_idx, line in enumerate(raw_lines):
        line_dose = _extract_first_dose(line)
        line_freq = _extract_line_frequency(line)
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
                    if is_combo:
                        combo_covered_inns_by_line.setdefault(line_idx, set()).update(ing_list)
                        all_combo_covered_inns.update(ing_list)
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
                            detected_frequency_text=line_freq,
                            therapeutic_class=(
                                f"{combo_prefix} ({' + '.join(ing_disp)})"
                                if is_combo
                                else localize_drug_class_or_role(first_entry.therapeutic_class_es, lang)
                                if first_entry
                                else ("Medication" if lang == "en" else "Medicamento")
                            ),
                            confidence="high",
                        ),
                        tuple(ing_list),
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
                    combo_covered_inns_by_line.setdefault(line_idx, set()).update(combo.ingredients_en)
                    all_combo_covered_inns.update(combo.ingredients_en)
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
                            detected_frequency_text=line_freq,
                            therapeutic_class=f"{combo_prefix} ({' + '.join(ing_disp)})",
                            confidence="high",
                        ),
                        tuple(combo.ingredients_en),
                    ))
                continue

            # 3. Exact single-drug INN or global brand
            drug = DRUG_BY_ALIAS.get(phrase) or DRUG_BY_INN_EN.get(phrase)
            if drug is not None:
                # Suppress duplicate component drug when its parent FDC combo was already matched on this same line
                if drug.inn_en in combo_covered_inns_by_line.get(line_idx, set()):
                    continue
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
                            detected_frequency_text=line_freq,
                            therapeutic_class=localize_drug_class_or_role(drug.therapeutic_class_es, lang),
                            confidence="high",
                        ),
                        (drug.inn_en,),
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
                                    detected_frequency_text=line_freq,
                                    therapeutic_class=localize_drug_class_or_role(drug.therapeutic_class_es, lang),
                                    confidence="medium",
                                ),
                                (drug.inn_en,),
                            ))
                        break

    # Suppress redundant individual ingredient hits already covered by a combo on the same line,
    # OR across a single-box label (e.g. "DORFLEX\ndipirona 300mg\norfenadrina 35mg" where every non-combo hit is an ingredient of that combo!)
    if all_combo_covered_inns:
        non_combo_inns = {item.inn_en for _, _, _, _, item, _ in scored if not item.is_combo}
        is_single_combo_box = bool(non_combo_inns) and non_combo_inns.issubset(all_combo_covered_inns)
        filtered_scored = []
        for row in scored:
            l_idx, _, _, _, item, _ = row
            if not item.is_combo:
                if item.inn_en in combo_covered_inns_by_line.get(l_idx, set()) or is_single_combo_box:
                    continue
            filtered_scored.append(row)
        scored = filtered_scored

    # Recompute matched_lines after combo deduplication
    effective_matched_lines = {row[0] for row in scored}
    is_multi_line_rx = len(effective_matched_lines) >= 2 and len(scored) >= 2
    if is_multi_line_rx:
        scored.sort(key=lambda item: (item[0], item[1], item[2]))
    else:
        scored.sort(key=lambda item: (item[1], item[2], item[0]))
        if global_dose:
            for _, _, _, _, item, _ in scored:
                if not item.detected_dose_text:
                    item.detected_dose_text = global_dose

    matches = [item for _, _, _, _, item, _ in scored[:max_matches]]

    # Detect document kind cleanly
    if document_kind != "auto":
        doc_kind_out: Literal["box", "prescription", "receipt"] = document_kind
    elif _RECEIPT_SIGNAL_RE.search(raw_text):
        doc_kind_out = "receipt"
    elif is_multi_line_rx or _RX_SIGNAL_RE.search(raw_text):
        doc_kind_out = "prescription"
    else:
        doc_kind_out = "box"

    if matches:
        doc_lbl = {
            "es": {"receipt": "boleta/ticket", "prescription": "receta médica", "box": "foto/caja"}[doc_kind_out],
            "en": {"receipt": "pharmacy receipt", "prescription": "prescription", "box": "box/photo"}[doc_kind_out],
            "pt": {"receipt": "cupom/recibo", "prescription": "receita médica", "box": "caixa/foto"}[doc_kind_out],
        }[lang]
        note = {
            "es": (
                f"Detectamos {len(matches)} medicamentos en tu {doc_lbl} (cada uno con su dosis). Revisa las casillas y confirma antes de agregar (procesamiento efímero, 0 % PHI)."
                if len(matches) > 1
                else f"Revisa y confirma el medicamento detectado en tu {doc_lbl} antes de agregarlo a tu lista (el texto se procesó de forma efímera, 0 % PHI)."
            ),
            "en": (
                f"Detected {len(matches)} medications from your {doc_lbl} (each with its own strength). Review checkboxes and confirm before adding (ephemeral, Zero-PHI)."
                if len(matches) > 1
                else f"Review and confirm the medication detected from your {doc_lbl} before adding it to your list (ephemeral, Zero-PHI)."
            ),
            "pt": (
                f"Identificamos {len(matches)} medicamentos no seu {doc_lbl} (cada um com sua dose). Revise as caixas e confirme antes de adicionar (processamento efêmero, 0% PHI)."
                if len(matches) > 1
                else f"Revise e confirme o medicamento identificado no seu {doc_lbl} antes de adicioná-lo à lista (processamento efêmero, 0% PHI)."
            ),
        }[lang]
    else:
        note = {
            "es": "No reconocimos un medicamento claro en el texto de la foto o documento. Intenta mejorar la luz/enfoque (la letra manuscrita puede requerir ingreso manual) o escríbelo en el buscador.",
            "en": "No clear medication name was matched in the photo/document text. Try better lighting/focus (handwritten scripts may require manual entry) or type the name in the search box.",
            "pt": "Não reconhecemos um medicamento claro no texto da foto/documento. Tente melhorar luz/foco (receitas manuscritas podem exigir digitação manual) ou digite no buscador.",
        }[lang]

    return BoxTextMatchResponse(
        lang=lang,
        document_kind_detected=doc_kind_out,
        detected_dose_text=global_dose,
        matches=matches,
        note_es=note,
    )
