"use client";

import Link from "next/link";
import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Clock,
  Layers,
  Pill,
  Plus,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  X,
  Zap,
} from "lucide-react";
import { Footer } from "@/components/Footer";
import { analyzeMedications, optimizeRegimen, searchDrugs } from "@/lib/api";
import { APP_VERSION } from "@/lib/brand";
import { filterAndRecrownProblemOptions } from "@/lib/viableUniverse";
import type {
  AnalyzeResponse,
  ClinicalLensId,
  DrugSearchItem,
  PatientProfileInput,
  PregnancyTrimester,
  RegimenOptimizeResponse,
} from "@/lib/types";

const QUICK_EXAMPLES: { label: string; drugs: string[]; note: string }[] = [
  {
    label: "Clopidogrel + Omeprazol",
    drugs: ["Clopidogrel", "Omeprazol"],
    note: "CYP2C19 · IBP alternativo + SmPC §4.8",
  },
  {
    label: "Warfarina + Claritromicina + Simvastatina",
    drugs: ["Warfarina", "Claritromicina", "Simvastatina"],
    note: "MBI + sangrado + rabdomiólisis",
  },
  {
    label: "Amiodarona + Digoxina + Simvastatina",
    drugs: ["Amiodarona", "Digoxina", "Simvastatina"],
    note: "Cola ultra-larga PK + margen estrecho",
  },
  {
    label: "Enalapril + HCTZ + Ibuprofeno",
    drugs: ["Enalapril", "Hidroclorotiazida", "Ibuprofeno"],
    note: "Triple Whammy renal + Boxed Warning",
  },
];

const LENS_OPTIONS: { id: ClinicalLensId; label: string; short: string }[] = [
  { id: "bap_mbe_balanced", label: "BAP-Rx Equilibrado", short: "⚖️ Equilibrado" },
  { id: "acute_organ_safety", label: "Seguridad Orgánica", short: "🛡️ Órganos" },
  { id: "minimal_mechanistic_friction", label: "Mínima Fricción CYP", short: "🧬 Mín. CYP" },
  { id: "pk_stability_washout", label: "Estabilidad PK / Lavado", short: "⏱️ PK / Lavado" },
  { id: "low_ram_tolerability", label: "Menor Carga RAM", short: "💊 Menor RAM" },
];

function splitPastedMeds(raw: string): string[] {
  return raw
    .split(/[\n,;+]+/)
    .map((s) => s.replace(/^\s*\d+[.)\-]\s*/, "").trim())
    .filter((s) => s.length >= 2 && s.length <= 120);
}

export function QuickRadarClient() {
  const [meds, setMeds] = useState<string[]>([]);
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<DrugSearchItem[]>([]);
  const [searching, setSearching] = useState(false);

  // Minimal 1-click optional patient chips (zero long forms!)
  const [isOlderFrail, setIsOlderFrail] = useState(false);
  const [hasCkd, setHasCkd] = useState(false);
  const [hasCirrhosis, setHasCirrhosis] = useState(false);
  const [isPregnant, setIsPregnant] = useState(false);
  const [trimester, setTrimester] = useState<PregnancyTrimester>("unspecified");

  // Analysis + 5-Layer Optimizer results
  const [running, setRunning] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [optimization, setOptimization] = useState<RegimenOptimizeResponse | null>(null);
  const [elapsedMs, setElapsedMs] = useState<number | null>(null);

  // 0 ms client-side Lens Switcher + Stock Cross-Out + Top-3 Vital toggle
  const [activeLensId, setActiveLensId] = useState<ClinicalLensId>("bap_mbe_balanced");
  const [crossedOutInns, setCrossedOutInns] = useState<string[]>([]);
  const [showAllDdis, setShowAllDdis] = useState(false);

  const searchAbortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    const cleaned = query.trim();
    if (cleaned.length < 2 || /[\n,;]/.test(cleaned)) {
      setSuggestions([]);
      setSearching(false);
      return;
    }
    const timer = window.setTimeout(async () => {
      searchAbortRef.current?.abort();
      const ctrl = new AbortController();
      searchAbortRef.current = ctrl;
      setSearching(true);
      try {
        const res = await searchDrugs(cleaned, "CO", ctrl.signal, "es");
        setSuggestions(res.slice(0, 7));
      } catch {
        setSuggestions([]);
      } finally {
        setSearching(false);
      }
    }, 170);
    return () => window.clearTimeout(timer);
  }, [query]);

  function addMedNames(rawItems: string[]) {
    setMeds((prev) => {
      const seen = new Set(prev.map((m) => m.toLowerCase()));
      const next = [...prev];
      for (const item of rawItems) {
        const clean = item.trim();
        if (!clean || seen.has(clean.toLowerCase())) continue;
        if (next.length >= 20) break;
        seen.add(clean.toLowerCase());
        next.push(clean);
      }
      return next;
    });
  }

  function handleAddSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    const parts = splitPastedMeds(trimmed);
    addMedNames(parts.length > 0 ? parts : [trimmed]);
    setQuery("");
    setSuggestions([]);
  }

  function buildProfile(): PatientProfileInput {
    return {
      age_band: isOlderFrail ? "80+" : isPregnant ? "18-39" : "40-64",
      country_iso2: "CO",
      sex: isPregnant ? "female" : "unspecified",
      pregnant: isPregnant,
      pregnancy_trimester: isPregnant ? trimester : "unspecified",
      lactating: false,
      pregnant_or_lactating: isPregnant,
      renal_status: hasCkd ? "moderate_ckd" : "normal",
      hepatic_status: hasCirrhosis ? "impaired" : "normal",
      hepatic_child_pugh: hasCirrhosis ? "child_b" : "none",
      care_setting: meds.length >= 10 ? "outpatient_complex" : "outpatient",
      treatment_duration: "chronic",
      exposures: [],
      is_frail_older_adult: isOlderFrail,
      known_genotypes: [],
    };
  }

  async function runRadarCheck(overrideMeds?: string[]) {
    const targetMeds = overrideMeds ?? meds;
    if (targetMeds.length < 1 || running) return;
    setRunning(true);
    setErrorMsg(null);
    setCrossedOutInns([]);
    setShowAllDdis(false);
    const t0 = performance.now();
    const profile = buildProfile();

    try {
      const [anRes, optRes] = await Promise.all([
        analyzeMedications({
          medications: targetMeds,
          profile,
          lang: "es",
          use_live_apis: false,
        }),
        optimizeRegimen({
          medications: targetMeds,
          profile,
          decision_lens: activeLensId,
          lang: "es",
          use_live_apis: false,
        }).catch(() => null),
      ]);
      setAnalysis(anRes);
      setOptimization(optRes);
      setElapsedMs(Math.round(performance.now() - t0));
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "No fue posible evaluar los medicamentos en este momento.",
      );
    } finally {
      setRunning(false);
    }
  }

  const crossedSet = useMemo(() => new Set(crossedOutInns), [crossedOutInns]);

  const radarSummary = useMemo(() => {
    if (!analysis) return null;
    const majorDdis = (analysis.interactions || []).filter((i) => i.severity === "major");
    const modDdis = (analysis.interactions || []).filter((i) => i.severity === "moderate");
    const dups = analysis.duplicate_alerts || [];
    const problems = optimization?.conflict_problems || [];
    const criticalProblems = problems.filter((p) => p.severity === "critical");

    const pvItems = (analysis.drugs || [])
      .map((d) => d.pharmacovigilance)
      .filter((p): p is NonNullable<typeof p> => Boolean(p));
    const boxedDrugs = pvItems.filter((p) => p.boxed_warning_present);
    const emaTriDrugs = pvItems.filter((p) => p.additional_monitoring_triangle);
    const drivingDrugs = pvItems.filter((p) => p.cima_driving_warning);
    const pregAlerts = pvItems.filter((p) => Boolean(p.pregnancy_alert_es));
    const organAlerts = pvItems.flatMap((p) =>
      (p.organ_function_alerts_es || []).map((msg) => ({ drug: p.drug_inn_es, msg })),
    );

    // Collect unique TransitionPkProtocols & SmPC §4.8 badges across recrowned problem winners
    const pkCards: { id: string; headline: string; washout?: string | null; steady?: string | null; accum?: string | null }[] = [];
    const seenPk = new Set<string>();
    const smpcBadges: { drug: string; badge: string }[] = [];
    const seenSmpc = new Set<string>();

    const recrownedProblems = problems.map((prob) => {
      const view = filterAndRecrownProblemOptions(prob, crossedSet, 4, activeLensId);
      const winner =
        view.primaryVisible.find((o) => o.option_id === view.effectiveBapWinnerId) ||
        view.primaryVisible[0] ||
        null;
      for (const opt of view.primaryVisible.slice(0, 3)) {
        const pk = opt.transition_pk_protocol;
        if (pk && !seenPk.has(pk.headline_es)) {
          seenPk.add(pk.headline_es);
          pkCards.push({
            id: `${prob.problem_id}:${pk.headline_es}`,
            headline: pk.headline_es,
            washout: pk.washout_window_es,
            steady: pk.steady_state_recheck_es,
            accum: pk.accumulation_caution_es,
          });
        }
        if (opt.smpc_tolerability_badge_es) {
          const dName = opt.replacement_drug_es || opt.source_drug_es || "";
          const key = `${dName}:${opt.smpc_tolerability_badge_es}`;
          if (!seenSmpc.has(key)) {
            seenSmpc.add(key);
            smpcBadges.push({ drug: dName, badge: opt.smpc_tolerability_badge_es });
          }
        }
      }
      return { prob, view, winner };
    });

    const isRed = majorDdis.length > 0 || criticalProblems.length > 0 || dups.some((d) => d.severity === "major") || pregAlerts.length > 0;
    const isAmber = !isRed && (modDdis.length > 0 || problems.length > 0 || boxedDrugs.length > 0 || emaTriDrugs.length > 0 || organAlerts.length > 0);
    const status: "red" | "amber" | "green" = isRed ? "red" : isAmber ? "amber" : "green";

    return {
      status,
      majorDdis,
      modDdis,
      allDdis: analysis.interactions || [],
      dups,
      recrownedProblems,
      boxedDrugs,
      emaTriDrugs,
      drivingDrugs,
      pregAlerts,
      organAlerts,
      pkCards: pkCards.slice(0, 6),
      smpcBadges: smpcBadges.slice(0, 8),
      adrClusters: optimization?.adr_tolerability_before || null,
      acbTotal: analysis.anticholinergic_burden?.total_acb_score ?? 0,
    };
  }, [analysis, optimization, activeLensId, crossedSet]);

  const fullAppHref = useMemo(() => {
    if (meds.length === 0) return "/";
    return `/?meds=${encodeURIComponent(meds.join(","))}`;
  }, [meds]);

  const anyContextChip = isOlderFrail || hasCkd || hasCirrhosis || isPregnant;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Compact Header */}
      <header className="border-b border-slate-200 bg-white/95 backdrop-blur-xs">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-bold text-slate-700 transition hover:border-teal-300 hover:bg-teal-50 hover:text-teal-900"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Análisis Completo
            </Link>
            <div>
              <div className="flex items-center gap-2">
                <Zap className="h-4 w-4 text-amber-500" aria-hidden="true" />
                <span className="text-sm font-extrabold tracking-tight text-slate-950">
                  Radar Rápido Multicapa
                </span>
                <span className="rounded-full bg-teal-100 px-2 py-0.5 text-[10px] font-extrabold text-teal-900">
                  v{APP_VERSION} · 0 % PHI
                </span>
              </div>
              <p className="text-[11px] text-slate-600">
                Solo escribe los medicamentos → alertas y veredicto en las 5 capas clínicas en &lt;10 s
              </p>
            </div>
          </div>
          <Link
            href={fullAppHref}
            className="inline-flex items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-teal-900"
          >
            Ir a vista completa (horario · PGx · PDF)
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-5xl space-y-5 px-4 py-6 sm:px-6">
        {/* 1-Field Ultra-Fast Input Card */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h1 className="text-base font-extrabold text-slate-950 sm:text-lg">
              ¿Chocan estos medicamentos? Verificación rápida en 5 capas
            </h1>
            <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-700">
              No-SaMD · Motor 100 % offline-first
            </span>
          </div>

          <form onSubmit={handleAddSubmit} className="relative flex flex-col gap-2 sm:flex-row">
            <div className="relative flex-1">
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Escribe o pega medicamentos (ej: Clopidogrel, Omeprazol, Warfarina)..."
                aria-label="Agregar medicamentos para verificación rápida"
                className="w-full rounded-xl border border-slate-300 bg-slate-50/70 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-teal-600 focus:bg-white focus:outline-none"
              />
              {suggestions.length > 0 && (
                <ul
                  role="listbox"
                  aria-label="Sugerencias de medicamentos"
                  className="absolute z-30 mt-1 max-h-60 w-full overflow-auto rounded-xl border border-slate-200 bg-white p-1 shadow-lg"
                >
                  {suggestions.map((item) => {
                    const label = item.matched_alias
                      ? `${item.matched_alias} (${item.inn_es})`
                      : item.inn_es;
                    return (
                      <li key={`${item.inn_en}:${item.inn_es}:${item.matched_alias || ""}`}>
                        <button
                          type="button"
                          onClick={() => {
                            addMedNames([item.preferred_add_value || item.inn_es]);
                            setQuery("");
                            setSuggestions([]);
                          }}
                          className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-xs hover:bg-teal-50"
                        >
                          <span className="font-bold text-slate-900">{label}</span>
                          <span className="text-[10.5px] text-slate-500">{item.therapeutic_class_es}</span>
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}
              {searching && (
                <span className="pointer-events-none absolute right-3 top-3 text-[11px] text-slate-400">
                  Buscando...
                </span>
              )}
            </div>
            <button
              type="submit"
              disabled={!query.trim()}
              className="inline-flex min-h-[42px] items-center justify-center gap-1.5 rounded-xl border border-teal-700 bg-teal-50 px-4 py-2 text-xs font-extrabold text-teal-900 transition hover:bg-teal-100 disabled:opacity-40"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Agregar
            </button>
            <button
              type="button"
              disabled={meds.length === 0 || running}
              onClick={() => void runRadarCheck()}
              className="inline-flex min-h-[42px] items-center justify-center gap-1.5 rounded-xl bg-indigo-900 px-5 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-indigo-950 disabled:opacity-40"
            >
              <Zap className="h-4 w-4 text-amber-300" aria-hidden="true" />
              {running ? "Evaluando 5 capas..." : `Verificar (${meds.length})`}
            </button>
          </form>

          {/* Selected Medication Pills */}
          {meds.length > 0 ? (
            <div className="flex flex-wrap items-center gap-2">
              {meds.map((m) => (
                <span
                  key={m}
                  className="inline-flex items-center gap-1.5 rounded-full border border-teal-200 bg-teal-50 px-3 py-1 text-xs font-bold text-teal-950"
                >
                  <Pill className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                  {m}
                  <button
                    type="button"
                    aria-label={`Quitar ${m}`}
                    onClick={() => setMeds((prev) => prev.filter((x) => x !== m))}
                    className="rounded-full p-0.5 text-teal-700 hover:bg-teal-200 hover:text-teal-950"
                  >
                    <X className="h-3 w-3" />
                  </button>
                </span>
              ))}
              <button
                type="button"
                onClick={() => {
                  setMeds([]);
                  setAnalysis(null);
                  setOptimization(null);
                  setErrorMsg(null);
                }}
                className="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-semibold text-slate-500 hover:bg-slate-100 hover:text-slate-800"
              >
                <Trash2 className="h-3 w-3" aria-hidden="true" />
                Limpiar
              </button>
            </div>
          ) : (
            <div className="space-y-1.5">
              <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wide">
                Probar en 1 clic (ejemplos clínicos reales):
              </span>
              <div className="flex flex-wrap gap-2">
                {QUICK_EXAMPLES.map((ex) => (
                  <button
                    key={ex.label}
                    type="button"
                    onClick={() => {
                      setMeds(ex.drugs);
                      void runRadarCheck(ex.drugs);
                    }}
                    className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-left transition hover:border-indigo-300 hover:bg-indigo-50"
                  >
                    <div className="text-xs font-bold text-slate-900">{ex.label}</div>
                    <div className="text-[10.5px] text-slate-600">{ex.note}</div>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* 4 Optional 1-Click Clinical Context Chips */}
          <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3 text-xs">
            <span className="inline-flex items-center gap-1 text-[11px] font-bold text-slate-500">
              <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />
              Contexto rápido opcional:
            </span>
            <button
              type="button"
              aria-pressed={isOlderFrail}
              onClick={() => setIsOlderFrail((v) => !v)}
              className={`rounded-full px-3 py-1 text-[11px] font-bold transition ${
                isOlderFrail
                  ? "bg-amber-700 text-white"
                  : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              ≥65 años / Frágil (Beers)
            </button>
            <button
              type="button"
              aria-pressed={hasCkd}
              onClick={() => setHasCkd((v) => !v)}
              className={`rounded-full px-3 py-1 text-[11px] font-bold transition ${
                hasCkd
                  ? "bg-indigo-800 text-white"
                  : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              ERC / Riñón
            </button>
            <button
              type="button"
              aria-pressed={hasCirrhosis}
              onClick={() => setHasCirrhosis((v) => !v)}
              className={`rounded-full px-3 py-1 text-[11px] font-bold transition ${
                hasCirrhosis
                  ? "bg-purple-800 text-white"
                  : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              Cirrosis / Hígado
            </button>
            <button
              type="button"
              aria-pressed={isPregnant}
              onClick={() => {
                setIsPregnant((v) => !v);
                if (isPregnant) setTrimester("unspecified");
              }}
              className={`rounded-full px-3 py-1 text-[11px] font-bold transition ${
                isPregnant
                  ? "bg-rose-700 text-white"
                  : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              Embarazo
            </button>
            {isPregnant && (
              <select
                aria-label="Trimestre en Radar Rápido"
                value={trimester}
                onChange={(e) => setTrimester(e.target.value as PregnancyTrimester)}
                className="rounded-lg border border-rose-300 bg-rose-50 px-2 py-1 text-[11px] font-bold text-rose-950"
              >
                <option value="unspecified">Trimestre: cualquiera</option>
                <option value="t1">T1 (1–13 sem)</option>
                <option value="t2">T2 (14–27 sem)</option>
                <option value="t3">T3 (≥28 sem)</option>
              </select>
            )}
          </div>
        </section>

        {errorMsg && (
          <div className="rounded-2xl border border-rose-300 bg-rose-50 p-4 text-xs font-semibold text-rose-900">
            {errorMsg}
          </div>
        )}

        {/* Unified 5-Layer Verdict Screen */}
        {analysis && radarSummary && (
          <div className="space-y-4">
            {/* Semaphore Headline Banner */}
            <section
              className={`rounded-2xl border p-5 shadow-xs ${
                radarSummary.status === "red"
                  ? "border-rose-300 bg-rose-50/90 text-rose-950"
                  : radarSummary.status === "amber"
                    ? "border-amber-300 bg-amber-50/90 text-amber-950"
                    : "border-emerald-300 bg-emerald-50/90 text-emerald-950"
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  {radarSummary.status === "red" ? (
                    <AlertOctagon className="mt-0.5 h-6 w-6 shrink-0 text-rose-700" aria-hidden="true" />
                  ) : radarSummary.status === "amber" ? (
                    <AlertTriangle className="mt-0.5 h-6 w-6 shrink-0 text-amber-700" aria-hidden="true" />
                  ) : (
                    <CheckCircle2 className="mt-0.5 h-6 w-6 shrink-0 text-emerald-700" aria-hidden="true" />
                  )}
                  <div className="space-y-1">
                    <h2 className="text-base font-extrabold">
                      {radarSummary.status === "red"
                        ? "Alerta clínica relevante detectada — revisar alternativas BAP-Rx abajo"
                        : radarSummary.status === "amber"
                          ? "Precaución / vigilancia dirigida — sin bloqueos mayores directos"
                          : "Sin alertas críticas ni mayores detectadas en el perfil evaluado"}
                    </h2>
                    <p className="text-xs leading-relaxed opacity-90">
                      {analysis.overall_headline_clinical_es}
                    </p>
                  </div>
                </div>
                {elapsedMs !== null && (
                  <span className="rounded-full bg-white/80 px-2.5 py-1 font-mono-code text-[11px] font-bold text-slate-800 ring-1 ring-slate-200">
                    ⚡ {elapsedMs} ms
                  </span>
                )}
              </div>

              {/* KPI Strip */}
              <div className="mt-3.5 grid grid-cols-2 gap-2 sm:grid-cols-4">
                <div className="rounded-xl bg-white/85 px-3 py-2 ring-1 ring-slate-200/80">
                  <div className="text-[10.5px] font-semibold text-slate-500">Cruces mayores</div>
                  <div className="text-base font-extrabold text-slate-950">{radarSummary.majorDdis.length}</div>
                </div>
                <div className="rounded-xl bg-white/85 px-3 py-2 ring-1 ring-slate-200/80">
                  <div className="text-[10.5px] font-semibold text-slate-500">Nodos BAP-Rx resueltos</div>
                  <div className="text-base font-extrabold text-slate-950">{radarSummary.recrownedProblems.length}</div>
                </div>
                <div className="rounded-xl bg-white/85 px-3 py-2 ring-1 ring-slate-200/80">
                  <div className="text-[10.5px] font-semibold text-slate-500">Guardia PK / Lavado</div>
                  <div className="text-base font-extrabold text-slate-950">{radarSummary.pkCards.length}</div>
                </div>
                <div className="rounded-xl bg-white/85 px-3 py-2 ring-1 ring-slate-200/80">
                  <div className="text-[10.5px] font-semibold text-slate-500">Boxed / EMA ▲</div>
                  <div className="text-base font-extrabold text-slate-950">
                    {radarSummary.boxedDrugs.length} / {radarSummary.emaTriDrugs.length}
                  </div>
                </div>
              </div>

              {!anyContextChip && (
                <p className="mt-3 rounded-lg bg-white/70 px-3 py-1.5 text-[11px] text-slate-700 ring-1 ring-slate-200/80">
                  <strong>Alcance rápido (No-SaMD):</strong> evaluado con perfil adulto estándar (función renal y hepática normal, sin embarazo). Activa los chips de contexto arriba o abre el Análisis Completo si tu paciente tiene ERC, cirrosis, ≥65 años o gestación.
                </p>
              )}
            </section>

            {/* CAPA 1: DDI & Mechanism */}
            <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="inline-flex items-center gap-1.5 text-sm font-extrabold text-slate-950">
                  <ShieldAlert className="h-4 w-4 text-rose-700" aria-hidden="true" />
                  Capa 1 · Interacciones (DDI), Duplicidades y Vías CYP/Transporte
                </h3>
                {radarSummary.allDdis.length > 3 && (
                  <button
                    type="button"
                    onClick={() => setShowAllDdis((v) => !v)}
                    className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-bold text-slate-700 hover:bg-slate-100"
                  >
                    {showAllDdis ? "Mostrar solo Top-3" : `Ver todas (${radarSummary.allDdis.length})`}
                  </button>
                )}
              </div>
              {radarSummary.allDdis.length === 0 && radarSummary.dups.length === 0 ? (
                <p className="text-xs text-emerald-800 font-semibold">
                  ✓ Sin interacciones farmacocinéticas/farmacodinámicas ni duplicidades detectadas entre los fármacos ingresados.
                </p>
              ) : (
                <div className="space-y-2">
                  {radarSummary.dups.map((dup) => (
                    <div
                      key={`dup:${dup.inn_en}:${dup.title_es}`}
                      className="rounded-xl border border-rose-200 bg-rose-50/70 p-3 text-xs"
                    >
                      <div className="font-extrabold text-rose-950">Duplicidad: {dup.title_es}</div>
                      <p className="mt-0.5 text-rose-900">{dup.clinical_detail_es}</p>
                    </div>
                  ))}
                  {(showAllDdis ? radarSummary.allDdis : radarSummary.allDdis.slice(0, 3)).map((ddi) => (
                    <div
                      key={ddi.finding_id}
                      className={`rounded-xl border p-3 text-xs ${
                        ddi.severity === "major"
                          ? "border-rose-200 bg-rose-50/60"
                          : "border-amber-200 bg-amber-50/50"
                      }`}
                    >
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold uppercase ${
                            ddi.severity === "major"
                              ? "bg-rose-700 text-white"
                              : "bg-amber-700 text-white"
                          }`}
                        >
                          {ddi.severity === "major" ? "Mayor / Crítica" : "Moderada"}
                        </span>
                        <span className="font-extrabold text-slate-950">{ddi.title_es}</span>
                      </div>
                      <p className="mt-1 leading-relaxed text-slate-700">{ddi.management_es}</p>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* CAPA 2: BAP-Rx 5-Lens Verdict + 0ms Stock Cross-Out */}
            <section className="rounded-2xl border border-indigo-200 bg-white p-4 shadow-xs space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="inline-flex items-center gap-1.5 text-sm font-extrabold text-indigo-950">
                  <Sparkles className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                  Capa 2 · Veredicto BAP-Rx (Pirámide I–IV · 5 Lentes · Stock en 0 ms)
                </h3>
                {crossedOutInns.length > 0 && (
                  <button
                    type="button"
                    onClick={() => setCrossedOutInns([])}
                    className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-[11px] font-bold text-indigo-900 hover:bg-indigo-100"
                  >
                    <RotateCcw className="h-3 w-3" aria-hidden="true" />
                    Restaurar stock tachado ({crossedOutInns.length})
                  </button>
                )}
              </div>

              {/* 0 ms 5-Lens Switcher */}
              <div className="flex flex-wrap gap-1.5" role="group" aria-label="Selector de lente clínico BAP-Rx en 0 ms">
                {LENS_OPTIONS.map((lens) => (
                  <button
                    key={lens.id}
                    type="button"
                    aria-pressed={activeLensId === lens.id}
                    onClick={() => setActiveLensId(lens.id)}
                    className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                      activeLensId === lens.id
                        ? "bg-indigo-900 text-white shadow-2xs"
                        : "border border-slate-200 bg-slate-50 text-slate-700 hover:bg-indigo-50"
                    }`}
                  >
                    {lens.short}
                  </button>
                ))}
              </div>

              {radarSummary.recrownedProblems.length === 0 ? (
                <p className="text-xs font-semibold text-emerald-800">
                  ✓ No se requieren sustituciones activas en el Grafo BAP-Rx para este esquema.
                </p>
              ) : (
                <div className="space-y-2.5">
                  {radarSummary.recrownedProblems.slice(0, 6).map(({ prob, winner }) => (
                    <div
                      key={prob.problem_id}
                      className="rounded-xl border border-indigo-100 bg-indigo-50/35 p-3 text-xs space-y-1.5"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-extrabold text-slate-950">{prob.title_es}</span>
                        {prob.decision_geometry && (
                          <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-indigo-900 ring-1 ring-indigo-200">
                            {prob.decision_geometry === "robust_consensus"
                              ? "Consenso 5 lentes"
                              : prob.decision_geometry === "explicit_tradeoff"
                                ? "Trade-off entre lentes"
                                : "Viabilidad acotada"}
                          </span>
                        )}
                      </div>
                      {winner && (
                        <div className="rounded-lg border border-teal-200 bg-white p-2.5 space-y-1">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-extrabold text-teal-950">★ {winner.title_es}</span>
                            {winner.replacement_drug_inn_en &&
                              (winner.action_type === "switch_drug" || winner.action_type === "add_enabler") && (
                                <button
                                  type="button"
                                  onClick={() =>
                                    setCrossedOutInns((prev) =>
                                      prev.includes(winner.replacement_drug_inn_en!.toLowerCase())
                                        ? prev
                                        : [...prev, winner.replacement_drug_inn_en!.toLowerCase()],
                                    )
                                  }
                                  className="rounded-md border border-slate-300 bg-slate-50 px-2 py-0.5 text-[10px] font-bold text-slate-700 hover:border-rose-300 hover:bg-rose-50 hover:text-rose-900"
                                >
                                  No hay {winner.replacement_drug_es || winner.replacement_drug_inn_en} (tachar 0 ms)
                                </button>
                              )}
                          </div>
                          {winner.bap_evidence_weight_label_es && (
                            <div className="text-[10.5px] font-semibold text-indigo-800">
                              ▲ {winner.bap_evidence_weight_label_es}
                            </div>
                          )}
                          <p className="text-[11px] text-slate-700">
                            {winner.bap_rationale_es || winner.mbe_guideline_basis_es || winner.mechanism_basis_es}
                          </p>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* CAPAS 3, 4 y 5 en cuadrícula limpia */}
            <div className="grid gap-4 md:grid-cols-3">
              {/* CAPA 3: PK-Temporal */}
              <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs space-y-2">
                <h3 className="inline-flex items-center gap-1.5 text-xs font-extrabold text-slate-950">
                  <Clock className="h-4 w-4 text-amber-700" aria-hidden="true" />
                  Capa 3 · Guardia PK-Temporal
                </h3>
                {radarSummary.pkCards.length === 0 ? (
                  <p className="text-[11.5px] text-slate-600">
                    Sin ventanas obligatorias de lavado, cola ultra-larga ni des-inducción activas.
                  </p>
                ) : (
                  <ul className="space-y-2 text-[11px]">
                    {radarSummary.pkCards.map((pk) => (
                      <li key={pk.id} className="rounded-lg border border-amber-200 bg-amber-50/70 p-2">
                        <div className="font-bold text-amber-950">{pk.headline}</div>
                        {pk.washout && <p className="mt-0.5 text-amber-900">{pk.washout}</p>}
                        {pk.steady && <p className="mt-0.5 text-slate-700">{pk.steady}</p>}
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              {/* CAPA 4: RAM 7-Cluster & SmPC §4.8 */}
              <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs space-y-2">
                <h3 className="inline-flex items-center gap-1.5 text-xs font-extrabold text-slate-950">
                  <Activity className="h-4 w-4 text-teal-700" aria-hidden="true" />
                  Capa 4 · RAM &amp; SmPC §4.8
                </h3>
                <div className="text-[11px] font-semibold text-slate-700">
                  Carga anticolinérgica (ACB):{" "}
                  <span className={radarSummary.acbTotal >= 3 ? "font-extrabold text-rose-700" : "font-bold text-teal-800"}>
                    {radarSummary.acbTotal}
                  </span>
                </div>
                {radarSummary.adrClusters &&
                  radarSummary.adrClusters.clusters.some((c) => c.band !== "bajo") && (
                    <div className="flex flex-wrap gap-1">
                      {radarSummary.adrClusters.clusters
                        .filter((c) => c.band !== "bajo")
                        .slice(0, 4)
                        .map((c) => (
                          <span
                            key={c.cluster_id}
                            className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                              c.band === "elevado"
                                ? "bg-rose-100 text-rose-900"
                                : "bg-amber-100 text-amber-950"
                            }`}
                          >
                            {c.label_es} ({c.band})
                          </span>
                        ))}
                    </div>
                  )}
                {radarSummary.smpcBadges.length > 0 ? (
                  <ul className="space-y-1 text-[11px]">
                    {radarSummary.smpcBadges.slice(0, 4).map((b) => (
                      <li key={`${b.drug}:${b.badge}`} className="rounded-md bg-teal-50 px-2 py-1 text-teal-950">
                        <strong>{b.drug}:</strong> {b.badge}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-[11px] text-slate-600">
                    Evaluación mecanística sin sesgo por conteos crudos FAERS.
                  </p>
                )}
              </section>

              {/* CAPA 5: Offline Regulatory (FDA Boxed / EMA ▲) */}
              <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs space-y-2">
                <h3 className="inline-flex items-center gap-1.5 text-xs font-extrabold text-slate-950">
                  <Layers className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                  Capa 5 · Regulatoria 100 % Offline
                </h3>
                {radarSummary.boxedDrugs.length === 0 &&
                radarSummary.emaTriDrugs.length === 0 &&
                radarSummary.pregAlerts.length === 0 &&
                radarSummary.organAlerts.length === 0 ? (
                  <p className="text-[11.5px] text-emerald-800 font-semibold">
                    ✓ Sin Boxed Warnings ni Triángulo Negro EMA ▲ en los fármacos consultados.
                  </p>
                ) : (
                  <ul className="space-y-1.5 text-[11px]">
                    {radarSummary.emaTriDrugs.map((p) => (
                      <li key={`tri:${p.drug_inn_en}`} className="rounded-lg bg-slate-900 px-2 py-1 font-bold text-white">
                        ▲ {p.drug_inn_es}: Seguimiento adicional EMA/AEMPS
                      </li>
                    ))}
                    {radarSummary.boxedDrugs.slice(0, 4).map((p) => (
                      <li key={`box:${p.drug_inn_en}`} className="rounded-lg border border-rose-200 bg-rose-50 px-2 py-1 text-rose-950">
                        <strong>Boxed · {p.drug_inn_es}:</strong>{" "}
                        {(p.boxed_warning_excerpt || "").slice(0, 140)}
                      </li>
                    ))}
                    {radarSummary.pregAlerts.slice(0, 2).map((p) => (
                      <li key={`preg:${p.drug_inn_en}`} className="rounded-lg border border-rose-300 bg-rose-100/70 px-2 py-1 text-rose-950">
                        <strong>Embarazo · {p.drug_inn_es}:</strong>{" "}
                        {(p.pregnancy_alert_es || "").slice(0, 140)}
                      </li>
                    ))}
                    {radarSummary.drivingDrugs.length > 0 && (
                      <li className="rounded-lg bg-amber-50 px-2 py-1 font-semibold text-amber-950">
                        🚗 Precaución conducción: {radarSummary.drivingDrugs.map((d) => d.drug_inn_es).join(", ")}
                      </li>
                    )}
                  </ul>
                )}
              </section>
            </div>

            {/* Bottom Bridge to Full Cockpit */}
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-teal-200 bg-gradient-to-r from-teal-50 to-indigo-50 p-4">
              <div className="flex items-center gap-2 text-xs text-slate-800">
                <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
                <span>
                  ¿Necesitas <strong>horario posológico, farmacogenómica (PGx), petitorio completo o Dossier PDF</strong>?
                </span>
              </div>
              <Link
                href={fullAppHref}
                className="inline-flex items-center gap-1.5 rounded-xl bg-teal-800 px-4 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-teal-900"
              >
                Abrir en Análisis Completo con estos fármacos
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </div>
          </div>
        )}
      </main>

      <Footer viewMode="professional" />
    </div>
  );
}
