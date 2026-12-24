"""Clean-Room CPIC (CC0) Diplotype -> Activity Score -> Phenotype Reference Tables,
Expanded Actionable CPIC / FDA PGx / AEMPS MUH 16/2024 Catalog Pairs, and
Structured PGx Action Guidance for Posology, Duplication & ActionPlanBuilder.

GOVERNANCE & LICENSING (100% Clean-Room Commercial · 0% PHI · Strictly No-SaMD):
- Derived exclusively from public-domain CPIC (CC0 1.0), FDA Table of Pharmacogenetic
  Associations / DailyMed SPL (US Public Domain), and AEMPS Biomarcadores MUH 16/2024 (RISP).
- Does NOT perform diagnostic variant calling; provides static bibliographic lookup tables
  always subordinate to the validated laboratory report and clinician judgment.
- Unknown or unlisted alleles strictly return None (never silently default to NM).
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Literal


@dataclass(frozen=True)
class DiplotypeResolution:
    gene: str
    normalized_diplotype: str
    phenotype: str  # PhenotypeCode: PM | IM | NM | RM | UM | POS | NEG | HIGH
    activity_score: float | None
    cpic_citation_es: str
    caveat_es: str | None = None


# ---------------------------------------------------------------------------
# 1. Gene & Phenotype Normalization (fixes HLA missing colons & lab aliases)
# ---------------------------------------------------------------------------
GENE_ALIASES: dict[str, str] = {
    "HLA-B*5701": "HLA-B*57:01",
    "HLAB*57:01": "HLA-B*57:01",
    "HLAB5701": "HLA-B*57:01",
    "HLA-B5701": "HLA-B*57:01",
    "HLA-B*5801": "HLA-B*58:01",
    "HLAB*58:01": "HLA-B*58:01",
    "HLAB5801": "HLA-B*58:01",
    "HLA-B5801": "HLA-B*58:01",
    "HLA-B*1502": "HLA-B*15:02",
    "HLAB*15:02": "HLA-B*15:02",
    "HLAB1502": "HLA-B*15:02",
    "HLA-B1502": "HLA-B*15:02",
    "HLA-A*3101": "HLA-A*31:01",
    "HLAA*31:01": "HLA-A*31:01",
    "HLAA3101": "HLA-A*31:01",
    "HLA-A3101": "HLA-A*31:01",
    "OATP1B1": "SLCO1B1",
    "SLCO1B1/OATP1B1": "SLCO1B1",
    "BCRP": "ABCG2",
    "ABCG2/BCRP": "ABCG2",
    "DPD": "DPYD",
    "MTRNR1": "MT-RNR1",
    "MT_RNR1": "MT-RNR1",
    "FACTOR V": "F5",
    "FACTOR V LEIDEN": "F5",
    "F5 LEIDEN": "F5",
    "FVL": "F5",
}

PHENOTYPE_TEXT_MAP: dict[str, str] = {
    "PM": "PM",
    "POOR": "PM",
    "POOR METABOLIZER": "PM",
    "POOR FUNCTION": "PM",
    "METABOLIZADOR LENTO": "PM",
    "METABOLIZADOR POBRE": "PM",
    "FUNCION POBRE": "PM",
    "FUNCIÓN POBRE": "PM",
    "FUNCAO POBRE": "PM",
    "FUNÇÃO POBRE": "PM",
    "DEFICIENT": "PM",
    "DEFICIENTE": "PM",
    "DEFICIENCY": "PM",
    "DEFICIENCIA": "PM",
    "NON-EXPRESSER": "PM",
    "NONEXPRESSER": "PM",
    "NO EXPRESOR": "PM",
    "NAO EXPRESSOR": "PM",
    "NÃO EXPRESSOR": "PM",
    "SLOW": "PM",
    "SLOW ACETYLATOR": "PM",
    "ACETILADOR LENTO": "PM",
    "IM": "IM",
    "INTERMEDIATE": "IM",
    "INTERMEDIATE METABOLIZER": "IM",
    "DECREASED": "IM",
    "DECREASED FUNCTION": "IM",
    "INTERMEDIATE FUNCTION": "IM",
    "METABOLIZADOR INTERMEDIO": "IM",
    "METABOLIZADOR INTERMEDIARIO": "IM",
    "METABOLIZADOR INTERMEDIÁRIO": "IM",
    "FUNCION DISMINUIDA": "IM",
    "FUNCIÓN DISMINUIDA": "IM",
    "FUNCAO DIMINUIDA": "IM",
    "FUNÇÃO DIMINUÍDA": "IM",
    "EXPRESOR INTERMEDIO": "IM",
    "INTERMEDIATE EXPRESSER": "IM",
    "NM": "NM",
    "NORMAL": "NM",
    "NORMAL METABOLIZER": "NM",
    "EXTENSIVE": "NM",
    "EXTENSIVE METABOLIZER": "NM",
    "EM": "NM",
    "NORMAL FUNCTION": "NM",
    "METABOLIZADOR NORMAL": "NM",
    "FUNCION NORMAL": "NM",
    "FUNCIÓN NORMAL": "NM",
    "FUNCAO NORMAL": "NM",
    "FUNÇÃO NORMAL": "NM",
    "NORMAL EXPRESSER": "NM",
    "EXPRESOR NORMAL": "NM",
    "RAPID ACETYLATOR": "NM",
    "ACETILADOR RAPIDO": "NM",
    "ACETILADOR RÁPIDO": "NM",
    "RM": "RM",
    "RAPID": "RM",
    "RAPID METABOLIZER": "RM",
    "INCREASED FUNCTION": "RM",
    "METABOLIZADOR RAPIDO": "RM",
    "METABOLIZADOR RÁPIDO": "RM",
    "UM": "UM",
    "ULTRARAPID": "UM",
    "ULTRARAPID METABOLIZER": "UM",
    "ULTRA-RAPID METABOLIZER": "UM",
    "METABOLIZADOR ULTRARRAPIDO": "UM",
    "METABOLIZADOR ULTRARRÁPIDO": "UM",
    "METABOLIZADOR ULTRARAPIDO": "UM",
    "POS": "POS",
    "POSITIVE": "POS",
    "POSITIVO": "POS",
    "PRESENT": "POS",
    "PRESENTE": "POS",
    "CARRIER": "POS",
    "PORTADOR": "POS",
    "DETECTED": "POS",
    "DETECTADO": "POS",
    "NEG": "NEG",
    "NEGATIVE": "NEG",
    "NEGATIVO": "NEG",
    "ABSENT": "NEG",
    "AUSENTE": "NEG",
    "NON-CARRIER": "NEG",
    "NO PORTADOR": "NEG",
    "NOT DETECTED": "NEG",
    "NO DETECTADO": "NEG",
    "HIGH": "HIGH",
    "HIGH SENSITIVITY": "HIGH",
    "ALTA SENSIBILIDAD": "HIGH",
    "ALTA SENSIBILIDADE": "HIGH",
}


def normalize_pgx_gene(raw: str) -> str:
    clean = re.sub(r"\s+", " ", (raw or "").strip().upper())
    return GENE_ALIASES.get(clean, clean)


def normalize_pgx_phenotype(gene: str, raw: str | None) -> str | None:
    if not raw:
        return None
    g = normalize_pgx_gene(gene)
    token = re.sub(r"\s+", " ", raw.strip().upper())
    code = PHENOTYPE_TEXT_MAP.get(token)
    if code is None:
        return None
    # Biological canonicalization: CYP3A5 expressers use NM (*1/*1), IM (*1/*3), PM (*3/*3)
    if g == "CYP3A5" and code in ("RM", "UM"):
        return "NM"
    # VKORC1 uses HIGH (A/A), IM (G/A), NM (G/G)
    if g == "VKORC1" and code == "PM":
        return "HIGH"
    # Binary carrier genes
    if g in ("HLA-B*57:01", "HLA-B*15:02", "HLA-A*31:01", "HLA-B*58:01", "MT-RNR1", "POLG", "CFTR", "F5"):
        if code in ("PM", "HIGH"):
            return "POS"
        if code == "NM":
            return "NEG"
    return code


# ---------------------------------------------------------------------------
# 2. Clean-Room CPIC (CC0) Allele Function & Diplotype -> Phenotype Lookup
# ---------------------------------------------------------------------------
# Allele functional classes for discrete CPIC genes:
# "norm" | "dec" | "no" | "inc"
_CYP2C19_ALLELES: dict[str, str] = {
    "*1": "norm", "*38": "norm",
    "*2": "no", "*3": "no", "*4": "no", "*5": "no", "*6": "no", "*7": "no", "*8": "no", "*35": "no",
    "*9": "dec", "*10": "dec", "*16": "dec", "*19": "dec", "*26": "dec",
    "*17": "inc",
}

# CYP2D6 CPIC 2019 consensus Activity Score values (*10 = 0.25!)
_CYP2D6_ALLELE_AS: dict[str, float] = {
    "*1": 1.0, "*2": 1.0, "*33": 1.0, "*35": 1.0, "*45": 1.0, "*46": 1.0,
    "*9": 0.5, "*17": 0.5, "*29": 0.5, "*41": 0.5, "*59": 0.5,
    "*10": 0.25,
    "*3": 0.0, "*4": 0.0, "*5": 0.0, "*6": 0.0, "*7": 0.0, "*8": 0.0,
    "*11": 0.0, "*12": 0.0, "*14": 0.0, "*15": 0.0, "*18": 0.0, "*19": 0.0,
    "*20": 0.0, "*21": 0.0, "*36": 0.0, "*38": 0.0, "*40": 0.0, "*42": 0.0,
    "*44": 0.0, "*56": 0.0, "*68": 0.0,
}

# CYP2C9 CPIC 2020 Activity Score values
_CYP2C9_ALLELE_AS: dict[str, float] = {
    "*1": 1.0,
    "*2": 0.5, "*5": 0.5, "*8": 0.5, "*11": 0.5,
    "*3": 0.0, "*6": 0.0, "*13": 0.0,
}

_CYP2B6_ALLELES: dict[str, str] = {
    "*1": "norm", "*2": "norm", "*5": "norm",
    "*6": "dec", "*7": "dec", "*9": "dec", "*16": "dec", "*26": "dec", "*38": "dec",
    "*18": "no", "*28": "no",
    "*4": "inc", "*22": "inc",
}

_CYP3A5_ALLELES: dict[str, str] = {
    "*1": "norm",
    "*3": "no", "*6": "no", "*7": "no",
}

_CYP3A4_ALLELES: dict[str, str] = {
    "*1": "norm", "*1B": "norm",
    "*22": "dec",
    "*20": "no", "*26": "no",
}

_SLCO1B1_ALLELES: dict[str, str] = {
    "*1": "norm", "*1A": "norm", "*1B": "norm", "*14": "norm", "*37": "norm",
    "*5": "dec", "*15": "dec", "*17": "dec", "*23": "dec", "*31": "dec",
}

_TPMT_ALLELES: dict[str, str] = {
    "*1": "norm",
    "*2": "no", "*3A": "no", "*3B": "no", "*3C": "no", "*4": "no", "*11": "no", "*29": "no",
}

_NUDT15_ALLELES: dict[str, str] = {
    "*1": "norm",
    "*2": "no", "*3": "no", "*9": "no",
    "*4": "dec", "*5": "dec", "*6": "dec",
}

_UGT1A1_ALLELES: dict[str, str] = {
    "*1": "norm", "*36": "norm",
    "*6": "dec", "*28": "dec", "*37": "dec", "*80": "dec",
}

_DPYD_ALLELE_AS: dict[str, float] = {
    "*1": 1.0, "REF": 1.0, "NORMAL": 1.0, "WT": 1.0,
    "*2A": 0.0, "C.1905+1G>A": 0.0, "RS3918290": 0.0,
    "*13": 0.0, "C.1679T>G": 0.0, "RS55886062": 0.0,
    "C.2846A>T": 0.5, "RS67376798": 0.5,
    "HAPB3": 0.5, "C.1129-5923C>G": 0.5, "C.1236G>A": 0.5, "RS75017182": 0.5, "RS56038477": 0.5,
}

_NAT2_ALLELES: dict[str, str] = {
    "*4": "norm", "*12": "norm", "*13": "norm",
    "*5": "no", "*6": "no", "*7": "no", "*14": "no",
}

_CYP4F2_ALLELES: dict[str, str] = {
    "*1": "norm",
    "*3": "inc",  # *3 (V433M) reduces VK1 catabolism -> higher warfarin requirement
}

_CYP2D6_DUP_RE = re.compile(r"^(\*\d+)[Xx](\d+|N)$")


def _parse_cyp2d6_allele_score(allele: str) -> tuple[float | None, bool]:
    a = allele.strip().upper()
    m = _CYP2D6_DUP_RE.match(a)
    if m:
        base = m.group(1)
        mult_raw = m.group(2)
        base_score = _CYP2D6_ALLELE_AS.get(base)
        if base_score is None:
            return None, True
        mult = 2 if mult_raw == "N" else max(2, min(6, int(mult_raw)))
        return base_score * mult, True
    return _CYP2D6_ALLELE_AS.get(a), False


def _split_diplotype(raw: str) -> tuple[str, str] | None:
    cleaned = re.sub(r"\s+", "", (raw or "").strip().upper())
    if "/" not in cleaned:
        return None
    parts = cleaned.split("/")
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return None
    return parts[0], parts[1]


def resolve_diplotype_to_phenotype(gene: str, diplotype: str) -> DiplotypeResolution | None:
    """Deterministic, order-symmetric CPIC (CC0) bibliographic lookup.

    Returns None for any unknown or unlisted allele (NEVER silently defaults to NM!).
    """
    g = normalize_pgx_gene(gene)
    raw = (diplotype or "").strip()
    if not raw:
        return None
    up = re.sub(r"\s+", " ", raw.upper())

    # 1. Binary carrier genes (HLA-*, MT-RNR1, POLG, CFTR, F5)
    if g in ("HLA-B*57:01", "HLA-B*15:02", "HLA-A*31:01", "HLA-B*58:01", "MT-RNR1", "POLG", "CFTR", "F5"):
        if any(k in up for k in ("POS", "PRESENT", "CARRIER", "PORTADOR", "HETERO", "HOMO", "M.1555", "M.1494", "M.1095", "F508DEL", "G551D", "R506Q", "RS6025")):
            return DiplotypeResolution(g, raw, "POS", None, f"CPIC (CC0) / FDA / AEMPS {g}")
        if any(k in up for k in ("NEG", "ABSENT", "AUSENT", "NON-CARRIER", "NO PORTADOR", "NOT DETECTED", "WT/WT", "REF/REF")):
            return DiplotypeResolution(g, raw, "NEG", None, f"CPIC (CC0) / FDA / AEMPS {g}")
        return None

    # 2. VKORC1 rs9923231 (-1639G>A; plus-strand C/T equivalent)
    if g == "VKORC1":
        cleaned_vk = up.replace("RS9923231", "").replace("-1639G>A", "").replace("-1639", "")
        pair = _split_diplotype(cleaned_vk)
        if pair:
            s = tuple(sorted(pair))
            if s in (("A", "A"), ("T", "T")):
                return DiplotypeResolution(g, f"{pair[0]}/{pair[1]}", "HIGH", None, "CPIC Warfarin (CC0) · rs9923231")
            if s in (("A", "G"), ("C", "T")):
                return DiplotypeResolution(g, f"{pair[0]}/{pair[1]}", "IM", None, "CPIC Warfarin (CC0) · rs9923231")
            if s in (("G", "G"), ("C", "C")):
                return DiplotypeResolution(g, f"{pair[0]}/{pair[1]}", "NM", None, "CPIC Warfarin (CC0) · rs9923231")
        return None

    # 3. ABCG2 rs2231142 (c.421C>A; plus-strand G/T equivalent)
    if g == "ABCG2":
        cleaned_ab = up.replace("RS2231142", "").replace("C.421C>A", "").replace("C.421", "")
        pair = _split_diplotype(cleaned_ab)
        if pair:
            s = tuple(sorted(pair))
            if s in (("A", "A"), ("T", "T")):
                return DiplotypeResolution(g, f"{pair[0]}/{pair[1]}", "PM", None, "CPIC Statins 2022 (CC0) · rs2231142")
            if s in (("A", "C"), ("G", "T")):
                return DiplotypeResolution(g, f"{pair[0]}/{pair[1]}", "IM", None, "CPIC Statins 2022 (CC0) · rs2231142")
            if s in (("C", "C"), ("G", "G")):
                return DiplotypeResolution(g, f"{pair[0]}/{pair[1]}", "NM", None, "CPIC Statins 2022 (CC0) · rs2231142")
        return None

    # 4. SLCO1B1 rs4149056 nucleotide shorthand (T/T, T/C, C/C) OR star alleles (*1/*5, *5/*5, *15/*15)
    if g == "SLCO1B1":
        cleaned_sl = up.replace("RS4149056", "").replace("C.521T>C", "").replace("C.521", "")
        pair = _split_diplotype(cleaned_sl)
        if pair:
            if pair[0] in ("T", "C") and pair[1] in ("T", "C"):
                s = tuple(sorted(pair))
                if s == ("C", "C"):
                    return DiplotypeResolution(g, "C/C", "PM", None, "CPIC Statins 2022 (CC0) · rs4149056")
                if s == ("C", "T"):
                    return DiplotypeResolution(g, "T/C", "IM", None, "CPIC Statins 2022 (CC0) · rs4149056")
                return DiplotypeResolution(g, "T/T", "NM", None, "CPIC Statins 2022 (CC0) · rs4149056")
            f1 = _SLCO1B1_ALLELES.get(pair[0])
            f2 = _SLCO1B1_ALLELES.get(pair[1])
            if f1 and f2:
                dec_cnt = int(f1 == "dec") + int(f2 == "dec")
                pheno = "PM" if dec_cnt == 2 else ("IM" if dec_cnt == 1 else "NM")
                return DiplotypeResolution(g, "/".join(sorted(pair)), pheno, None, "CPIC Statins 2022 (CC0)")
        return None

    pair = _split_diplotype(up)
    if not pair:
        return None
    a1, a2 = pair
    norm_dip = "/".join(sorted((a1, a2)))

    # 5. CYP2D6 (CPIC 2019 consensus Activity Score)
    if g == "CYP2D6":
        s1, dup1 = _parse_cyp2d6_allele_score(a1)
        s2, dup2 = _parse_cyp2d6_allele_score(a2)
        if s1 is None or s2 is None:
            return None
        total = round(s1 + s2, 2)
        if total == 0.0:
            pheno = "PM"
        elif total <= 1.0:
            pheno = "IM"
        elif total <= 2.25:
            pheno = "NM"
        else:
            pheno = "UM"
        caveat = (
            "Nota CPIC: duplicaciones (xN) o híbridos de CYP2D6 dependen del ensayo del laboratorio; priorizar el fenotipo validado en el informe."
            if (dup1 or dup2)
            else None
        )
        return DiplotypeResolution(g, norm_dip, pheno, total, "CPIC CYP2D6 Consensus 2019 (CC0)", caveat)

    # 6. CYP2C19 (CPIC functional pair — *2/*17 -> IM!)
    if g == "CYP2C19":
        f1 = _CYP2C19_ALLELES.get(a1)
        f2 = _CYP2C19_ALLELES.get(a2)
        if not f1 or not f2:
            return None
        fs = tuple(sorted((f1, f2)))
        if fs == ("no", "no") or fs == ("dec", "no"):
            pheno = "PM"
        elif "no" in fs or "dec" in fs:
            pheno = "IM"
        elif fs == ("norm", "norm"):
            pheno = "NM"
        elif fs == ("inc", "norm"):
            pheno = "RM"
        elif fs == ("inc", "inc"):
            pheno = "UM"
        else:
            return None
        return DiplotypeResolution(g, norm_dip, pheno, None, "CPIC CYP2C19 (CC0)")

    # 7. CYP2C9 (CPIC 2020 Activity Score: 0–0.5 = PM, 1.0–1.5 = IM, 2.0 = NM)
    if g == "CYP2C9":
        s1 = _CYP2C9_ALLELE_AS.get(a1)
        s2 = _CYP2C9_ALLELE_AS.get(a2)
        if s1 is None or s2 is None:
            return None
        total = round(s1 + s2, 2)
        pheno = "PM" if total <= 0.5 else ("IM" if total < 2.0 else "NM")
        return DiplotypeResolution(g, norm_dip, pheno, total, "CPIC CYP2C9 2020 (CC0)")

    # 8. DPYD (CPIC Activity Score: 0–0.5 = PM, 1.0–1.5 = IM, 2.0 = NM)
    if g == "DPYD":
        s1 = _DPYD_ALLELE_AS.get(a1)
        s2 = _DPYD_ALLELE_AS.get(a2)
        if s1 is None or s2 is None:
            return None
        total = round(s1 + s2, 2)
        pheno = "PM" if total <= 0.5 else ("IM" if total < 2.0 else "NM")
        return DiplotypeResolution(g, norm_dip, pheno, total, "CPIC DPYD Fluoropyrimidines (CC0)")

    # 9. CYP2B6
    if g == "CYP2B6":
        f1 = _CYP2B6_ALLELES.get(a1)
        f2 = _CYP2B6_ALLELES.get(a2)
        if not f1 or not f2:
            return None
        fs = tuple(sorted((f1, f2)))
        if fs in (("no", "no"), ("dec", "no"), ("dec", "dec")):
            pheno = "PM"
        elif "no" in fs or "dec" in fs:
            pheno = "IM"
        elif fs == ("norm", "norm"):
            pheno = "NM"
        elif fs == ("inc", "norm"):
            pheno = "RM"
        else:
            pheno = "UM"
        return DiplotypeResolution(g, norm_dip, pheno, None, "CPIC CYP2B6 (CC0)")

    # 10. CYP3A5
    if g == "CYP3A5":
        f1 = _CYP3A5_ALLELES.get(a1)
        f2 = _CYP3A5_ALLELES.get(a2)
        if not f1 or not f2:
            return None
        no_cnt = int(f1 == "no") + int(f2 == "no")
        pheno = "PM" if no_cnt == 2 else ("IM" if no_cnt == 1 else "NM")
        return DiplotypeResolution(g, norm_dip, pheno, None, "CPIC CYP3A5 Tacrolimus (CC0)")

    # 11. CYP3A4
    if g == "CYP3A4":
        f1 = _CYP3A4_ALLELES.get(a1)
        f2 = _CYP3A4_ALLELES.get(a2)
        if not f1 or not f2:
            return None
        bad = int(f1 in ("dec", "no")) + int(f2 in ("dec", "no"))
        pheno = "PM" if bad == 2 else ("IM" if bad == 1 else "NM")
        return DiplotypeResolution(g, norm_dip, pheno, None, "AEMPS MUH 16/2024 CYP3A4")

    # 12. TPMT / NUDT15 / UGT1A1 / NAT2 / CYP4F2
    simple_tables = {
        "TPMT": (_TPMT_ALLELES, "CPIC Thiopurines (CC0)"),
        "NUDT15": (_NUDT15_ALLELES, "CPIC Thiopurines NUDT15 (CC0)"),
        "UGT1A1": (_UGT1A1_ALLELES, "CPIC / FDA UGT1A1 (CC0)"),
        "NAT2": (_NAT2_ALLELES, "FDA / AEMPS NAT2"),
        "CYP4F2": (_CYP4F2_ALLELES, "CPIC Warfarin CYP4F2 (CC0)"),
    }
    if g in simple_tables:
        tbl, cit = simple_tables[g]
        f1 = tbl.get(a1)
        f2 = tbl.get(a2)
        if not f1 or not f2:
            return None
        if g == "CYP4F2":
            inc_cnt = int(f1 == "inc") + int(f2 == "inc")
            pheno = "RM" if inc_cnt >= 1 else "NM"
            return DiplotypeResolution(g, norm_dip, pheno, None, cit)
        bad = int(f1 in ("no", "dec")) + int(f2 in ("no", "dec"))
        pheno = "PM" if bad == 2 else ("IM" if bad == 1 else "NM")
        return DiplotypeResolution(g, norm_dip, pheno, None, cit)

    return None


# ---------------------------------------------------------------------------
# 3. Anti-Pseudoscience Commercial Panel Genes (CPIC Level C/D — Informational Only)
# ---------------------------------------------------------------------------
NON_ACTIONABLE_COMMERCIAL_GENES: dict[str, dict[str, str]] = {
    "MTHFR": {
        "es": "MTHFR no cuenta con respaldo CPIC (Nivel C/D) ni FDA para modificar recetas de antidepresivos o anticoagulantes por sí solo.",
        "en": "MTHFR lacks CPIC (Level C/D) or FDA actionable evidence to alter antidepressant or anticoagulant prescriptions on its own.",
        "pt": "MTHFR não possui respaldo CPIC (Nível C/D) ou FDA para alterar receitas apenas por este marcador.",
    },
    "COMT": {
        "es": "COMT es un marcador CPIC Nivel C/D sin evidencia clínica suficiente para modificar pautas analgésicas o psiquiátricas de forma aislada.",
        "en": "COMT is a CPIC Level C/D marker without sufficient evidence to change pain or psychiatric prescribing on its own.",
        "pt": "COMT é marcador CPIC Nível C/D sem evidência clínica suficiente para mudar condutas isoladamente.",
    },
    "SLC6A4": {
        "es": "SLC6A4 (transportador de serotonina) no tiene recomendación accionable en CPIC 2023 ISRS (Nivel C/D).",
        "en": "SLC6A4 (serotonin transporter) has no actionable recommendation in the 2023 CPIC SSRI guideline (Level C/D).",
        "pt": "SLC6A4 não possui recomendação acionável na diretriz CPIC 2023 de ISRS (Nível C/D).",
    },
    "HTR2A": {
        "es": "HTR2A es un marcador exploratorio (CPIC Nivel C/D) sin indicación de ajuste terapéutico aislado.",
        "en": "HTR2A is an exploratory marker (CPIC Level C/D) without standalone prescribing recommendations.",
        "pt": "HTR2A é marcador exploratório (CPIC Nível C/D) sem indicação de ajuste terapêutico isolado.",
    },
    "OPRM1": {
        "es": "OPRM1 fue revisado por CPIC Opioides (Nivel C): no respalda modificar dosis de opioides únicamente por este gen.",
        "en": "OPRM1 was reviewed by CPIC Opioids (Level C): it does not support altering opioid dosing based on this gene alone.",
        "pt": "OPRM1 foi revisado pelo CPIC Opioides (Nível C): não embasa alteração de dose isoladamente.",
    },
    "DRD2": {
        "es": "DRD2 carece de evidencia CPIC accionable (Nivel C/D) para cambiar antipsicóticos por sí solo.",
        "en": "DRD2 lacks actionable CPIC evidence (Level C/D) to alter antipsychotic therapy on its own.",
        "pt": "DRD2 não possui evidência CPIC acionável (Nível C/D) para modificar antipsicóticos isoladamente.",
    },
}


# ---------------------------------------------------------------------------
# 4. Pair-Level Mandatory Pre-Rx Test Flags (includes CYP mandatory tests!)
# ---------------------------------------------------------------------------
MANDATORY_PRE_RX_PAIRS: set[tuple[str, str]] = {
    ("siponimod", "CYP2C9"),
    ("mavacamten", "CYP2C19"),
    ("eliglustat", "CYP2D6"),
    ("pimozide", "CYP2D6"),
    ("tetrabenazine", "CYP2D6"),
    ("valproic acid", "POLG"),
    ("flucytosine", "DPYD"),
    ("ivacaftor", "CFTR"),
    ("elexacaftor", "CFTR"),
    ("tezacaftor", "CFTR"),
}


# ---------------------------------------------------------------------------
# 5. Expanded Actionable CPIC Level A + Mandatory FDA / AEMPS MUH 16/2024 Pairs
#    (100% drugs ALREADY in the 1,006-INN Cube!)
# ---------------------------------------------------------------------------
def build_extra_cpic_pairs_v2210(CuratedCpicPair: type) -> list:
    return [
        # --- 12 MISSING CPIC LEVEL A PAIRS (ALL ALREADY IN CUBE) ---
        CuratedCpicPair(
            drug_inn_en="nortriptyline",
            gene="CYP2D6",
            cpic_level="A",
            clinical_severity="high_impact",
            guideline_name="CPIC Guideline for CYP2D6/CYP2C19 and Tricyclic Antidepressants (2017)",
            guideline_url="https://cpicpgx.org/guidelines/guideline-for-tricyclic-antidepressants-and-cyp2d6-and-cyp2c19/",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal", "UM": "efficacy_loss"},
            actionable_phenotypes=("PM", "IM", "UM"),
            patient_note_efficacy_es="Un {eff_pct:.1f}% (CYP2D6 ultrarrápido) elimina nortriptilina muy rápido y puede perder eficacia analgésica o antidepresiva.",
            patient_note_exposure_es="Cerca de un {exp_pct:.1f}% (lento/intermedio CYP2D6) acumula nortriptilina con mayor riesgo de mareos, boca seca o arritmias; las guías CPIC sugieren ajuste o alternativa.",
            clinical_summary_es="CPIC Nivel A CYP2D6: en UM y PM evitar nortriptilina o valorar reducción 50% en PM con TDM; en IM reducir dosis inicial ~25%.",
        ),
        CuratedCpicPair(
            drug_inn_en="fluvoxamine",
            gene="CYP2D6",
            cpic_level="A",
            clinical_severity="high_impact",
            guideline_name="CPIC Guideline for CYP2D6, CYP2C19, CYP2B6 and SSRIs (2023)",
            guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-ssri-and-snri-antidepressants/",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "UM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="Un {exp_pct:.1f}% (CYP2D6 lento) elimina fluvoxamina más despacio, aumentando náuseas, insomnio o temblor al inicio.",
            clinical_summary_es="CPIC 2023 Nivel A CYP2D6: en PM considerar reducción 25–50% de dosis inicial y titulación lenta o elegir ISRS alternativo no metabolizado por CYP2D6.",
        ),
        CuratedCpicPair(
            drug_inn_en="sertraline",
            gene="CYP2B6",
            cpic_level="A",
            clinical_severity="moderate",
            guideline_name="CPIC Guideline for CYP2D6, CYP2C19, CYP2B6 and SSRIs (2023)",
            guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-ssri-and-snri-antidepressants/",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal", "RM": "normal", "UM": "normal"},
            actionable_phenotypes=("PM", "IM"),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En la actualización CPIC 2023, las variantes lentas de CYP2B6 (~{exp_pct:.1f}% en tu población) pueden elevar la exposición de sertralina, sobre todo si coinciden con CYP2C19 lento.",
            clinical_summary_es="CPIC 2023 Nivel A (doble gen CYP2B6 + CYP2C19): en CYP2B6 PM considerar menor dosis inicial y titulación lenta o alternativa no CYP2B6.",
        ),
        CuratedCpicPair(
            drug_inn_en="dexlansoprazole",
            gene="CYP2C19",
            cpic_level="A",
            clinical_severity="high_impact",
            guideline_name="CPIC Guideline for CYP2C19 and Proton Pump Inhibitors (2021)",
            guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-proton-pump-inhibitors-and-cyp2c19/",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal", "RM": "efficacy_loss", "UM": "efficacy_loss"},
            actionable_phenotypes=("UM", "RM", "PM", "IM"),
            patient_note_efficacy_es="Un {eff_pct:.1f}% (CYP2C19 rápido/ultrarrápido) elimina dexlansoprazol más rápido pudiendo reducir el alivio en esofagitis erosiva o H. pylori.",
            patient_note_exposure_es="Un {exp_pct:.1f}% (CYP2C19 lento/intermedio) mantiene niveles mayores en uso crónico (>12 semanas), donde CPIC sugiere valorar reducción de dosis.",
            clinical_summary_es="CPIC Nivel A CYP2C19 (2021): en UM aumentar dosis o preferir rabeprazol/P-CAB; en PM/IM en tratamiento crónico >12 sem valorar reducción del 50%.",
        ),
        CuratedCpicPair(
            drug_inn_en="lovastatin",
            gene="SLCO1B1",
            cpic_level="A",
            clinical_severity="high_impact",
            guideline_name="CPIC Guideline for Statins and SLCO1B1, ABCG2, CYP2C9 (2022)",
            guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-statins/",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
            actionable_phenotypes=("PM", "IM"),
            patient_note_efficacy_es="",
            patient_note_exposure_es="Un {exp_pct:.1f}% tiene transporte hepático SLCO1B1 más lento, aumentando la exposición muscular a lovastatina y el riesgo de mialgias.",
            clinical_summary_es="CPIC Estatinas 2022 Nivel A: en SLCO1B1 función disminuida o pobre evitar lovastatina (o limitar a ≤20 mg) y preferir estatina alternativa (pravastatina/rosuvastatina/fluvastatina).",
        ),
        CuratedCpicPair(
            drug_inn_en="flurbiprofen",
            gene="CYP2C9",
            cpic_level="A",
            clinical_severity="high_impact",
            guideline_name="CPIC Guideline for CYP2C9 and Nonsteroidal Anti-Inflammatory Drugs (2020)",
            guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-nsaids-based-on-cyp2c9-genotype/",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
            actionable_phenotypes=("PM", "IM"),
            patient_note_efficacy_es="",
            patient_note_exposure_es="Alrededor de un {exp_pct:.1f}% (CYP2C9 lento/intermedio) elimina flurbiprofeno más lento, aumentando el riesgo gástrico y renal en uso sistémico.",
            clinical_summary_es="CPIC AINE 2020 Nivel A: en CYP2C9 PM iniciar con 25–50% de la dosis mínima o elegir AINE no CYP2C9 (naproxeno) / alternativa; en IM usar dosis mínima eficaz breve.",
        ),
        CuratedCpicPair(
            drug_inn_en="tenoxicam",
            gene="CYP2C9",
            cpic_level="A",
            clinical_severity="high_impact",
            guideline_name="CPIC Guideline for CYP2C9 and Nonsteroidal Anti-Inflammatory Drugs (2020)",
            guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-nsaids-based-on-cyp2c9-genotype/",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
            actionable_phenotypes=("PM", "IM"),
            patient_note_efficacy_es="",
            patient_note_exposure_es="Tenoxicam ya tiene vida media muy larga; en variantes lentas CYP2C9 (~{exp_pct:.1f}%) puede acumularse días y elevar el riesgo de sangrado digestivo.",
            clinical_summary_es="CPIC AINE 2020 Nivel A: en CYP2C9 PM e IM (AS ≤1.0) evitar tenoxicam y seleccionar analgesia alternativa no dependiente de CYP2C9.",
        ),
        CuratedCpicPair(
            drug_inn_en="warfarin",
            gene="CYP4F2",
            cpic_level="A",
            clinical_severity="moderate",
            guideline_name="CPIC Guideline for Pharmacogenetics-Guided Warfarin Dosing (2017)",
            guideline_url="https://cpicpgx.org/guidelines/guideline-for-warfarin-and-cyp2c9-and-vkorc1/",
            risk_by_phenotype={"RM": "efficacy_loss", "NM": "normal"},
            actionable_phenotypes=("RM",),
            patient_note_efficacy_es="La variante CYP4F2*3 (~{eff_pct:.1f}% en tu población) se asocia a un requerimiento ligeramente mayor (~5–10%) de warfarina, complementando a CYP2C9 y VKORC1.",
            patient_note_exposure_es="",
            clinical_summary_es="CPIC Warfarina 2017 Nivel A: portadores CYP4F2*3 suelen requerir ~5–10% más dosis semanal (guiar siempre con INR y nunca usar calculadoras automatizadas fuera de protocolo clínico).",
        ),
        CuratedCpicPair(
            drug_inn_en="ivacaftor",
            gene="CFTR",
            cpic_level="A",
            clinical_severity="high_impact",
            guideline_name="CPIC Guideline for Ivacaftor / CFTR Modulators & FDA/AEMPS MUH 16/2024",
            guideline_url="https://cpicpgx.org/guidelines/guideline-for-ivacaftor-and-cftr/",
            risk_by_phenotype={"POS": "normal", "NEG": "efficacy_loss"},
            actionable_phenotypes=("NEG",),
            patient_note_efficacy_es="Ivacaftor funciona únicamente cuando existe una variante genética CFTR sensible confirmada por estudio molecular.",
            patient_note_exposure_es="",
            clinical_summary_es="CPIC Nivel A / AEMPS MUH 16/2024: imprescindible confirmar variante CFTR respondedora en ficha técnica antes de iniciar moduladores CFTR.",
        ),
        CuratedCpicPair(
            drug_inn_en="elexacaftor",
            gene="CFTR",
            cpic_level="A",
            clinical_severity="high_impact",
            guideline_name="CPIC / FDA & AEMPS MUH 16/2024 (Elexacaftor · CFTR)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"POS": "normal", "NEG": "efficacy_loss"},
            actionable_phenotypes=("NEG",),
            patient_note_efficacy_es="La triple terapia con elexacaftor exige al menos una variante CFTR respondedora (ej. F508del) confirmada en estudio genético.",
            patient_note_exposure_es="",
            clinical_summary_es="FDA Sec 1 / AEMPS MUH 16/2024: verificar genotipo CFTR (F508del u otra mutación aprobada) antes de iniciar elexacaftor/tezacaftor/ivacaftor.",
        ),
        CuratedCpicPair(
            drug_inn_en="tezacaftor",
            gene="CFTR",
            cpic_level="A",
            clinical_severity="high_impact",
            guideline_name="CPIC / FDA & AEMPS MUH 16/2024 (Tezacaftor · CFTR)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"POS": "normal", "NEG": "efficacy_loss"},
            actionable_phenotypes=("NEG",),
            patient_note_efficacy_es="Tezacaftor requiere confirmar una variante CFTR sensible en estudio genético de fibrosis quística.",
            patient_note_exposure_es="",
            clinical_summary_es="FDA Sec 1 / AEMPS MUH 16/2024: confirmar variante CFTR respondedora previa a inicio.",
        ),
        CuratedCpicPair(
            drug_inn_en="neomycin",
            gene="MT-RNR1",
            cpic_level="A",
            clinical_severity="fatal_toxicity",
            guideline_name="CPIC Guideline for Aminoglycosides and MT-RNR1 (2021)",
            guideline_url="https://cpicpgx.org/guidelines/cpic-guideline-for-aminoglycosides-and-mt-rnr1/",
            risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
            actionable_phenotypes=("POS",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En portadores de variantes mitocondriales MT-RNR1 (~{exp_pct:.2f}%), los aminoglucósidos sistémicos/orales absorbidos conllevan riesgo alto de pérdida auditiva (mínimo riesgo en uso tópico puntual sobre piel intacta).",
            clinical_summary_es="CPIC Nivel A MT-RNR1 (2021): evitar administración sistémica u oral prolongada de neomicina en portadores MT-RNR1.",
        ),
        # --- HIGH-PRIORITY MANDATORY / FDA SEC 1 / AEMPS MUH 16/2024 PAIRS ---
        CuratedCpicPair(
            drug_inn_en="valproic acid",
            gene="POLG",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="fatal_toxicity",
            guideline_name="FDA Boxed Warning / Table of PGx Sec 1 & AEMPS MUH 16/2024 (Valproato · POLG)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
            actionable_phenotypes=("POS",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En personas con trastorno mitocondrial asociado al gen POLG, ácido valproico conlleva riesgo grave de insuficiencia hepática aguda.",
            clinical_summary_es="CONTRAINDICADO (FDA Boxed Warning / AEMPS MUH 16/2024): evitar ácido valproico en portadores de mutaciones patogénicas POLG (y sospecha clínica en niños <2 años).",
        ),
        CuratedCpicPair(
            drug_inn_en="flucytosine",
            gene="DPYD",
            cpic_level="EMA/AEMPS",
            clinical_severity="fatal_toxicity",
            guideline_name="EMA / AEMPS MUH 16/2024 (Flucitosina · Deficiencia DPD/DPYD)",
            guideline_url="https://www.aemps.gob.es/",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal"},
            actionable_phenotypes=("PM", "IM"),
            patient_note_efficacy_es="",
            patient_note_exposure_es="Flucitosina se transforma parcialmente en 5-fluorouracilo; en deficiencia de la enzima DPD/DPYD existe alto riesgo de toxicidad hematológica y digestiva grave.",
            clinical_summary_es="EMA / AEMPS MUH 16/2024: flucitosina contraindicada en deficiencia completa de DPD (DPYD PM); valorar alternativa antifúngica o vigilancia estrecha en IM.",
        ),
        CuratedCpicPair(
            drug_inn_en="aripiprazole",
            gene="CYP2D6",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="high_impact",
            guideline_name="FDA Table of PGx Sec 1 & AEMPS MUH 16/2024 (Aripiprazol · CYP2D6)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "UM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En personas con metabolismo lento CYP2D6 (~{exp_pct:.1f}%), aripiprazol se acumula más, elevando inquietud (acatisia) o somnolencia.",
            clinical_summary_es="FDA Sec 1 / AEMPS MUH 16/2024: en CYP2D6 PM administrar el 50% de la dosis habitual (y 25% si además recibe un inhibidor potente CYP3A4).",
        ),
        CuratedCpicPair(
            drug_inn_en="valbenazine",
            gene="CYP2D6",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="high_impact",
            guideline_name="FDA Table of PGx Sec 1 (Valbenazina · CYP2D6)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "UM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En metabolismo lento CYP2D6 (~{exp_pct:.1f}%), valbenazina alcanza niveles mayores con mayor riesgo de somnolencia o prolongación QTc.",
            clinical_summary_es="FDA SPL / Table of PGx Sec 1: en CYP2D6 PM limitar valbenazina a 40 mg/día (dosis reducida) y vigilar ECG QTc.",
        ),
        CuratedCpicPair(
            drug_inn_en="pitolisant",
            gene="CYP2D6",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="high_impact",
            guideline_name="FDA Table of PGx Sec 1 & EMA EPAR (Pitolisant · CYP2D6)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "UM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En metabolismo lento CYP2D6 (~{exp_pct:.1f}%), pitolisant alcanza ~2× mayor exposición con más riesgo de insomnio, cefalea o QTc.",
            clinical_summary_es="FDA Sec 1 / EMA EPAR: en CYP2D6 PM la dosis máxima recomendada de pitolisant se reduce a la mitad (17,8 mg/día).",
        ),
        CuratedCpicPair(
            drug_inn_en="haloperidol",
            gene="CYP2D6",
            cpic_level="EMA/AEMPS",
            clinical_severity="high_impact",
            guideline_name="AEMPS MUH 16/2024 & EMA SmPC (Haloperidol · CYP2D6)",
            guideline_url="https://www.aemps.gob.es/",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "UM": "efficacy_loss"},
            actionable_phenotypes=("PM", "UM"),
            patient_note_efficacy_es="En metabolismo ultrarrápido CYP2D6 (~{eff_pct:.1f}%), haloperidol puede perder respuesta sintomática.",
            patient_note_exposure_es="En metabolismo lento CYP2D6 (~{exp_pct:.1f}%), haloperidol aumenta el riesgo de rigidez muscular, temblor o prolongación QTc.",
            clinical_summary_es="AEMPS MUH 16/2024: en CYP2D6 PM valorar reducción ~40–50% de dosis o antipsicótico alternativo con control ECG QTc; en UM valorar alternativa.",
        ),
        CuratedCpicPair(
            drug_inn_en="flecainide",
            gene="CYP2D6",
            cpic_level="EMA/AEMPS",
            clinical_severity="high_impact",
            guideline_name="AEMPS MUH 16/2024 & EMA SmPC (Flecainida · CYP2D6)",
            guideline_url="https://www.aemps.gob.es/",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "increased_exposure", "NM": "normal", "UM": "efficacy_loss"},
            actionable_phenotypes=("PM", "IM"),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En metabolismo lento/intermedio CYP2D6 (~{exp_pct:.1f}%), flecainida se acumula más, aumentando el riesgo proarrítmico y ensanchamiento del QRS.",
            clinical_summary_es="AEMPS MUH 16/2024: en CYP2D6 PM reducir dosis ~50% (y ~25% en IM) con control ECG estricto (QRS) o valorar antiarrítmico alternativo.",
        ),
        CuratedCpicPair(
            drug_inn_en="clozapine",
            gene="CYP2D6",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="moderate",
            guideline_name="FDA Table of PGx Sec 1 (Clozapina · CYP2D6)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "UM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En metabolismo lento CYP2D6 (~{exp_pct:.1f}%), clozapina puede requerir dosis más bajas para evitar sedación o mareos marcados.",
            clinical_summary_es="FDA Table of PGx Sec 1: en CYP2D6 PM considerar reducción de dosis de clozapina y monitorizar concentraciones plasmáticas si disponible (recordar también papel clave de CYP1A2/tabaco).",
        ),
        CuratedCpicPair(
            drug_inn_en="metoclopramide",
            gene="CYP2D6",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="moderate",
            guideline_name="FDA Table of PGx Sec 1 (Metoclopramida · CYP2D6)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "UM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En metabolismo lento CYP2D6 (~{exp_pct:.1f}%), metoclopramida conlleva mayor riesgo de movimientos involuntarios o inquietud; usar dosis reducidas y solo pocos días.",
            clinical_summary_es="FDA Sec 1: en CYP2D6 PM reducir dosis máxima diaria de metoclopramida (≤15–30 mg/d según indicación) y limitar duración ≤5 días (AEMPS/EMA).",
        ),
        CuratedCpicPair(
            drug_inn_en="abrocitinib",
            gene="CYP2C19",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="high_impact",
            guideline_name="FDA Table of PGx Sec 1 & EMA EPAR (Abrocitinib · CYP2C19)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "RM": "normal", "UM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En metabolismo lento CYP2C19 (~{exp_pct:.1f}%), abrocitinib duplica su exposición en sangre y requiere iniciar con la mitad de la dosis.",
            clinical_summary_es="FDA Sec 1 / EMA EPAR: en CYP2C19 PM reducir dosis inicial de abrocitinib al 50% (50 mg/día; máx. 100 mg/día según respuesta).",
        ),
        CuratedCpicPair(
            drug_inn_en="brivaracetam",
            gene="CYP2C19",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="moderate",
            guideline_name="FDA Table of PGx Sec 1 (Brivaracetam · CYP2C19)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "RM": "normal", "UM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En metabolismo lento CYP2C19 (~{exp_pct:.1f}%), brivaracetam puede acumularse más produciendo somnolencia o mareos.",
            clinical_summary_es="FDA Table of PGx Sec 1: en CYP2C19 PM considerar reducción de dosis de brivaracetam si aparecen efectos adversos del SNC.",
        ),
        CuratedCpicPair(
            drug_inn_en="cilostazol",
            gene="CYP2C19",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="moderate",
            guideline_name="FDA Table of PGx Sec 1 (Cilostazol · CYP2C19)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal", "RM": "normal", "UM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En metabolismo lento CYP2C19 (~{exp_pct:.1f}%), cilostazol eleva sus niveles con mayor riesgo de cefalea intensa o palpitaciones.",
            clinical_summary_es="FDA Table of PGx Sec 1: en CYP2C19 PM considerar reducción de cilostazol a 50 mg cada 12 h.",
        ),
        CuratedCpicPair(
            drug_inn_en="flucloxacillin",
            gene="HLA-B*57:01",
            cpic_level="B",
            clinical_severity="high_impact",
            guideline_name="AEMPS MUH 16/2024 & CPIC Level B (Flucloxacilina · HLA-B*57:01)",
            guideline_url="https://www.aemps.gob.es/",
            risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
            actionable_phenotypes=("POS",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="Portadores de HLA-B*57:01 (~{exp_pct:.1f}%) tienen un riesgo marcadamente elevado de lesión hepática colestásica por flucloxacilina.",
            clinical_summary_es="AEMPS MUH 16/2024 / CPIC B: en portadores conocidos de HLA-B*57:01 preferir antibiótico antiestafilocócico alternativo (cefalexina/clindamicina) y vigilar perfil hepático.",
        ),
        CuratedCpicPair(
            drug_inn_en="lamotrigine",
            gene="HLA-B*15:02",
            cpic_level="B",
            clinical_severity="high_impact",
            guideline_name="FDA PGx Sec 2 & AEMPS MUH 16/2024 (Lamotrigina · HLA-B*15:02)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
            actionable_phenotypes=("POS",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En portadores de HLA-B*15:02 (especialmente ascendencia asiática oriental), lamotrigina se asocia a mayor riesgo de erupciones cutáneas graves (SJS/TEN).",
            clinical_summary_es="FDA / AEMPS: si HLA-B*15:02 positivo conocido, valorar antiepiléptico alternativo (levetiracetam) y respetar siempre titulación muy lenta.",
        ),
        CuratedCpicPair(
            drug_inn_en="eslicarbazepine",
            gene="HLA-B*15:02",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="fatal_toxicity",
            guideline_name="FDA SPL & EMA EPAR (Eslicarbazepina · HLA-B*15:02)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
            actionable_phenotypes=("POS",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="Al ser estructuralmente afín a carbamazepina/oxcarbazepina, en portadores HLA-B*15:02 existe riesgo grave de reacción cutánea severa (SJS/TEN).",
            clinical_summary_es="FDA SPL / EMA: evitar eslicarbazepina en portadores HLA-B*15:02 (preferir levetiracetam o lacosamida).",
        ),
        CuratedCpicPair(
            drug_inn_en="oral contraceptive",
            gene="F5",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="fatal_toxicity",
            guideline_name="OMS MEC Categoría 4 & AEMPS MUH 16/2024 (Estrógenos · Factor V Leiden F5)",
            guideline_url="https://www.aemps.gob.es/",
            risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
            actionable_phenotypes=("POS",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En portadoras de Factor V Leiden (F5), los anticonceptivos combinados con estrógeno multiplican seriamente el riesgo de trombosis venosa (coágulos); existen opciones muy seguras sin estrógeno.",
            clinical_summary_es="OMS MEC Categoría 4 / AEMPS MUH 16/2024: anticonceptivos combinados con estrógeno CONTRAINDICADOS en portadoras conocidas de Factor V Leiden (preferir solo progestágeno o DIU).",
        ),
        CuratedCpicPair(
            drug_inn_en="ethinyl estradiol",
            gene="F5",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="fatal_toxicity",
            guideline_name="OMS MEC Categoría 4 & AEMPS MUH 16/2024 (Etinilestradiol · Factor V Leiden F5)",
            guideline_url="https://www.aemps.gob.es/",
            risk_by_phenotype={"POS": "increased_exposure", "NEG": "normal"},
            actionable_phenotypes=("POS",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En portadoras de Factor V Leiden (F5), etinilestradiol aumenta de forma importante el riesgo de trombosis venosa; preferir métodos libres de estrógeno.",
            clinical_summary_es="OMS MEC Categoría 4 / AEMPS MUH 16/2024: evitar etinilestradiol en Factor V Leiden positivo; valorar anticoncepción solo progestágeno o DIU.",
        ),
        CuratedCpicPair(
            drug_inn_en="isoniazid",
            gene="NAT2",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="moderate",
            guideline_name="FDA Table of PGx Sec 2 & AEMPS MUH 16/2024 (Isoniazida · NAT2)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En acetiladores lentos NAT2 (~{exp_pct:.1f}%), isoniazida conlleva mayor riesgo de elevación de transaminasas hepáticas y hormigueo nervioso (reforzar vitamina B6).",
            clinical_summary_es="FDA Sec 2 / AEMPS: en NAT2 lento vigilar estrechamente perfil hepático y garantizar suplementación de piridoxina (vitamina B6).",
        ),
        CuratedCpicPair(
            drug_inn_en="hydralazine",
            gene="NAT2",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="moderate",
            guideline_name="FDA Table of PGx Sec 2 (Hidralazina · NAT2)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En acetiladores lentos NAT2 (~{exp_pct:.1f}%), hidralazina alcanza niveles mayores y eleva el riesgo de síndrome tipo lupus inducido por fármacos en dosis altas.",
            clinical_summary_es="FDA Sec 2: en NAT2 lento usar la menor dosis eficaz (evitar >200 mg/día crónico) y vigilar síntomas articulares o cutáneos.",
        ),
        CuratedCpicPair(
            drug_inn_en="sulfasalazine",
            gene="NAT2",
            cpic_level="FDA/AEMPS PGx",
            clinical_severity="moderate",
            guideline_name="FDA Table of PGx Sec 2 (Sulfasalazina · NAT2)",
            guideline_url="https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En acetiladores lentos NAT2 (~{exp_pct:.1f}%), sulfasalazina produce con mayor frecuencia intolerancia digestiva, cefalea o alteraciones en hemograma.",
            clinical_summary_es="FDA Sec 2: en NAT2 lento titular sulfasalazina gradualmente y mantener control de hemograma y perfil hepático.",
        ),
        CuratedCpicPair(
            drug_inn_en="quetiapine",
            gene="CYP3A4",
            cpic_level="EMA/AEMPS",
            clinical_severity="high_impact",
            guideline_name="AEMPS MUH 16/2024 (Quetiapina · CYP3A4*22)",
            guideline_url="https://www.aemps.gob.es/",
            risk_by_phenotype={"PM": "increased_exposure", "IM": "normal", "NM": "normal"},
            actionable_phenotypes=("PM",),
            patient_note_efficacy_es="",
            patient_note_exposure_es="En variantes muy lentas de CYP3A4 (*22/*22), quetiapina alcanza niveles marcadamente mayores con riesgo de sedación intensa o hipotensión ortostática.",
            clinical_summary_es="AEMPS MUH 16/2024: en CYP3A4 PM valorar reducción sustancial de dosis (~30% de la estándar) o alternativa antipsicótica no dependiente de CYP3A4.",
        ),
    ]


# ---------------------------------------------------------------------------
# 6. Structured PGx Action Guidance & Alternatives (ActionPlanBuilder + Posology!)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class PgxPairActionGuidance:
    recommended_action_code: Literal[
        "avoid_drug", "use_alternative", "reduce_dose", "increase_dose", "standard_dose_monitor"
    ]
    cpic_strength: Literal["strong", "moderate", "optional"]
    dose_guidance_es: str
    linked_lab_exam_ids: tuple[str, ...]
    posology_cap_multiplier: float | None = None  # e.g., 0.5 -> 50% ceiling note; 0.0 -> contraindicated
    options: tuple[dict, ...] = ()


def _opt(
    oid: str,
    action_type: str,
    target_es: str,
    label_es: str,
    rationale_es: str,
    *,
    public_friendly: bool = True,
    labs: list[str] | None = None,
    rep_en: str | None = None,
    rep_es: str | None = None,
    phenos: list[str] | None = None,
    grade: str = "CPIC Nivel A · Fuerte",
) -> dict:
    return {
        "option_id": oid,
        "action_type": action_type,
        "target_drug_es": target_es,
        "label_es": label_es,
        "rationale_es": rationale_es,
        "public_formulary_friendly": public_friendly,
        "monitoring_labs": labs or [],
        "replacement_drug_inn_en": rep_en,
        "replacement_drug_es": rep_es,
        "applicable_phenotypes": phenos or [],
        "evidence_grade_label_es": grade,
    }


# Keyed by (drug_inn_en, gene, phenotype_code) -> exact actionable guidance
PGX_ACTION_GUIDANCE: dict[tuple[str, str, str], PgxPairActionGuidance] = {
    # --- CLOPIDOGREL (CYP2C19) ---
    ("clopidogrel", "CYP2C19", "PM"): PgxPairActionGuidance(
        "use_alternative", "strong",
        "Guía CPIC 2022: evitar clopidogrel (bioactivación nula) y valorar prasugrel o ticagrelor.",
        ("platelets",), 0.0,
        (
            _opt("pgx_clop_prasugrel", "switch_drug", "Clopidogrel", "Sustituir Clopidogrel por Prasugrel (sin dependencia CYP2C19)", "CPIC 2022 Nivel A Fuerte en CYP2C19 PM (evitar si ACV/AIT previo o <60 kg sin ajuste).", rep_en="prasugrel", rep_es="Prasugrel", phenos=["PM", "IM"], grade="CPIC Nivel A · Fuerte"),
            _opt("pgx_clop_ticagrelor", "switch_drug", "Clopidogrel", "Sustituir Clopidogrel por Ticagrelor (antiagregante directo)", "CPIC 2022 Nivel A Fuerte en CYP2C19 PM/IM (mantener aspirina ≤100 mg/d).", rep_en="ticagrelor", rep_es="Ticagrelor", phenos=["PM", "IM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("clopidogrel", "CYP2C19", "IM"): PgxPairActionGuidance(
        "use_alternative", "strong",
        "Guía CPIC 2022: bioactivación reducida en CYP2C19 IM; en SCA/stent preferir prasugrel o ticagrelor.",
        ("platelets",), None,
        (
            _opt("pgx_clop_ticagrelor_im", "switch_drug", "Clopidogrel", "Valorar cambio a Ticagrelor o Prasugrel (CYP2C19 IM)", "CPIC 2022 Nivel A Fuerte para reducir riesgo de trombosis de stent/evento isquémico.", rep_en="ticagrelor", rep_es="Ticagrelor", phenos=["IM", "PM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    # --- ABACAVIR (HLA-B*57:01) ---
    ("abacavir", "HLA-B*57:01", "POS"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CONTRAINDICADO (CPIC Nivel A / FDA / AEMPS): no prescribir abacavir en HLA-B*57:01 positivo (riesgo fatal de hipersensibilidad).",
        ("liver_panel",), 0.0,
        (
            _opt("pgx_abacavir_tenofovir", "switch_drug", "Abacavir", "Evitar Abacavir y valorar esquema basado en Tenofovir (TDF/TAF)", "Contraindicación absoluta en HLA-B*57:01 positivo (CPIC Nivel A / OMS VIH).", rep_en="tenofovir alafenamide", rep_es="Tenofovir alafenamida", phenos=["POS"], grade="CPIC Nivel A · Contraindicación"),
        ),
    ),
    # --- ALLOPURINOL (HLA-B*58:01) ---
    ("allopurinol", "HLA-B*58:01", "POS"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CONTRAINDICADO (CPIC Nivel A / ACR): evitar alopurinol en HLA-B*58:01 positivo por riesgo grave de SJS/TEN/DRESS.",
        ("uric_acid", "liver_panel"), 0.0,
        (
            _opt("pgx_allopurinol_febuxostat", "switch_drug", "Alopurinol", "Evitar Alopurinol y valorar Febuxostat (HLA-B*58:01 positivo)", "CPIC Nivel A Fuerte: elimina riesgo de reacción cutánea grave SCAR por HLA-B*58:01.", public_friendly=False, labs=["Ácido úrico", "Perfil hepático"], rep_en="febuxostat", rep_es="Febuxostat", phenos=["POS"], grade="CPIC Nivel A · Contraindicación"),
        ),
    ),
    # --- CARBAMAZEPINE & OXCARBAZEPINE (HLA-B*15:02 / HLA-A*31:01) ---
    ("carbamazepine", "HLA-B*15:02", "POS"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CONTRAINDICADO (CPIC Nivel A / FDA / AEMPS): evitar carbamazepina en HLA-B*15:02 positivo (riesgo alto de SJS/TEN).",
        ("cbc_anc", "liver_panel"), 0.0,
        (
            _opt("pgx_cbz_levetiracetam", "switch_drug", "Carbamazepina", "Evitar Carbamazepina y valorar Levetiracetam (HLA-B*15:02 positivo)", "CPIC Nivel A Fuerte: evita SJS/TEN por antiepilépticos aromáticos.", rep_en="levetiracetam", rep_es="Levetiracetam", phenos=["POS"], grade="CPIC Nivel A · Contraindicación"),
        ),
    ),
    ("carbamazepine", "HLA-A*31:01", "POS"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "Guía CPIC Nivel A: en HLA-A*31:01 positivo evitar carbamazepina (riesgo elevado de DRESS/SJS).",
        ("cbc_anc", "liver_panel"), 0.0,
        (
            _opt("pgx_cbz_a3101_levetiracetam", "switch_drug", "Carbamazepina", "Valorar alternativa no aromática (ej. Levetiracetam) por HLA-A*31:01 positivo", "CPIC Nivel A Fuerte para prevenir DRESS/maculopapular grave.", rep_en="levetiracetam", rep_es="Levetiracetam", phenos=["POS"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("oxcarbazepine", "HLA-B*15:02", "POS"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CONTRAINDICADO (CPIC Nivel A): evitar oxcarbazepina en HLA-B*15:02 positivo por reactividad cruzada SJS/TEN.",
        ("sodium",), 0.0,
        (
            _opt("pgx_oxc_levetiracetam", "switch_drug", "Oxcarbazepina", "Evitar Oxcarbazepina y valorar Levetiracetam (HLA-B*15:02 positivo)", "CPIC Nivel A Fuerte.", rep_en="levetiracetam", rep_es="Levetiracetam", phenos=["POS"], grade="CPIC Nivel A · Contraindicación"),
        ),
    ),
    # --- CAPECITABINE / FLUOROURACIL / FLUCYTOSINE (DPYD) ---
    ("capecitabine", "DPYD", "PM"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CONTRAINDICADO (CPIC Nivel A / EMA / AEMPS): evitar capecitabina en DPYD PM (AS 0–0.5) por toxicidad potencialmente mortal.",
        ("cbc_anc", "liver_panel"), 0.0,
        (
            _opt("pgx_capecitabine_avoid_pm", "pause_temporary", "Capecitabina", "Evitar Capecitabina y definir régimen oncológico sin fluoropirimidina (DPYD PM)", "CPIC Nivel A / AEMPS: deficiencia severa DPD conlleva mielosupresión y mucositis letal.", labs=["Hemograma con RAN"], phenos=["PM"], grade="CPIC Nivel A · Contraindicación"),
        ),
    ),
    ("capecitabine", "DPYD", "IM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "Guía CPIC / AEMPS (DPYD IM · AS 1.0–1.5): reducir dosis inicial en ~50% y titular únicamente según tolerancia y hemograma.",
        ("cbc_anc", "liver_panel"), 0.5,
        (
            _opt("pgx_capecitabine_red50", "dose_adjust", "Capecitabina", "Reducir dosis inicial de Capecitabina al 50% con control estrecho (DPYD IM)", "CPIC Nivel A / AEMPS MUH 16/2024: previene neutropenia y diarrea grado 3–4.", labs=["Hemograma con RAN", "Perfil hepático"], phenos=["IM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("fluorouracil", "DPYD", "PM"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CONTRAINDICADO (CPIC Nivel A / EMA / AEMPS): evitar 5-fluorouracilo en DPYD PM (AS 0–0.5).",
        ("cbc_anc",), 0.0,
        (
            _opt("pgx_5fu_avoid_pm", "pause_temporary", "Fluorouracilo", "Evitar 5-FU y valorar alternativa oncológica sin fluoropirimidina (DPYD PM)", "CPIC Nivel A / EMA: toxicidad hematológica/GI potencialmente fatal.", labs=["Hemograma con RAN"], phenos=["PM"], grade="CPIC Nivel A · Contraindicación"),
        ),
    ),
    ("fluorouracil", "DPYD", "IM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "Guía CPIC / EMA (DPYD IM): reducir dosis inicial de 5-FU en ~50% con vigilancia hematológica.",
        ("cbc_anc",), 0.5,
        (
            _opt("pgx_5fu_red50", "dose_adjust", "Fluorouracilo", "Reducir dosis inicial de 5-FU al 50% (DPYD IM)", "CPIC Nivel A / AEMPS.", labs=["Hemograma con RAN"], phenos=["IM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    # --- AZATHIOPRINE / MERCAPTOPURINE / THIOGUANINE (TPMT & NUDT15) ---
    ("azathioprine", "TPMT", "PM"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CPIC Nivel A (TPMT PM): en enfermedad no maligna evitar azatioprina; en uso imprescindible reducir ~90% (3 veces/semana) con hemograma estricto.",
        ("cbc_anc", "liver_panel"), 0.1,
        (
            _opt("pgx_aza_alt_pm", "switch_drug", "Azatioprina", "Evitar Azatioprina y valorar inmunomodulador no tiopurínico como Micofenolato (TPMT PM)", "CPIC Nivel A Fuerte: riesgo extremo de pancitopenia grave.", labs=["Hemograma con RAN"], rep_en="mycophenolate", rep_es="Micofenolato", phenos=["PM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("azathioprine", "TPMT", "IM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "CPIC Nivel A (TPMT IM): iniciar al 30–80% de la dosis estándar y titular lentamente con hemograma seriado.",
        ("cbc_anc", "liver_panel"), 0.5,
        (
            _opt("pgx_aza_red_im", "dose_adjust", "Azatioprina", "Iniciar Azatioprina a dosis reducida (30–80% estándar) con hemograma (TPMT IM)", "CPIC Nivel A Fuerte: reduce mielotoxicidad temprana.", labs=["Hemograma con RAN", "Perfil hepático"], phenos=["IM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("azathioprine", "NUDT15", "PM"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CPIC Nivel A (NUDT15 PM — crítico en LATAM/Asia): evitar azatioprina por riesgo severo de leucopenia temprana y alopecia.",
        ("cbc_anc",), 0.1,
        (
            _opt("pgx_aza_nudt15_pm", "switch_drug", "Azatioprina", "Evitar Azatioprina y valorar alternativa no tiopurínica como Micofenolato (NUDT15 PM)", "CPIC Nivel A Fuerte: alta incidencia de mielosupresión profunda en NUDT15 PM.", labs=["Hemograma con RAN"], rep_en="mycophenolate", rep_es="Micofenolato", phenos=["PM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("azathioprine", "NUDT15", "IM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "CPIC Nivel A (NUDT15 IM): iniciar al 30–80% de dosis estándar y vigilar hemograma cada 1–2 semanas.",
        ("cbc_anc",), 0.5,
        (
            _opt("pgx_aza_nudt15_im", "dose_adjust", "Azatioprina", "Reducir dosis inicial de Azatioprina (30–80%) con hemograma estrecho (NUDT15 IM)", "CPIC Nivel A Fuerte.", labs=["Hemograma con RAN"], phenos=["IM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    # --- STATINS (SLCO1B1 & ABCG2) ---
    ("simvastatin", "SLCO1B1", "PM"): PgxPairActionGuidance(
        "use_alternative", "strong",
        "CPIC Estatinas 2022 Nivel A: evitar simvastatina en SLCO1B1 Función Pobre (preferir rosuvastatina, pravastatina o fluvastatina).",
        ("cpk", "lipid_panel_apob"), 0.0,
        (
            _opt("pgx_simva_rosuva", "switch_drug", "Simvastatina", "Sustituir Simvastatina por Rosuvastatina 5–20 mg o Pravastatina (SLCO1B1 PM)", "CPIC 2022 Nivel A Fuerte: evita miopatía/rabdomiólisis por SLCO1B1.", labs=["CPK si síntomas", "Perfil lipídico"], rep_en="rosuvastatin", rep_es="Rosuvastatina", phenos=["PM", "IM"], grade="CPIC Nivel A · Fuerte"),
            _opt("pgx_simva_prava", "switch_drug", "Simvastatina", "Sustituir Simvastatina por Pravastatina (formulario público)", "CPIC 2022 Nivel A: perfil muscular favorable en SLCO1B1.", rep_en="pravastatin", rep_es="Pravastatina", phenos=["PM", "IM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("simvastatin", "SLCO1B1", "IM"): PgxPairActionGuidance(
        "use_alternative", "strong",
        "CPIC Estatinas 2022 Nivel A: evitar simvastatina (o tope ≤20 mg/d si imprescindible); preferir rosuvastatina/pravastatina.",
        ("cpk", "lipid_panel_apob"), 0.5,
        (
            _opt("pgx_simva_im_rosuva", "switch_drug", "Simvastatina", "Valorar cambio a Rosuvastatina o Pravastatina (SLCO1B1 Disminuido)", "CPIC 2022 Nivel A Fuerte.", rep_en="rosuvastatin", rep_es="Rosuvastatina", phenos=["IM", "PM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("rosuvastatin", "ABCG2", "PM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "CPIC Estatinas 2022 Nivel A (ABCG2 Función Pobre): limitar rosuvastatina a ≤20 mg/día o valorar estatina alternativa (atorvastatina/pravastatina).",
        ("cpk", "lipid_panel_apob"), 0.5,
        (
            _opt("pgx_rosuva_abcg2_cap", "dose_adjust", "Rosuvastatina", "Limitar Rosuvastatina a ≤20 mg/día o valorar Atorvastatina/Pravastatina (ABCG2 PM)", "CPIC 2022 Nivel A: ABCG2 c.421A/A duplica exposición de rosuvastatina.", labs=["CPK si síntomas"], rep_en="atorvastatin", rep_es="Atorvastatina", phenos=["PM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("atorvastatin", "SLCO1B1", "PM"): PgxPairActionGuidance(
        "reduce_dose", "moderate",
        "CPIC Estatinas 2022 (SLCO1B1 Función Pobre): limitar atorvastatina a ≤20 mg/día o elegir estatina alternativa (rosuvastatina/fluvastatina).",
        ("cpk", "lipid_panel_apob"), 0.25,
        (
            _opt("pgx_atorva_slco_cap", "dose_adjust", "Atorvastatina", "Limitar Atorvastatina a ≤20 mg/día o cambiar a Rosuvastatina/Fluvastatina (SLCO1B1 PM)", "CPIC 2022: reduce riesgo miopático en dosis altas.", labs=["CPK si síntomas"], rep_en="rosuvastatin", rep_es="Rosuvastatina", phenos=["PM"], grade="CPIC Nivel A · Moderada"),
        ),
    ),
    # --- OPIOIDS (CYP2D6) ---
    ("codeine", "CYP2D6", "UM"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CONTRAINDICADO (CPIC Nivel A / FDA Boxed): riesgo mortal de intoxicación por morfina y depresión respiratoria en CYP2D6 UM.",
        (), 0.0,
        (
            _opt("pgx_codeine_um_alt", "switch_drug", "Codeína", "Evitar Codeína y elegir analgésico no dependiente de CYP2D6 (ej. Paracetamol)", "CPIC Nivel A Contraindicación en CYP2D6 UM.", rep_en="acetaminophen", rep_es="Paracetamol", phenos=["UM", "PM"], grade="CPIC Nivel A · Contraindicación"),
        ),
    ),
    ("codeine", "CYP2D6", "PM"): PgxPairActionGuidance(
        "use_alternative", "strong",
        "CPIC Nivel A (CYP2D6 PM): ausencia de analgesia con codeína; seleccionar analgésico no dependiente de CYP2D6.",
        (), 0.0,
        (
            _opt("pgx_codeine_pm_alt", "switch_drug", "Codeína", "Sustituir Codeína por analgésico sin activación CYP2D6 (ej. Paracetamol)", "CPIC Nivel A Fuerte: codeína carece de efecto analgésico en PM.", rep_en="acetaminophen", rep_es="Paracetamol", phenos=["PM", "UM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("tramadol", "CYP2D6", "UM"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CONTRAINDICADO (CPIC Nivel A / FDA): riesgo grave de toxicidad opioide en CYP2D6 UM; elegir analgésico no CYP2D6.",
        (), 0.0,
        (
            _opt("pgx_tramadol_um_alt", "switch_drug", "Tramadol", "Evitar Tramadol y valorar analgesia sin bioactivación CYP2D6 (ej. Paracetamol)", "CPIC Nivel A Contraindicación en CYP2D6 UM.", rep_en="acetaminophen", rep_es="Paracetamol", phenos=["UM", "PM"], grade="CPIC Nivel A · Contraindicación"),
        ),
    ),
    ("tramadol", "CYP2D6", "PM"): PgxPairActionGuidance(
        "use_alternative", "strong",
        "CPIC Nivel A (CYP2D6 PM): analgesia muy disminuida con tramadol; preferir alternativa no dependiente de CYP2D6.",
        (), None,
        (
            _opt("pgx_tramadol_pm_alt", "switch_drug", "Tramadol", "Sustituir Tramadol por analgesia no dependiente de CYP2D6", "CPIC Nivel A Fuerte: evita fracaso analgésico en CYP2D6 PM.", rep_en="acetaminophen", rep_es="Paracetamol", phenos=["PM", "UM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    # --- SSRIs / TCAs / TAMOXIFEN / ATOMOXETINE / VORICONAZOLE / TACROLIMUS / SIPONIMOD ---
    ("citalopram", "CYP2C19", "PM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "CPIC 2023 Nivel A / FDA (CYP2C19 PM): tope máximo 20 mg/día (riesgo QTc) o preferir ISRS no CYP2C19 (ej. sertralina).",
        ("qtc_ecg",), 0.5,
        (
            _opt("pgx_cit_cap_pm", "dose_adjust", "Citalopram", "Limitar Citalopram a ≤20 mg/día o cambiar a alternativa (CYP2C19 PM)", "CPIC 2023 Nivel A / FDA: previene prolongación del intervalo QTc.", labs=["ECG (QTc)"], rep_en="sertraline", rep_es="Sertralina", phenos=["PM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("escitalopram", "CYP2C19", "PM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "CPIC 2023 Nivel A (CYP2C19 PM): reducir dosis ~50% (≤10 mg/día) o elegir antidepresivo no CYP2C19.",
        ("qtc_ecg",), 0.5,
        (
            _opt("pgx_escit_cap_pm", "dose_adjust", "Escitalopram", "Reducir Escitalopram a ≤10 mg/día o valorar alternativa (CYP2C19 PM)", "CPIC 2023 Nivel A: reduce exposición excesiva y riesgo QTc.", labs=["ECG (QTc)"], rep_en="sertraline", rep_es="Sertralina", phenos=["PM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("amitriptyline", "CYP2D6", "PM"): PgxPairActionGuidance(
        "use_alternative", "strong",
        "CPIC Nivel A (CYP2D6 PM): evitar amitriptilina (o reducir 50% con TDM si dosis antidepresiva).",
        ("qtc_ecg",), 0.5,
        (
            _opt("pgx_ami_pm_alt", "switch_drug", "Amitriptilina", "Evitar Amitriptilina y valorar alternativa (ej. Duloxetina/Sertralina según indicación)", "CPIC Nivel A Fuerte: alto riesgo anticolinérgico y cardíaco en CYP2D6 PM.", labs=["ECG (QTc)"], phenos=["PM", "UM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("tamoxifen", "CYP2D6", "PM"): PgxPairActionGuidance(
        "use_alternative", "strong",
        "CPIC Nivel A (CYP2D6 PM): activación mínima a endoxifeno; en posmenopausia preferir inhibidor de aromatasa (letrozol/anastrozol).",
        (), None,
        (
            _opt("pgx_tamox_ai", "switch_drug", "Tamoxifeno", "Valorar Inhibidor de Aromatasa (Letrozol/Anastrozol) en posmenopausia (CYP2D6 PM)", "CPIC Nivel A Fuerte: evita pérdida de eficacia oncológica por falta de endoxifeno.", rep_en="letrozole", rep_es="Letrozol", phenos=["PM", "IM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("atomoxetine", "CYP2D6", "PM"): PgxPairActionGuidance(
        "reduce_dose", "moderate",
        "CPIC Nivel A / FDA (CYP2D6 PM): exposición ~5× mayor; iniciar a dosis baja y mantener 4 semanas antes de valorar aumento solo si es tolerado.",
        (), 0.5,
        (
            _opt("pgx_atomox_pm", "dose_adjust", "Atomoxetina", "Mantener dosis inicial reducida de Atomoxetina y vigilar pulso/PA (CYP2D6 PM)", "CPIC Nivel A / FDA SPL: reduce insomnio, taquicardia e intolerancia.", phenos=["PM"], grade="CPIC Nivel A · Moderada"),
        ),
    ),
    ("voriconazole", "CYP2C19", "UM"): PgxPairActionGuidance(
        "use_alternative", "strong",
        "CPIC Nivel A (CYP2C19 UM/RM): probabilidad muy alta de niveles subterapéuticos con voriconazol; preferir antifúngico no CYP2C19 (isavuconazol/posaconazol).",
        ("liver_panel",), None,
        (
            _opt("pgx_vori_um_alt", "switch_drug", "Voriconazol", "Preferir antifúngico alternativo (ej. Isavuconazol o Posaconazol) en CYP2C19 UM/RM", "CPIC Nivel A Fuerte: evita fallo antifúngico por eliminación acelerada.", public_friendly=False, rep_en="isavuconazole", rep_es="Isavuconazol", phenos=["UM", "RM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("voriconazole", "CYP2C19", "PM"): PgxPairActionGuidance(
        "use_alternative", "moderate",
        "CPIC Nivel A (CYP2C19 PM): exposición elevada con mayor neuro/hepatotoxicidad; elegir alternativa o reducir dosis guiada por niveles TDM.",
        ("liver_panel", "qtc_ecg"), 0.5,
        (
            _opt("pgx_vori_pm_alt", "dose_adjust", "Voriconazol", "Valorar alternativa antifúngica o dosis reducida de Voriconazol con TDM (CYP2C19 PM)", "CPIC Nivel A: previene toxicidad hepática, visual y QTc.", labs=["Perfil hepático", "ECG (QTc)"], phenos=["PM"], grade="CPIC Nivel A · Moderada"),
        ),
    ),
    ("tacrolimus", "CYP3A5", "NM"): PgxPairActionGuidance(
        "increase_dose", "strong",
        "CPIC Nivel A (CYP3A5 Expresor Normal *1/*1): requiere dosis inicial 1,5–2× mayor (máx. 0,3 mg/kg/d) con niveles valle C0 estrechos.",
        ("tacrolimus_trough", "egfr_creatinine"), None,
        (
            _opt("pgx_tac_cyp3a5_inc", "dose_adjust", "Tacrolimus", "Ajustar dosis inicial 1,5–2× con monitoreo estrecho de Tacrolimus valle C0 (CYP3A5 Expresor)", "CPIC Nivel A Fuerte: evita niveles subterapéuticos y rechazo temprano.", labs=["Tacrolimus valle (C0)", "Creatinina / TFGe"], phenos=["NM", "IM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("tacrolimus", "CYP3A5", "IM"): PgxPairActionGuidance(
        "increase_dose", "strong",
        "CPIC Nivel A (CYP3A5 Expresor Intermedio *1/*3): suele requerir dosis inicial 1,5–2× mayor guiada por Tacrolimus valle C0.",
        ("tacrolimus_trough", "egfr_creatinine"), None,
        (
            _opt("pgx_tac_cyp3a5_im", "dose_adjust", "Tacrolimus", "Ajustar dosis inicial y controlar Tacrolimus valle C0 temprano (CYP3A5 IM)", "CPIC Nivel A Fuerte.", labs=["Tacrolimus valle (C0)", "Creatinina / TFGe"], phenos=["IM", "NM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("siponimod", "CYP2C9", "PM"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CONTRAINDICADO (FDA / EMA / AEMPS): siponimod está contraindicado en CYP2C9 *3/*3 (PM).",
        ("cbc_anc", "liver_panel", "qtc_ecg"), 0.0,
        (
            _opt("pgx_siponimod_pm", "switch_drug", "Siponimod", "Evitar Siponimod (contraindicado CYP2C9 *3/*3) y valorar DMT alternativa en EM", "FDA/EMA Contraindicación formal.", rep_en="ozanimod", rep_es="Ozanimod", phenos=["PM"], grade="FDA/EMA · Contraindicación"),
        ),
    ),
    ("siponimod", "CYP2C9", "IM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "FDA / EMA (CYP2C9 *1/*3 o *2/*3): dosis de mantenimiento obligatoria reducida a 1 mg/día (en lugar de 2 mg/día).",
        ("cbc_anc", "liver_panel"), 0.5,
        (
            _opt("pgx_siponimod_im", "dose_adjust", "Siponimod", "Ajustar mantenimiento de Siponimod a 1 mg/día (CYP2C9 IM *1/*3 o *2/*3)", "FDA/EMA ficha técnica obligatoria.", phenos=["IM"], grade="FDA/EMA · Obligatorio"),
        ),
    ),
    ("warfarin", "CYP2C9", "PM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "CPIC Warfarina Nivel A (CYP2C9 PM): requiere reducción marcada de dosis inicial y controles frecuentes de INR (o valorar ACOD si no valvular).",
        ("inr",), None,
        (
            _opt("pgx_warfarin_cyp2c9_pm", "dose_adjust", "Warfarina", "Iniciar dosis reducida de Warfarina con INR estrecho o valorar ACOD (CYP2C9 PM)", "CPIC Nivel A: alto riesgo de sobreanticoagulación y sangrado al inicio.", labs=["INR"], rep_en="apixaban", rep_es="Apixabán", phenos=["PM", "IM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("warfarin", "VKORC1", "HIGH"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "CPIC Warfarina Nivel A (VKORC1 Alta Sensibilidad A/A): requiere menor dosis de inicio y control estrecho de INR.",
        ("inr",), None,
        (
            _opt("pgx_warfarin_vkorc1_high", "dose_adjust", "Warfarina", "Iniciar dosis menor de Warfarina y adelantar control de INR (VKORC1 A/A)", "CPIC Nivel A: evita picos tempranos de INR.", labs=["INR"], phenos=["HIGH"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("valproic acid", "POLG", "POS"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CONTRAINDICADO (FDA Boxed Warning / AEMPS): evitar ácido valproico en portadores POLG (insuficiencia hepática fatal).",
        ("liver_panel",), 0.0,
        (
            _opt("pgx_vpa_polg", "switch_drug", "Ácido valproico", "Evitar Ácido Valproico y valorar Levetiracetam / alternativa (POLG positivo)", "FDA Boxed Warning / AEMPS MUH 16/2024.", rep_en="levetiracetam", rep_es="Levetiracetam", phenos=["POS"], grade="FDA Boxed · Contraindicación"),
        ),
    ),
    ("oral contraceptive", "F5", "POS"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "OMS MEC Categoría 4 / AEMPS: evitar estrógenos combinados en Factor V Leiden positivo; preferir método solo progestágeno o DIU.",
        (), 0.0,
        (
            _opt("pgx_ocp_f5", "switch_drug", "Anticonceptivo oral combinado", "Evitar estrógeno combinado y valorar solo progestágeno (Desogestrel / DIU) por Factor V Leiden", "OMS MEC Cat 4 / AEMPS MUH 16/2024: previene TEV grave.", rep_en="desogestrel", rep_es="Desogestrel", phenos=["POS"], grade="OMS MEC 4 · AEMPS"),
        ),
    ),
    ("aripiprazole", "CYP2D6", "PM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "FDA Table of PGx Sec 1 / AEMPS: administrar el 50% de la dosis habitual de aripiprazol en CYP2D6 PM.",
        ("prolactin_metabolic_psych",), 0.5,
        (
            _opt("pgx_aripip_pm", "dose_adjust", "Aripiprazol", "Reducir dosis de Aripiprazol al 50% (CYP2D6 PM · FDA/AEMPS)", "FDA Sec 1 / AEMPS MUH 16/2024.", phenos=["PM"], grade="FDA Sec 1 · AEMPS"),
        ),
    ),
    ("flecainide", "CYP2D6", "PM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "AEMPS MUH 16/2024: reducir dosis de flecainida ~50% en CYP2D6 PM con control ECG (QRS).",
        ("qtc_ecg",), 0.5,
        (
            _opt("pgx_flec_pm", "dose_adjust", "Flecainida", "Reducir dosis de Flecainida ~50% con control ECG QRS (CYP2D6 PM)", "AEMPS MUH 16/2024: previene toxicidad proarrítmica.", labs=["ECG (QRS / QTc)"], phenos=["PM"], grade="AEMPS MUH 16/2024"),
        ),
    ),
    ("abrocitinib", "CYP2C19", "PM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "FDA Sec 1 / EMA: reducir dosis inicial de abrocitinib al 50% (50 mg/día) en CYP2C19 PM.",
        ("cbc_anc", "lipid_panel_apob"), 0.5,
        (
            _opt("pgx_abro_pm", "dose_adjust", "Abrocitinib", "Reducir dosis de Abrocitinib al 50% (50 mg/día · CYP2C19 PM)", "FDA Sec 1 / EMA EPAR.", labs=["Hemograma", "Perfil lipídico"], phenos=["PM"], grade="FDA Sec 1 · EMA"),
        ),
    ),
    ("omeprazole", "CYP2C19", "UM"): PgxPairActionGuidance(
        "increase_dose", "strong",
        "CPIC 2021 Nivel A (CYP2C19 UM): considerar duplicar dosis inicial o sustituir por rabeprazol / P-CAB (fexuprazán/vonoprazán).",
        (), None,
        (
            _opt("pgx_omep_um_rab", "switch_drug", "Omeprazol", "Cambiar Omeprazol por Rabeprazol o Fexuprazán (sin choque CYP2C19 UM)", "CPIC 2021 Nivel A: evita fracaso ácido en H. pylori o esofagitis.", rep_en="rabeprazole", rep_es="Rabeprazol", phenos=["UM", "RM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("omeprazole", "CYP2C19", "PM"): PgxPairActionGuidance(
        "reduce_dose", "moderate",
        "CPIC 2021 Nivel A (CYP2C19 PM): en uso crónico >12 semanas valorar reducción del 50% de dosis de mantenimiento.",
        ("micronutrients_b12_mg_ferritin",), None,
        (
            _opt("pgx_omep_pm_red", "dose_adjust", "Omeprazol", "Valorar reducción del 50% de Omeprazol en mantenimiento crónico >12 sem (CYP2C19 PM)", "CPIC 2021 Nivel A: reduce exposición crónica innecesaria.", labs=["Vitamina B12 / Magnesio"], phenos=["PM", "IM"], grade="CPIC Nivel A · Moderada"),
        ),
    ),
    ("pantoprazole", "CYP2C19", "PM"): PgxPairActionGuidance(
        "reduce_dose", "moderate",
        "CPIC 2021 Nivel A (CYP2C19 PM): exposición ~5× mayor en CYP2C19 PM; en uso crónico >12 semanas valorar reducción del 50 % de dosis de mantenimiento (sin degradar a antiácido si existe indicación erosiva).",
        ("micronutrients_b12_mg_ferritin",), 0.5,
        (
            _opt("pgx_panto_pm_red", "dose_adjust", "Pantoprazol", "Valorar reducción del 50 % de Pantoprazol en mantenimiento crónico >12 sem (CYP2C19 PM)", "CPIC 2021 Nivel A: optimiza exposición sin perder supresión ácida.", labs=["Vitamina B12 / Magnesio"], phenos=["PM", "IM"], grade="CPIC Nivel A · Moderada"),
        ),
    ),
    ("pantoprazole", "CYP2C19", "UM"): PgxPairActionGuidance(
        "increase_dose", "strong",
        "CPIC 2021 Nivel A (CYP2C19 UM): considerar aumentar dosis inicial ~100 % o sustituir por rabeprazol / P-CAB.",
        (), None,
        (
            _opt("pgx_panto_um_rab", "switch_drug", "Pantoprazol", "Cambiar Pantoprazol por Rabeprazol o ajustar dosis (CYP2C19 UM)", "CPIC 2021 Nivel A: evita fracaso de supresión ácida.", rep_en="rabeprazole", rep_es="Rabeprazol", phenos=["UM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("sertraline", "CYP2C19", "PM"): PgxPairActionGuidance(
        "reduce_dose", "moderate",
        "CPIC 2023 Nivel A (CYP2C19 PM): considerar dosis inicial más baja y reducción del 50 % de dosis de mantenimiento o valorar antidepresivo no dependiente de CYP2C19.",
        (), 0.5,
        (
            _opt("pgx_sert_pm_red", "dose_adjust", "Sertralina", "Reducir dosis de mantenimiento de Sertralina ~50 % o iniciar a dosis baja (CYP2C19 PM · CPIC 2023)", "CPIC 2023 Nivel A: reduce riesgo de efectos adversos por mayor AUC en CYP2C19 PM.", phenos=["PM"], grade="CPIC Nivel A · Moderada"),
        ),
    ),
    ("irinotecan", "UGT1A1", "PM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "FDA / EMA / AEMPS (UGT1A1 *28/*28 PM): iniciar con reducción de dosis del ~30 % (70 % de dosis estándar) en esquemas ≥180 mg/m² por alto riesgo de neutropenia febril y diarrea severa.",
        ("cbc_anc", "liver_panel"), 0.7,
        (
            _opt("pgx_irino_ugt1a1_pm", "dose_adjust", "Irinotecán", "Reducir dosis inicial de Irinotecán ~30 % por fenotipo UGT1A1 *28/*28 PM (FDA / EMA / AEMPS)", "Reduce neutropenia grado 3–4 y diarrea grave mediada por acumulación de SN-38.", labs=["Hemograma con RAN", "Bilirrubina"], phenos=["PM"], grade="FDA / EMA / AEMPS · Fuerte"),
        ),
    ),
    ("mercaptopurine", "TPMT", "PM"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CPIC Nivel A (TPMT PM): en patología no maligna evitar mercaptopurina; en oncología/LLA reducir dosis ~90 % (10 mg/m²/día o 3 veces/semana) con hemograma semanal estricto.",
        ("cbc_anc", "liver_panel"), 0.1,
        (
            _opt("pgx_6mp_tpmt_pm", "pause_temporary", "Mercaptopurina", "Evitar Mercaptopurina o reducir dosis ~90 % (3×/sem) en oncología bajo protocolo CPIC (TPMT PM)", "CPIC Nivel A Fuerte: evita mielosupresión profunda y sepsis neutropénica.", labs=["Hemograma con RAN", "Perfil hepático"], phenos=["PM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("mercaptopurine", "TPMT", "IM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "CPIC Nivel A (TPMT IM): iniciar al 30–80 % de la dosis estándar de mercaptopurina y titular según mielosupresión y hemograma.",
        ("cbc_anc", "liver_panel"), 0.5,
        (
            _opt("pgx_6mp_tpmt_im", "dose_adjust", "Mercaptopurina", "Reducir dosis inicial de Mercaptopurina (30–80 % estándar) con hemograma seriado (TPMT IM)", "CPIC Nivel A Fuerte.", labs=["Hemograma con RAN"], phenos=["IM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("mercaptopurine", "NUDT15", "PM"): PgxPairActionGuidance(
        "avoid_drug", "strong",
        "CPIC Nivel A (NUDT15 PM): evitar mercaptopurina en indicación no maligna; en oncología iniciar a 10 mg/m²/día con hemograma estrecho por mielotoxicidad temprana extrema.",
        ("cbc_anc", "liver_panel"), 0.1,
        (
            _opt("pgx_6mp_nudt15_pm", "pause_temporary", "Mercaptopurina", "Evitar Mercaptopurina o reducir a 10 mg/m²/d en oncología bajo protocolo CPIC (NUDT15 PM)", "CPIC Nivel A Fuerte: alto riesgo de aplasia temprana en NUDT15 PM.", labs=["Hemograma con RAN"], phenos=["PM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
    ("mercaptopurine", "NUDT15", "IM"): PgxPairActionGuidance(
        "reduce_dose", "strong",
        "CPIC Nivel A (NUDT15 IM): iniciar al 30–80 % de la dosis estándar de mercaptopurina (máx. 50 mg/m²/día en LLA) y ajustar según hemograma.",
        ("cbc_anc", "liver_panel"), 0.5,
        (
            _opt("pgx_6mp_nudt15_im", "dose_adjust", "Mercaptopurina", "Reducir dosis inicial de Mercaptopurina (30–80 % estándar) con hemograma (NUDT15 IM)", "CPIC Nivel A Fuerte: previene neutropenia temprana.", labs=["Hemograma con RAN"], phenos=["IM"], grade="CPIC Nivel A · Fuerte"),
        ),
    ),
}


def get_pgx_action_guidance(drug_inn_en: str, gene: str, phenotype: str | None) -> PgxPairActionGuidance | None:
    if not phenotype:
        return None
    return PGX_ACTION_GUIDANCE.get((drug_inn_en.strip().lower(), normalize_pgx_gene(gene), phenotype.strip().upper()))
