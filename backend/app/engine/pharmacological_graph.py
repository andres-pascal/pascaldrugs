"""Multilayer Pharmacological Graph Engine for Concomitant Pascal (v2.25.0 · 0% PHI · No-SaMD).

Constructs a deterministic multilayer pharmacological network over the live Knowledge Cube:
  1. Taxonomic ATC hierarchy (L1 -> L4)
  2. Curated DDI interaction graph G_DDI (connected components, degree hubs, Brandes betweenness)
  3. Bipartite Drug <-> Clinical Guideline functional layer
  4. Pharmacokinetic / Pharmacogenetic / FDC co-formulation layers

Delivers three core clinical-informatics capabilities:
  - Emergent Therapeutic Communities (Weighted Label Propagation + exact Newman-Girvan Modularity Q)
  - Specialty Bridge Drugs (Brandes Betweenness Centrality + Guimerà-Amaral Participation Coefficient P_i)
  - Graph-Powered Low-Clash Therapeutic Substitute Engine (same-family structural candidates scored live
    against the patient's active regimen for DDI, CYP phenoconversion, ACB, QT, and allergy safety).
"""

from __future__ import annotations

import collections
from dataclasses import dataclass
from functools import lru_cache
import random

from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG, PD_RISK_TAGS
from app.data.ddi_curated import CURATED_DDI_MAP, CURATED_DDIS, find_curated_ddi
from app.data.drugs_es import COMBO_CATALOG, DRUG_BY_INN_EN, DRUG_CATALOG, DrugEntry
from app.data.guideline_treatment_lines import DRUG_GUIDELINE_ROLES_MULTI
from app.data.guidelines_catalog import GUIDELINE_BY_ID, INTERNATIONAL_GUIDELINES
from app.data.mechanistic_tensor import SAFE_HOMOGENEOUS_ATC4, infer_mechanistic_tensor
from app.engine.burden_and_allergies import ACB_SCORE_BY_INN
from app.schemas import (
    FamilyAlternativeComparison,
    FamilyAlternativeOption,
    GraphAtlasCommunity,
    GraphAtlasResponse,
    GraphBridgeDrugItem,
    GraphCoverageGapAudit,
    GraphCrossAtcSiblingItem,
    InteractionFinding,
    NormalizedDrug,
    PatientProfileInput,
    RegimenBridgeDrugAlert,
    RegimenCommunityTouch,
    RegimenGraphInsights,
)

ATC1_LABELS_ES: dict[str, str] = {
    "A": "Digestivo y metabolismo",
    "B": "Sangre y hematopoyesis",
    "C": "Cardiovascular",
    "D": "Dermatología",
    "G": "Genitourinario y salud de la mujer",
    "H": "Hormonas sistémicas",
    "J": "Antiinfecciosos sistémicos",
    "L": "Oncología e inmunomoduladores",
    "M": "Musculoesquelético y dolor",
    "N": "Sistema nervioso (Neuro/Psiquiatría)",
    "P": "Antiparasitarios",
    "R": "Respiratorio y alergia",
    "S": "Órganos de los sentidos",
    "V": "Varios, antídotos y suplementos",
}

# Non-interchangeable / specialist-locked ATC prefixes excluded from automated class-substitute tables
_SPECIALIST_LOCKED_ATC_PREFIXES: tuple[str, ...] = (
    "L01",   # Antineoplastic chemotherapy & targeted oncology
    "L02",   # Endocrine oncology therapy
    "L03",   # Immunostimulants
    "L04",   # Transplant immunosuppressants & targeted biologics
    "J05",   # HIV / HCV / complex antivirals
    "J07",   # Vaccines
    "A10A",  # Insulins (require unit-by-unit specialist conversion)
    "B01AA", # Vitamin K antagonists (warfarin/acenocoumarol — not casual swap)
    "C01AA", # Cardiac glycosides (digoxin)
    "C01B",  # Class I/III antiarrhythmics (amiodarone/dronedarone/flecainide/dofetilide — cardiology only)
    "N05AN", # Lithium (unique narrow-TI mood stabilizer)
    "N05AA", # 1st-gen phenothiazines (high QT/ACB)
    "N05AD", # Butyrophenones (haloperidol — specialist/acute)
    "V03",   # Antidotes & heterogeneous supplements
    "V06",   # Nutritional supplements
)

# High-alert / REMS / narrow-TI / orphan / last-line drugs that MUST NEVER be offered as routine class substitutes
_NEVER_SUGGEST_AS_SUBSTITUTE_INNS: frozenset[str] = frozenset(
    {
        "clozapine",
        "dofetilide",
        "dronedarone",
        "sotalol",
        "methadone",
        "meperidine",
        "pimozide",
        "thioridazine",
        "ergotamine",
        "cisapride",
        "colchicine",
        "digoxin",
        "lithium",
        "warfarin",
        "acenocoumarol",
        "phenytoin",
        "carbamazepine",
        "phenobarbital",
        "clorazepate",
        # v2.31.3 P0 safety guards: NEVER suggest prostacyclins/vasodilators for oral antiplatelets,
        # orphan/REMS AEDs, luminal amoebicides, topical/dermatophyte antifungals, or IV electrolytes
        "iloprost",
        "selexipag",
        "treprostinil",
        "epoprostenol",
        "dipyridamole",
        "cilostazol",
        "vigabatrin",
        "rufinamide",
        "felbamate",
        "terbinafine",
        "paromomycin",
        "calcium gluconate",
        "adenosine",
        "mavacamten",
        "epinephrine",
        "norepinephrine",
        "dobutamine",
        "isoproterenol",
    }
)

# Supplemental substrate awareness for common class peers whose label carries clear CYP sensitivity
_SUPPLEMENTAL_SUBSTRATE_ENZYMES: dict[str, frozenset[str]] = {
    "nebivolol": frozenset({"CYP2D6"}),
    "diazepam": frozenset({"CYP2C19", "CYP3A4"}),
    "clorazepate": frozenset({"CYP3A4"}),
    "bromazepam": frozenset({"CYP1A2", "CYP2D6"}),
}

# Clean-PK clinical anchors (e.g., UGT-only LOT benzos, non-CYP2D6 beta-blockers, low-CYP options) for tie-breaking
_CLEAN_PK_PREFERENCE_INNS: frozenset[str] = frozenset(
    {
        "bisoprolol",
        "atenolol",
        "lorazepam",
        "oxazepam",
        "temazepam",
        "olanzapine",
        "paliperidone",
        "eplerenone",
        "beclometasone",
        "candesartan",
        "valsartan",
        "telmisartan",
        "linagliptin",
        "sitagliptin",
        "empagliflozin",
        "dapagliflozin",
        "sumatriptan",
        "mirabegron",
    }
)

_ATC4_FAMILY_LABELS_ES: dict[str, str] = {
    "C07AB": "Betabloqueadores cardioselectivos (β1)",
    "C07AA": "Betabloqueadores no selectivos",
    "C07AG": "Alfa-betabloqueadores",
    "C09AA": "Inhibidores de la ECA (IECA)",
    "C09CA": "Antagonistas de receptores de angiotensina II (ARA-II)",
    "C08CA": "Calcioantagonistas dihidropiridínicos",
    "C03CA": "Diuréticos de asa",
    "C03DA": "Antagonistas del receptor mineralocorticoide (ARM)",
    "C03AA": "Diuréticos tiazídicos",
    "B01AF": "Anticoagulantes orales directos (inhibidores Factor Xa)",
    "B01AC": "Antiagregantes plaquetarios",
    "N05BA": "Benzodiazepinas ansiolíticas",
    "N05CD": "Benzodiazepinas hipnóticas",
    "N05CF": "Hipnóticos no benzodiazepínicos (fármacos Z)",
    "N05AH": "Antipsicóticos atípicos (diazepinas/oxazepinas)",
    "N05AX": "Antipsicóticos atípicos (otros)",
    "N06AA": "Antidepresivos tricíclicos (ATC)",
    "N06AX": "Antidepresivos IRSN y atípicos",
    "N02CC": "Antimigrañosos triptanes (agonistas 5-HT1B/1D)",
    "N02AX": "Analgésicos opioides de acción dual/atípica",
    "N02AA": "Analgésicos opioides naturales",
    "A10BB": "Antidiabéticos sulfonilureas",
    "A10BH": "Antidiabéticos inhibidores DPP-4 (gliptinas)",
    "A10BK": "Antidiabéticos / cardioprotectores iSGLT2",
    "A10BJ": "Agonistas del receptor GLP-1",
    "R03BA": "Corticoides inhalados (asma / EPOC)",
    "R03AC": "Broncodilatadores agonistas beta-2 inhalados",
    "G04CA": "Alfabloqueadores urológicos (HPB)",
    "G04BD": "Antiespasmódicos urinarios (vejiga hiperactiva)",
    "H02AB": "Corticoides sistémicos",
    "M01AE": "AINEs derivados del ácido propiónico",
    "M01AH": "AINEs inhibidores selectivos COX-2 (coxibs)",
    "M04AA": "Hipouricemiantes (control de gota)",
    "M05BA": "Bifosfonatos (osteoporosis)",
    "J01FA": "Antibióticos macrólidos",
    "J01MA": "Antibióticos fluoroquinolonas",
    "J02AC": "Antifúngicos triazoles",
}


def _brandes_betweenness(adj: dict[str, set[str]]) -> dict[str, float]:
    """Exact unweighted Brandes Betweenness Centrality on an undirected graph in O(V * E)."""
    nodes = list(adj.keys())
    cb: dict[str, float] = {v: 0.0 for v in nodes}
    for s in nodes:
        stack: list[str] = []
        pred: dict[str, list[str]] = {w: [] for w in nodes}
        sigma: dict[str, float] = {w: 0.0 for w in nodes}
        dist: dict[str, int] = {w: -1 for w in nodes}
        sigma[s] = 1.0
        dist[s] = 0
        queue = collections.deque([s])
        while queue:
            v = queue.popleft()
            stack.append(v)
            dv = dist[v]
            for w in adj[v]:
                if dist[w] < 0:
                    queue.append(w)
                    dist[w] = dv + 1
                if dist[w] == dv + 1:
                    sigma[w] += sigma[v]
                    pred[w].append(v)
        delta: dict[str, float] = {w: 0.0 for w in nodes}
        while stack:
            w = stack.pop()
            sw = sigma[w]
            if sw > 0.0:
                coeff = (1.0 + delta[w]) / sw
                for v in pred[w]:
                    delta[v] += sigma[v] * coeff
            if w != s:
                cb[w] += delta[w]
    # Undirected graph: divide by 2 and normalize to [0, 1] by max value for human clarity
    for v in cb:
        cb[v] *= 0.5
    max_cb = max(cb.values()) if cb else 0.0
    if max_cb > 0.0:
        return {v: round(val / max_cb, 4) for v, val in cb.items()}
    return {v: 0.0 for v in cb}


def _derive_community_label(
    members: list[str],
    guide_to_drugs: dict[str, set[str]],
    drug_to_guides: dict[str, set[str]],
) -> tuple[str, list[str]]:
    """Derive a clean, clinically meaningful Spanish label for an emergent multilayer community."""
    member_set = set(members)
    # 1. Dominant guideline overlap (weighted by fraction of members covered)
    guide_counts: collections.Counter[str] = collections.Counter()
    for inn in members:
        for gid in drug_to_guides.get(inn, ()):
            guide_counts[gid] += 1

    top_guides: list[str] = []
    primary_guide_title = ""
    for gid, cnt in guide_counts.most_common(4):
        if cnt < 2:
            continue
        g_obj = GUIDELINE_BY_ID.get(gid)
        if g_obj:
            short_title = g_obj.title_es.split("(")[0].strip()
            top_guides.append(short_title)
            # Prefer specific specialty guidelines over transversal PGx umbrella
            if not primary_guide_title and gid != "cpic_fda_aemps_pgx_core":
                coverage_ratio = cnt / max(1, len(member_set))
                if coverage_ratio >= 0.28:
                    primary_guide_title = short_title

    if primary_guide_title:
        return primary_guide_title, top_guides[:3]

    # 2. Fallback: dominant ATC-1 anatomical label + top curated class hint
    atc1_counts = collections.Counter((DRUG_BY_INN_EN[m].atc_code or "V")[:1].upper() for m in members)
    top_atc1 = [ATC1_LABELS_ES.get(code, code) for code, _ in atc1_counts.most_common(2)]
    return " · ".join(top_atc1), top_guides[:3]


@dataclass
class _ComputedGraphState:
    atlas: GraphAtlasResponse
    comm_by_drug: dict[str, str]
    comm_label_by_id: dict[str, str]
    bridge_by_drug: dict[str, GraphBridgeDrugItem]
    ddi_adj: dict[str, set[str]]
    atc4_members: dict[str, list[str]]
    drug_to_guides: dict[str, set[str]]


@lru_cache(maxsize=1)
def get_pharmacological_graph_state() -> _ComputedGraphState:
    """Build and cache the entire multilayer pharmacological graph over the live Knowledge Cube."""
    all_inns = {d.inn_en for d in DRUG_CATALOG}
    med_inns = {d.inn_en for d in DRUG_CATALOG if d.product_category == "medication"}

    # Layer 1: ATC Taxonomy
    atc1_counter: collections.Counter[str] = collections.Counter()
    atc3_members: dict[str, list[str]] = collections.defaultdict(list)
    atc4_members: dict[str, list[str]] = collections.defaultdict(list)
    for d in DRUG_CATALOG:
        code = (d.atc_code or "").strip().upper()
        atc1_counter[code[:1] if code else "V"] += 1
        if len(code) >= 4:
            atc3_members[code[:4]].append(d.inn_en)
        if len(code) >= 5:
            atc4_members[code[:5]].append(d.inn_en)

    # Layer 2: Curated DDI Graph G_DDI
    ddi_adj: dict[str, set[str]] = collections.defaultdict(set)
    for rule in CURATED_DDIS:
        a, b = rule.drug_a, rule.drug_b
        if a in all_inns and b in all_inns and a != b:
            ddi_adj[a].add(b)
            ddi_adj[b].add(a)

    ddi_nodes = set(ddi_adj.keys())
    ddi_edges = sum(len(v) for v in ddi_adj.values()) // 2

    # Connected components of G_DDI
    visited: set[str] = set()
    comps: list[list[str]] = []
    for n in ddi_nodes:
        if n in visited:
            continue
        q = collections.deque([n])
        visited.add(n)
        comp: list[str] = []
        while q:
            u = q.popleft()
            comp.append(u)
            for v in ddi_adj[u]:
                if v not in visited:
                    visited.add(v)
                    q.append(v)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    giant_size = len(comps[0]) if comps else 0
    giant_pct = round(100.0 * giant_size / max(1, len(ddi_nodes)), 1)

    # Layer 3: Bipartite Drug <-> Clinical Guideline Graph
    guide_to_drugs: dict[str, set[str]] = collections.defaultdict(set)
    drug_to_guides: dict[str, set[str]] = collections.defaultdict(set)
    for inn, roles in DRUG_GUIDELINE_ROLES_MULTI.items():
        if inn not in all_inns:
            continue
        for r in roles:
            gid = getattr(r, "guideline_id", None)
            if gid:
                guide_to_drugs[gid].add(inn)
                drug_to_guides[inn].add(gid)
    for g in INTERNATIONAL_GUIDELINES:
        for inn in getattr(g, "trigger_drugs_en", ()) or ():
            if inn in all_inns:
                guide_to_drugs[g.guideline_id].add(inn)
                drug_to_guides[inn].add(g.guideline_id)

    # Layer 4: Structural Equivalence in G_DDI (Jaccard >= 0.50, >= 3 shared DDI partners)
    struct_pairs: list[tuple[float, int, str, str]] = []
    deg3 = sorted(n for n, nbrs in ddi_adj.items() if len(nbrs) >= 3)
    for i in range(len(deg3)):
        u = deg3[i]
        nu = ddi_adj[u]
        for j in range(i + 1, len(deg3)):
            v = deg3[j]
            nv = ddi_adj[v]
            inter = len(nu & nv)
            if inter < 3:
                continue
            jacc = inter / len(nu | nv)
            if jacc >= 0.50:
                struct_pairs.append((jacc, inter, u, v))
    struct_pairs.sort(key=lambda t: (-t[0], -t[1], t[2], t[3]))

    cross_atc_siblings: list[GraphCrossAtcSiblingItem] = []
    for jacc, inter, u, v in struct_pairs:
        du, dv = DRUG_BY_INN_EN[u], DRUG_BY_INN_EN[v]
        au = (du.atc_code or "")[:5].upper()
        av = (dv.atc_code or "")[:5].upper()
        if au != av:
            shared_names = [
                DRUG_BY_INN_EN[x].inn_es.split(" (")[0]
                for x in sorted(ddi_adj[u] & ddi_adj[v], key=lambda k: -len(ddi_adj[k]))[:5]
            ]
            cross_atc_siblings.append(
                GraphCrossAtcSiblingItem(
                    drug_a_en=u,
                    drug_a_es=du.inn_es,
                    atc4_a=au or "—",
                    drug_b_en=v,
                    drug_b_es=dv.inn_es,
                    atc4_b=av or "—",
                    jaccard_similarity=round(jacc, 2),
                    shared_ddi_neighbors_count=inter,
                    shared_ddi_neighbors_sample_es=shared_names,
                )
            )

    # Layer 5: Unified Weighted Multilayer Graph for Therapeutic Community Detection
    multi_w: dict[str, dict[str, float]] = collections.defaultdict(lambda: collections.defaultdict(float))
    for gid, drugs in guide_to_drugs.items():
        if gid == "cpic_fda_aemps_pgx_core":
            # Keep transversal PGx guide lighter so specialty families remain crisp
            w = 0.6 / (max(1, len(drugs)) ** 0.5)
        else:
            w = 2.0 / (max(1, len(drugs)) ** 0.5)
        dlist = sorted(drugs)
        for i in range(len(dlist)):
            ui = dlist[i]
            for j in range(i + 1, len(dlist)):
                vj = dlist[j]
                multi_w[ui][vj] += w
                multi_w[vj][ui] += w

    for jacc, _inter, u, v in struct_pairs:
        w = 3.0 * jacc
        multi_w[u][v] += w
        multi_w[v][u] += w

    combo_nodes: set[str] = set()
    for combo in COMBO_CATALOG:
        ings = [x for x in getattr(combo, "ingredients_en", ()) if x in all_inns]
        combo_nodes.update(ings)
        for i in range(len(ings)):
            for j in range(i + 1, len(ings)):
                multi_w[ings[i]][ings[j]] += 2.5
                multi_w[ings[j]][ings[i]] += 2.5

    for _atc3_code, dlist in atc3_members.items():
        if len(dlist) > 1:
            w = 1.5 / (len(dlist) ** 0.5)
            for i in range(len(dlist)):
                for j in range(i + 1, len(dlist)):
                    multi_w[dlist[i]][dlist[j]] += w
                    multi_w[dlist[j]][dlist[i]] += w

    # Deterministic Weighted Label Propagation (seed 42)
    rng = random.Random(42)
    labels: dict[str, str] = {n: n for n in all_inns}
    nodes_order = sorted(all_inns)
    for _ in range(28):
        rng.shuffle(nodes_order)
        changed = 0
        for u in nodes_order:
            nbrs = multi_w.get(u)
            if not nbrs:
                continue
            scores: dict[str, float] = collections.defaultdict(float)
            for v, w in nbrs.items():
                scores[labels[v]] += w
            best_lbl = max(scores.items(), key=lambda kv: (kv[1], kv[0]))[0]
            if labels[u] != best_lbl:
                labels[u] = best_lbl
                changed += 1
        if changed == 0:
            break

    # Newman-Girvan Modularity Q
    total_m2 = sum(sum(nbrs.values()) for nbrs in multi_w.values())
    deg_w = {u: sum(nbrs.values()) for u, nbrs in multi_w.items()}
    modularity_q = 0.0
    if total_m2 > 0:
        for u, nbrs in multi_w.items():
            lu = labels[u]
            du = deg_w[u]
            for v, w in nbrs.items():
                if labels[v] == lu:
                    modularity_q += w - (du * deg_w[v]) / total_m2
        modularity_q = round(modularity_q / total_m2, 3)

    comm_raw: dict[str, list[str]] = collections.defaultdict(list)
    for n, lbl in labels.items():
        comm_raw[lbl].append(n)
    sorted_comms = sorted(comm_raw.values(), key=len, reverse=True)

    # Assign canonical IDs C01, C02, ... to all non-trivial communities (>= 4 drugs)
    comm_by_drug: dict[str, str] = {}
    comm_label_by_id: dict[str, str] = {}
    atlas_communities: list[GraphAtlasCommunity] = []

    for idx, members in enumerate([c for c in sorted_comms if len(c) >= 4], start=1):
        cid = f"C{idx:02d}"
        label_es, top_guides = _derive_community_label(members, guide_to_drugs, drug_to_guides)
        comm_label_by_id[cid] = label_es
        member_set = set(members)
        for m in members:
            comm_by_drug[m] = cid

        atc1_top = [
            code
            for code, _ in collections.Counter(
                (DRUG_BY_INN_EN[m].atc_code or "V")[:1].upper() for m in members
            ).most_common(3)
        ]
        internal_edges = sum(len(ddi_adj[m] & member_set) for m in members) // 2
        external_edges = sum(len(ddi_adj[m] - member_set) for m in members)
        avg_deg = round(sum(len(ddi_adj[m]) for m in members) / max(1, len(members)), 2)

        ordered_members = sorted(members, key=lambda x: (-len(ddi_adj[x]), DRUG_BY_INN_EN[x].inn_es))
        meds_c = sum(1 for m in members if m in med_inns)
        supps_c = len(members) - meds_c
        top_hubs_es = [DRUG_BY_INN_EN[m].inn_es.split(" (")[0] for m in ordered_members[:6]]

        atlas_communities.append(
            GraphAtlasCommunity(
                community_id=cid,
                label_es=label_es,
                primary_atc1=atc1_top[0] if atc1_top else "V",
                atc1_codes=atc1_top,
                member_count=len(members),
                medications_count=meds_c,
                supplements_count=supps_c,
                internal_ddi_edges=internal_edges,
                external_bridge_edges=external_edges,
                avg_ddi_degree=avg_deg,
                top_hubs_es=top_hubs_es,
                top_guidelines_es=top_guides,
                members_sample=[
                    {
                        "inn_en": m,
                        "inn_es": DRUG_BY_INN_EN[m].inn_es,
                        "atc_code": DRUG_BY_INN_EN[m].atc_code or "",
                        "ddi_degree": len(ddi_adj[m]),
                        "is_supplement": m not in med_inns,
                    }
                    for m in ordered_members[:40]
                ],
            )
        )

    # Layer 6: Specialty Bridge Drugs (Exact Brandes Betweenness + Guimerà-Amaral Participation P_i)
    betweenness = _brandes_betweenness(ddi_adj)
    bridge_items: list[GraphBridgeDrugItem] = []
    bridge_by_drug: dict[str, GraphBridgeDrugItem] = {}

    for inn in sorted(all_inns):
        entry = DRUG_BY_INN_EN[inn]
        nbrs = ddi_adj.get(inn, set())
        deg = len(nbrs)
        g_ids = drug_to_guides.get(inn, set())
        spec_guides = [g for g in g_ids if g != "cpic_fda_aemps_pgx_core"]

        # Participation Coefficient P_i across therapeutic communities
        comm_hits: collections.Counter[str] = collections.Counter()
        for v in nbrs:
            vc = comm_by_drug.get(v)
            if vc:
                comm_hits[vc] += 1

        if deg > 0 and comm_hits:
            p_coeff = round(1.0 - sum((cnt / deg) ** 2 for cnt in comm_hits.values()), 3)
        else:
            p_coeff = 0.0

        btw = betweenness.get(inn, 0.0)
        comms_bridged_ids = [cid for cid, _ in comm_hits.most_common(8)]
        comms_bridged_labels = [
            f"{cid} · {comm_label_by_id[cid]}" for cid in comms_bridged_ids[:5] if cid in comm_label_by_id
        ]
        guides_bridged_titles = [
            GUIDELINE_BY_ID[g].title_es.split("(")[0].strip()
            for g in sorted(spec_guides)
            if g in GUIDELINE_BY_ID
        ]

        # Composite bridge score (0..100): blends cross-community participation, betweenness bottleneck, DDI reach & multi-guideline span
        if deg >= 5 or len(spec_guides) >= 2:
            raw_score = (
                35.0 * min(1.0, p_coeff / 0.85)
                + 30.0 * min(1.0, btw * 2.5)
                + 20.0 * min(1.0, deg / 40.0)
                + 15.0 * min(1.0, len(spec_guides) / 3.0)
            )
            bridge_score = round(min(100.0, raw_score), 1)
        else:
            bridge_score = 0.0

        if bridge_score >= 38.0 or len(spec_guides) >= 2:
            home_cid = comm_by_drug.get(inn, "Periferia")
            home_lbl = comm_label_by_id.get(home_cid, ATC1_LABELS_ES.get((entry.atc_code or "V")[:1], "Varios"))
            if deg >= 25 and p_coeff >= 0.70:
                role_es = (
                    f"Conector transversal mayor: enlaza {len(comm_hits)} comunidades terapéuticas "
                    f"({deg} cruces DDI curados; participación P={p_coeff:.2f})."
                )
            elif len(spec_guides) >= 2:
                role_es = (
                    f"Puente multiespecialidad compartido por {len(spec_guides)} guías clínicas "
                    f"({', '.join(guides_bridged_titles[:3])})."
                )
            else:
                role_es = (
                    f"Fármaco puente entre {len(comm_hits)} áreas terapéuticas "
                    f"({deg} enlaces DDI; participación P={p_coeff:.2f})."
                )

            item = GraphBridgeDrugItem(
                inn_en=inn,
                inn_es=entry.inn_es,
                atc_code=entry.atc_code or "",
                home_community_id=home_cid,
                home_community_label_es=home_lbl,
                ddi_degree=deg,
                participation_coeff=p_coeff,
                betweenness_norm=btw,
                communities_bridged_count=len(comm_hits),
                communities_bridged_labels_es=comms_bridged_labels,
                guidelines_bridged_count=len(spec_guides),
                guidelines_bridged_es=guides_bridged_titles[:4],
                bridge_score=bridge_score,
                bridge_role_es=role_es,
            )
            bridge_by_drug[inn] = item
            bridge_items.append(item)

    bridge_items.sort(key=lambda x: (-x.bridge_score, -x.ddi_degree, x.inn_es))

    # Layer 7: Topological Coverage & Isolated Node Audit
    cyp_nodes = set(ENZYME_ROLES_BY_DRUG.keys()) & all_inns
    pgx_nodes = set(CURATED_CPIC_BY_DRUG.keys()) & all_inns
    connected_clinical = ddi_nodes | cyp_nodes | pgx_nodes | set(drug_to_guides.keys()) | combo_nodes
    isolated_inns = sorted(all_inns - connected_clinical)
    iso_by_atc1 = dict(
        collections.Counter((DRUG_BY_INN_EN[x].atc_code or "V")[:1].upper() for x in isolated_inns).most_common()
    )

    gap_audit = GraphCoverageGapAudit(
        total_inns=len(all_inns),
        connected_clinical_inns=len(connected_clinical),
        connected_clinical_pct=round(100.0 * len(connected_clinical) / max(1, len(all_inns)), 1),
        ddi_covered_inns=len(ddi_nodes),
        cyp_covered_inns=len(cyp_nodes),
        pgx_covered_inns=len(pgx_nodes),
        guideline_covered_inns=len(drug_to_guides),
        isolated_count=len(isolated_inns),
        isolated_by_atc1=iso_by_atc1,
        isolated_sample=[
            {
                "inn_en": x,
                "inn_es": DRUG_BY_INN_EN[x].inn_es,
                "atc_code": DRUG_BY_INN_EN[x].atc_code or "",
                "is_supplement": x not in med_inns,
            }
            for x in isolated_inns[:30]
        ],
    )

    atlas = GraphAtlasResponse(
        total_inns=len(all_inns),
        medications_count=len(med_inns),
        supplements_count=len(all_inns) - len(med_inns),
        ddi_edges=ddi_edges,
        ddi_connected_components=len(comps),
        giant_component_nodes=giant_size,
        giant_component_pct=giant_pct,
        modularity_q=modularity_q,
        atc1_count=len(atc1_counter),
        atc3_count=len(atc3_members),
        atc4_count=len(atc4_members),
        communities_count=len(atlas_communities),
        atc1_distribution=[
            {
                "code": code,
                "label_es": ATC1_LABELS_ES.get(code, code),
                "count": cnt,
            }
            for code, cnt in atc1_counter.most_common()
        ],
        communities=atlas_communities,
        top_bridge_drugs=bridge_items[:45],
        cross_atc_siblings=cross_atc_siblings[:40],
        coverage_audit=gap_audit,
    )

    return _ComputedGraphState(
        atlas=atlas,
        comm_by_drug=comm_by_drug,
        comm_label_by_id=comm_label_by_id,
        bridge_by_drug=bridge_by_drug,
        ddi_adj=ddi_adj,
        atc4_members=atc4_members,
        drug_to_guides=drug_to_guides,
    )


def build_regimen_graph_insights(
    active_drugs: list[NormalizedDrug],
    graph_substitutes_generated: int = 0,
) -> RegimenGraphInsights | None:
    """Compute <1 ms graph insights (Specialty Bridge Drugs + Communities Touched) for an active regimen."""
    resolved = [d for d in active_drugs if d.resolved and d.inn_en in DRUG_BY_INN_EN]
    if not resolved:
        return None

    state = get_pharmacological_graph_state()

    # 1. Therapeutic communities touched by this patient's regimen
    touched_map: dict[str, list[str]] = collections.defaultdict(list)
    for d in resolved:
        cid = state.comm_by_drug.get(d.inn_en)
        if cid:
            touched_map[cid].append(d.inn_es.split(" (")[0])

    communities_touched = [
        RegimenCommunityTouch(
            community_id=cid,
            label_es=state.comm_label_by_id.get(cid, cid),
            drugs_es=sorted(set(names)),
        )
        for cid, names in sorted(touched_map.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    ]

    # 2. Active Specialty Bridge Drugs in this case (threshold tuned for true clinical signal)
    bridge_alerts: list[RegimenBridgeDrugAlert] = []
    seen_bridge: set[str] = set()
    for d in resolved:
        if d.inn_en in seen_bridge:
            continue
        b = state.bridge_by_drug.get(d.inn_en)
        if b is None:
            continue
        if b.bridge_score < 48.0 and b.guidelines_bridged_count < 2:
            continue
        seen_bridge.add(d.inn_en)
        tip_es = (
            f"{b.inn_es.split(' (')[0]} es un fármaco puente que conecta {b.communities_bridged_count} áreas terapéuticas "
            f"en la red de interacciones: siempre que otro especialista te indique un medicamento o suplemento nuevo "
            f"(antibióticos, analgésicos, antidepresivos o fitoterápicos), conviene verificarlo antes de empezar."
        )
        bridge_alerts.append(
            RegimenBridgeDrugAlert(
                inn_en=b.inn_en,
                inn_es=b.inn_es,
                home_community_label_es=b.home_community_label_es,
                ddi_degree=b.ddi_degree,
                participation_coeff=b.participation_coeff,
                betweenness_norm=b.betweenness_norm,
                communities_bridged_count=b.communities_bridged_count,
                communities_bridged_labels_es=b.communities_bridged_labels_es[:4],
                guidelines_bridged_es=b.guidelines_bridged_es[:3],
                bridge_score=b.bridge_score,
                bridge_role_es=b.bridge_role_es,
                patient_tip_es=tip_es,
            )
        )
    bridge_alerts.sort(key=lambda x: (-x.bridge_score, -x.ddi_degree))

    return RegimenGraphInsights(
        cross_specialty_span_count=len(communities_touched),
        communities_touched=communities_touched,
        bridge_drugs=bridge_alerts[:6],
        graph_substitutes_generated=graph_substitutes_generated,
        modularity_q_reference=state.atlas.modularity_q,
    )


def _candidate_cyp_clash_with_regimen(candidate_inn: str, other_drugs: list[NormalizedDrug]) -> tuple[bool, list[str]]:
    """Check if `candidate_inn` is a CYP/transporter substrate exposed to a strong/moderate inhibitor or inducer in `other_drugs`."""
    cand_roles = ENZYME_ROLES_BY_DRUG.get(candidate_inn, ())
    sub_enzymes = {r.enzyme for r in cand_roles if r.role == "substrate"} | set(
        _SUPPLEMENTAL_SUBSTRATE_ENZYMES.get(candidate_inn, ())
    )
    if not sub_enzymes:
        return False, []
    clashing: list[str] = []
    for od in other_drugs:
        for r in ENZYME_ROLES_BY_DRUG.get(od.inn_en, ()):
            if r.enzyme in sub_enzymes and r.role in ("inhibitor", "inducer") and r.strength in ("strong", "moderate"):
                clashing.append(f"{od.inn_es.split(' (')[0]} ({r.role[:3]}. {r.enzyme})")
    return bool(clashing), clashing


def _candidate_ddi_profile_vs_regimen(
    candidate_inn: str,
    other_drugs: list[NormalizedDrug],
) -> tuple[int, int, list[str]]:
    """Return (major_clashes, moderate_clashes, partner_names_es) for `candidate_inn` against `other_drugs`."""
    major = 0
    moderate = 0
    partners: list[str] = []
    for od in other_drugs:
        if od.inn_en == candidate_inn:
            continue
        hit = find_curated_ddi(candidate_inn, od.inn_en)
        if hit is None:
            continue
        if hit.severity == "major":
            major += 1
            partners.append(f"{od.inn_es.split(' (')[0]} (mayor)")
        elif hit.severity == "moderate":
            moderate += 1
            partners.append(f"{od.inn_es.split(' (')[0]} (mod.)")
    return major, moderate, partners


def _is_specialist_locked(entry: DrugEntry) -> bool:
    code = (entry.atc_code or "").strip().upper()
    if entry.product_category != "medication" or len(code) < 5:
        return True
    return any(code.startswith(pref) for pref in _SPECIALIST_LOCKED_ATC_PREFIXES)


def _jaccard_ddi(adj: dict[str, set[str]], a: str, b: str) -> float:
    na = adj.get(a, set())
    nb = adj.get(b, set())
    if not na or not nb:
        return 0.0
    return len(na & nb) / len(na | nb)


def build_graph_substitute_comparisons(
    active_drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    profile: PatientProfileInput,
    already_covered_triggers_en: set[str],
    max_new_tables: int = 2,
) -> list[FamilyAlternativeComparison]:
    """Graph-Powered Low-Clash Therapeutic Substitute Engine (evaluated live against the patient's regimen).

    Expands same-family lower-clash comparisons beyond the 9 hand-curated families to all eligible
    ATC-4 pharmacological families across the 1,006-INN cube, strictly blocking specialist-locked
    classes (cytotoxic oncology, transplant immunosuppressants, insulins, HIV/HCV, VKAs, lithium).
    """
    if max_new_tables <= 0 or len(active_drugs) < 2:
        return []

    state = get_pharmacological_graph_state()
    active_inns = {d.inn_en for d in active_drugs if d.resolved}
    allergy_blob = " ".join(a.lower() for a in profile.allergies)

    # Identify triggering active drugs with avoid_modify / adjust_monitor interactions not yet covered
    trigger_severity_score: dict[str, tuple[int, list[str]]] = {}
    for inter in interactions:
        if inter.actionability_tier not in ("avoid_modify", "adjust_monitor"):
            continue
        weight = 3 if inter.actionability_tier == "avoid_modify" else 1
        for inn in inter.involved_drugs_en:
            if inn in already_covered_triggers_en or inn not in DRUG_BY_INN_EN:
                continue
            entry = DRUG_BY_INN_EN[inn]
            if _is_specialist_locked(entry):
                continue
            prev_w, prev_titles = trigger_severity_score.get(inn, (0, []))
            if inter.title_es not in prev_titles:
                prev_titles = [*prev_titles, inter.title_es]
            trigger_severity_score[inn] = (prev_w + weight, prev_titles)

    ordered_triggers = sorted(
        trigger_severity_score.items(),
        key=lambda kv: (-kv[1][0], -len(state.ddi_adj.get(kv[0], ()))),
    )

    results: list[FamilyAlternativeComparison] = []
    used_atc4: set[str] = set()

    for trig_inn, (_score, reason_titles) in ordered_triggers:
        if len(results) >= max_new_tables:
            break
        trig_entry = DRUG_BY_INN_EN[trig_inn]
        atc4 = (trig_entry.atc_code or "").strip().upper()[:5]
        # Hard ontological guard (Ola 1 · v2.34.0): ONLY homogeneous single-mechanism ATC-4 families!
        # Closes all 97 heterogeneous ATC-4 buckets (e.g. N07XX, G04BX, J01XX, J01CR, R03AC, A10BX, B05XA, S01EC).
        if len(atc4) < 5 or atc4 in used_atc4 or atc4 not in SAFE_HOMOGENEOUS_ATC4:
            continue
        trig_tensor = infer_mechanistic_tensor(trig_inn)
        if trig_tensor.therapeutic_entity_role != "standalone_active":
            continue

        peers = [
            inn
            for inn in state.atc4_members.get(atc4, [])
            if inn in DRUG_BY_INN_EN
            and DRUG_BY_INN_EN[inn].product_category == "medication"
            and not _is_specialist_locked(DRUG_BY_INN_EN[inn])
            and (
                inn == trig_inn
                or (
                    infer_mechanistic_tensor(inn).therapeutic_entity_role == "standalone_active"
                    and infer_mechanistic_tensor(inn).substitute_policy != "never_suggest_auto"
                    and infer_mechanistic_tensor(inn).is_local_non_systemic == trig_tensor.is_local_non_systemic
                )
            )
        ]
        if len(peers) < 2:
            continue

        other_drugs = [d for d in active_drugs if d.resolved and d.inn_en != trig_inn]
        trig_maj, trig_mod, trig_partners = _candidate_ddi_profile_vs_regimen(trig_inn, other_drugs)
        trig_cyp_clash, trig_cyp_notes = _candidate_cyp_clash_with_regimen(trig_inn, other_drugs)
        trig_risk_rank = trig_maj * 100 + trig_mod * 20 + (15 if trig_cyp_clash else 0) + ACB_SCORE_BY_INN.get(trig_inn, 0) * 3

        scored_peers: list[tuple[int, float, FamilyAlternativeOption]] = []
        strictly_cleaner_exists = False

        for cand_inn in peers:
            cand_entry = DRUG_BY_INN_EN[cand_inn]
            is_cur = cand_inn in active_inns
            # Never propose high-alert/REMS/last-line agents (e.g. clozapine, methadone) as substitutes
            if not is_cur and cand_inn in _NEVER_SUGGEST_AS_SUBSTITUTE_INNS:
                continue
            # Respect basic declared beta-lactam / NSAID allergy guards
            if "penicil" in allergy_blob and (cand_entry.atc_code or "").startswith("J01C"):
                continue
            if ("aine" in allergy_blob or "nsaid" in allergy_blob) and (cand_entry.atc_code or "").startswith("M01A"):
                continue

            maj, mod, partners = _candidate_ddi_profile_vs_regimen(cand_inn, other_drugs)
            cyp_clash, cyp_notes = _candidate_cyp_clash_with_regimen(cand_inn, other_drugs)
            acb = ACB_SCORE_BY_INN.get(cand_inn, 0)
            pd_tags = PD_RISK_TAGS.get(cand_inn, set())
            qt_lbl = "Alto / vigilar QT" if "qt_prolongation" in pd_tags else "Bajo"
            jacc = _jaccard_ddi(state.ddi_adj, trig_inn, cand_inn)
            pk_pref_bonus = -8 if cand_inn in _CLEAN_PK_PREFERENCE_INNS else 0
            cand_risk_rank = (
                maj * 100
                + mod * 20
                + (25 if cyp_clash else 0)
                + acb * 3
                + (10 if "qt_prolongation" in pd_tags else 0)
                + pk_pref_bonus
            )

            if not is_cur and (maj < trig_maj or (maj == trig_maj and (mod < trig_mod or (trig_cyp_clash and not cyp_clash)))):
                strictly_cleaner_exists = True

            if maj > 0:
                note = f"{maj} cruce(s) mayor(es) con tu esquema ({', '.join(partners[:2])})"
            elif mod > 0:
                note = f"{mod} cruce(s) moderado(s) ({', '.join(partners[:2])})"
            elif cyp_clash:
                note = f"Posible choque metabólico con {', '.join(cyp_notes[:2])}"
            else:
                deg_global = len(state.ddi_adj.get(cand_inn, ()))
                note = (
                    f"0 choques DDI/CYP detectados con tu esquema actual "
                    f"(grado global en red: {deg_global})"
                )

            cyp_roles = ENZYME_ROLES_BY_DRUG.get(cand_inn, ())
            mech_short = cand_entry.therapeutic_class_es
            if cyp_roles:
                enz_list = ", ".join(sorted({r.enzyme for r in cyp_roles})[:3])
                mech_short = f"{cand_entry.therapeutic_class_es} · perfil {enz_list}"

            opt = FamilyAlternativeOption(
                inn_es=cand_entry.inn_es.split(" (")[0].strip(),
                inn_en=cand_inn,
                is_current_in_regimen=is_cur,
                has_cyp_clash=(maj > 0 or mod > 0 or cyp_clash),
                cyp_note_es=note,
                acb_score=acb,
                qt_risk_es=qt_lbl,
                renal_note_es="Ajustar según TFGe si ERC" if profile.has_known_ckd else "Habitual",
                public_formulary_es=f"Familia ATC {atc4} · verificar formulario local",
                therapeutic_function_es=_ATC4_FAMILY_LABELS_ES.get(atc4, cand_entry.therapeutic_class_es),
                mechanism_of_action_es=mech_short,
                is_graph_derived=True,
                regimen_major_clashes=maj,
                regimen_moderate_clashes=mod,
                structural_similarity_pct=round(jacc * 100),
            )
            scored_peers.append((cand_risk_rank, -len(state.ddi_adj.get(cand_inn, ())), opt))

        if not strictly_cleaner_exists:
            continue

        # Keep current drug(s) + top 4 cleanest substitutes sorted by lowest regimen risk rank
        current_opts = [o for _r, _d, o in scored_peers if o.is_current_in_regimen]
        alt_opts = [
            o for _r, _d, o in sorted(scored_peers, key=lambda t: (t[0], -t[1], t[2].inn_es))
            if not o.is_current_in_regimen
        ][:4]
        final_opts = [*current_opts, *alt_opts]
        if len(final_opts) < 2:
            continue

        used_atc4.add(atc4)
        fam_label = _ATC4_FAMILY_LABELS_ES.get(atc4, trig_entry.therapeutic_class_es)
        best_alt = alt_opts[0] if alt_opts else None
        if best_alt:
            trig_short = trig_entry.inn_es.split(" (")[0]
            if trig_maj > 0 or trig_mod > 0:
                clash_badge = (
                    f"Reducción de cruces en red: {trig_short} ({trig_maj} mayor/{trig_mod} mod.) "
                    f"→ {best_alt.inn_es} ({best_alt.regimen_major_clashes} mayor/{best_alt.regimen_moderate_clashes} mod.)"
                )
            elif trig_cyp_clash:
                clash_badge = (
                    f"Sin choque metabólico CYP: {trig_short} (bloqueo {', '.join(trig_cyp_notes[:1])}) "
                    f"→ {best_alt.inn_es} (0 choques DDI/CYP con tu esquema)"
                )
            else:
                clash_badge = f"Menor carga de cruces en red: {trig_short} → {best_alt.inn_es}"
        else:
            clash_badge = ""
        results.append(
            FamilyAlternativeComparison(
                family_id=f"graph_atc4_{atc4.lower()}",
                family_label_es=f"{fam_label} (Grafo multicapa · menor cruce)",
                therapeutic_function_es=fam_label,
                trigger_drug_es=trig_entry.inn_es.split(" (")[0],
                trigger_drug_en=trig_inn,
                trigger_reason_es=(
                    f"{reason_titles[0]} · Candidatos de la misma subfamilia {atc4} evaluados en vivo frente a tu esquema."
                    if reason_titles
                    else f"Evaluación de menor riesgo de cruce dentro de {atc4}."
                ),
                options=final_opts,
                shared_decision_note_es=(
                    "Comparación bibliográfica generada por el motor de grafos multicapa (No-SaMD): evalúa choques DDI, "
                    "CYP450, carga sedante (ACB) y QT frente al resto de tu esquema actual. La equivalencia de dosis y "
                    "selección final siempre corresponde al médico tratante."
                ),
                is_graph_derived=True,
                clash_reduction_badge_es=clash_badge,
            )
        )

    return results
