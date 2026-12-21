"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  ArrowLeft,
  BookOpenCheck,
  GraduationCap,
  HeartHandshake,
  QrCode,
  ShieldCheck,
  Stethoscope,
  User,
  Zap,
} from "lucide-react";
import {
  DEMO_SLICE_PRESETS,
  exportCubePassport,
  fetchCubeKbManifest,
  LIFE_EVENT_TRIGGERS,
  queryCubeV31,
  type AudienceLens,
  type ChildPughClass,
  type CubeQueryRequest,
  type CubeSliceResponse,
  type KbManifestStatus,
  type PassportExportResponse,
  type ReconciledEvidenceBundle,
} from "@/lib/cube";
import { CubeEvidenceCoveragePanel } from "./CubeEvidenceCoveragePanel";
import { CubeIngestionPanel } from "./CubeIngestionPanel";
import { CubeLearningTutorial } from "./CubeLearningTutorial";
import { CubePolygenicRiskPanel } from "./CubePolygenicRiskPanel";
import { GpBrief90sView } from "./GpBrief90sView";
import { PatientCubeView } from "./PatientCubeView";
import { SpecialistPassportView } from "./SpecialistPassportView";

type ActiveTab = AudienceLens | "EVIDENCE_COVERAGE" | "POLYGENIC_RISK";

export function CubeWorkspaceClient() {
  const [request, setRequest] = useState<CubeQueryRequest>(DEMO_SLICE_PRESETS[0].request);
  const [activeTab, setActiveTab] = useState<ActiveTab>("PATIENT_PLAIN");
  const [response, setResponse] = useState<CubeSliceResponse | null>(null);
  const [passport, setPassport] = useState<PassportExportResponse | null>(null);
  const [manifest, setManifest] = useState<KbManifestStatus | null>(null);
  const [loading, setLoading] = useState(false);
  const [loadingPassport, setLoadingPassport] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isWgsSubdomain, setIsWgsSubdomain] = useState(false);
  const [tutorialOpen, setTutorialOpen] = useState(false);
  const [focusedFeatureKey, setFocusedFeatureKey] = useState<string | null>(null);
  const [ingestionStats, setIngestionStats] = useState<{
    totalRawLinesScanned: number;
    sourceCount: number;
    sourceLabels: string[];
  } | null>(null);

  useEffect(() => {
    if (typeof window !== "undefined" && window.location.hostname.startsWith("wgs.")) {
      setIsWgsSubdomain(true);
    }
  }, []);

  const runQuery = useCallback(async (nextReq: CubeQueryRequest) => {
    setLoading(true);
    setError(null);
    try {
      const res = await queryCubeV31(nextReq);
      setResponse(res);
      setPassport(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No fue posible consultar el Cubo en este momento. Intenta de nuevo en unos segundos.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchCubeKbManifest()
      .then(setManifest)
      .catch(() => {
        /* non-fatal */
      });
    runQuery(DEMO_SLICE_PRESETS[0].request);
  }, [runQuery]);

  const updateAndRun = (updater: (prev: CubeQueryRequest) => CubeQueryRequest) => {
    const next = updater(request);
    setRequest(next);
    runQuery(next);
  };

  const handleExportPassport = async (unlockVaultWithPin: boolean) => {
    setLoadingPassport(true);
    try {
      const res = await exportCubePassport({
        cube_query: request,
        include_fhir_bundle: true,
        unlock_vault_with_clinician_pin: unlockVaultWithPin,
        patient_pseudonym: request.case_id || "ANON-CUBE31",
      });
      setPassport(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error exportando Pasaporte.");
    } finally {
      setLoadingPassport(false);
    }
  };

  const handleSelectTab = (tab: ActiveTab) => {
    setActiveTab(tab);
    if (tab === "EVIDENCE_COVERAGE" || tab === "POLYGENIC_RISK") {
      // Ensure patient_card audit is available if coming from GP view
      if (request.audience !== "PATIENT_PLAIN") {
        updateAndRun((prev) => ({ ...prev, audience: "PATIENT_PLAIN" }));
      }
      return;
    }
    updateAndRun((prev) => ({ ...prev, audience: tab }));
    if (tab === "SPECIALIST_LONGITUDINAL_PASSPORT") {
      setTimeout(() => {
        exportCubePassport({
          cube_query: { ...request, audience: tab },
          include_fhir_bundle: true,
          unlock_vault_with_clinician_pin: false,
          patient_pseudonym: request.case_id || "ANON-CUBE31",
        })
          .then(setPassport)
          .catch(() => {});
      }, 50);
    }
  };

  const handleInspectFeatureEvidence = (featureKey: string) => {
    setFocusedFeatureKey(featureKey);
    handleSelectTab("EVIDENCE_COVERAGE");
    if (typeof window !== "undefined") {
      setTimeout(() => {
        document
          .getElementById("dossier-evidencia-caracteristica")
          ?.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 60);
    }
  };

  const handleApplyReconciled = (bundle: ReconciledEvidenceBundle) => {
    setFocusedFeatureKey(null);
    setIngestionStats({
      totalRawLinesScanned: bundle.totalRawLinesScanned || 0,
      sourceCount: bundle.sourceCount || 1,
      sourceLabels: bundle.sourceLabels || [],
    });
    updateAndRun((prev) => ({
      ...prev,
      case_id: "LOCAL_MULTI_SOURCE",
      assay: bundle.primaryAssay,
      patient: {
        ...prev.patient,
        ...(bundle.inferredAncestry && bundle.inferredAncestry.confidence !== "INSUFICIENTE"
          ? { ancestry_weights: bundle.inferredAncestry.weights }
          : {}),
        ...(bundle.inferredSex && bundle.inferredSex.inferredSex !== "INDETERMINATE"
          ? { sex: bundle.inferredSex.inferredSex }
          : {}),
      },
      variants: bundle.variants,
    }));
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-[#F2FBF9] via-[#F7F9FA] to-white text-slate-900">
      {/* Top Navigation & Tutorial / Zero-PHI Governance Header */}
      <header className="no-print sticky top-0 z-30 border-b border-teal-100 bg-white/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            {isWgsSubdomain ? (
              <a
                href="https://drugsconcomitant.com"
                className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-bold text-slate-700 hover:bg-slate-100"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Pascal
              </a>
            ) : (
              <Link
                href="/"
                className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-bold text-slate-700 hover:bg-slate-100"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Pascal
              </Link>
            )}
            <div>
              <h1 className="text-base font-extrabold tracking-tight text-slate-900 sm:text-lg">
                Cubo Genómico de Consulta y Acciones{" "}
                <span className="rounded-md bg-teal-100 px-1.5 py-0.5 text-xs font-extrabold text-teal-800">
                  v3.2
                </span>
              </h1>
              <p className="text-[11px] text-slate-600">
                Entiende tus resultados genéticos · Qué es creíble y qué falta · Acciones cotidianas y resumen para tu médico
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <button
              type="button"
              onClick={() => setTutorialOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-amber-500 to-orange-500 px-3 py-1.5 text-xs font-extrabold text-white shadow-xs transition hover:from-amber-600 hover:to-orange-600"
            >
              <GraduationCap className="h-4 w-4" />
              Tutorial: cómo leer estos datos
            </button>
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 font-bold text-emerald-900 ring-1 ring-emerald-200">
              <ShieldCheck className="h-3.5 w-3.5" />
              Sin guardar datos personales
              <span className="hidden text-[9px] text-emerald-700 sm:inline">(0% PHI)</span>
            </span>
            {manifest && (
              <span className="hidden rounded-full bg-slate-100 px-2.5 py-1 font-mono text-[10px] font-semibold text-slate-600 lg:inline-block">
                Evidencia v{manifest.kb_version} ✓
              </span>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-5 px-4 py-5 sm:px-6">
        {/* Ingestion, Multi-Source Reconciler, Complementary Clinical Scores & Demo Slices */}
        <div className="no-print">
          <CubeIngestionPanel
            activeRequest={request}
            onLoadPreset={(presetReq) => {
              setFocusedFeatureKey(null);
              setIngestionStats(null);
              setRequest(presetReq);
              setActiveTab(presetReq.audience);
              runQuery(presetReq);
            }}
            onApplyReconciledSources={handleApplyReconciled}
            onUpdatePatientMeta={(patch) =>
              updateAndRun((prev) => ({
                ...prev,
                patient: { ...prev.patient, ...patch },
              }))
            }
            onUpdateDrugs={(activeDrugs, plannedDrugs) =>
              updateAndRun((prev) => ({
                ...prev,
                exposures: {
                  ...prev.exposures,
                  active_drugs: activeDrugs,
                  planned_drugs: plannedDrugs,
                },
              }))
            }
          />
        </div>

        {/* 6 Life-Event Triggers */}
        <section className="no-print rounded-3xl border border-amber-200/80 bg-gradient-to-r from-amber-50/70 via-white to-orange-50/50 p-4 shadow-2xs">
          <p className="flex items-center gap-1.5 text-xs font-extrabold text-slate-900">
            <Zap className="h-4 w-4 text-amber-600" />
            ¿Va a ocurrir algo nuevo en tu salud? (activa al instante los hallazgos que importan en ese momento):
          </p>
          <div className="mt-2.5 flex flex-wrap gap-2">
            {LIFE_EVENT_TRIGGERS.map((ev) => (
              <button
                key={ev.id}
                type="button"
                title={ev.shortDesc}
                onClick={() =>
                  updateAndRun((prev) => {
                    const nextPlanned = ev.suggestedDrug
                      ? Array.from(new Set([...prev.exposures.planned_drugs, ev.suggestedDrug]))
                      : prev.exposures.planned_drugs;
                    return {
                      ...prev,
                      patient: { ...prev.patient, ...(ev.patchPatient || {}) },
                      exposures: {
                        ...prev.exposures,
                        trigger_type: ev.triggerType,
                        planned_drugs: nextPlanned,
                      },
                    };
                  })
                }
                className="rounded-xl border border-amber-200 bg-white px-3 py-1.5 text-xs font-bold text-slate-800 shadow-2xs transition hover:border-teal-500 hover:bg-teal-50 hover:text-teal-950"
              >
                {ev.label}
              </button>
            ))}
          </div>
        </section>

        {/* 6 Switchable Lenses (4 Audiences + Dedicated Polygenic Risk & Evidence Coverage Modules) */}
        <div className="no-print flex flex-wrap gap-2">
          {(
            [
              ["PATIENT_PLAIN", "Para ti (Día a día)", User, "from-teal-600 to-emerald-600"],
              ["POLYGENIC_RISK", "Riesgo Poligénico (Acumulado)", Activity, "from-cyan-600 to-teal-600"],
              ["CAREGIVER_PROXY", "Para Cuidador/a", HeartHandshake, "from-sky-600 to-cyan-600"],
              ["EVIDENCE_COVERAGE", "Evidencia y Qué Cubre tu Prueba", BookOpenCheck, "from-violet-600 to-indigo-600"],
              ["GP_PRIMARY_CARE_1PAGE", "Resumen para tu Médico (90 s)", Stethoscope, "from-indigo-600 to-blue-700"],
              ["SPECIALIST_LONGITUDINAL_PASSPORT", "Pasaporte QR y Datos Técnicos", QrCode, "from-slate-800 to-slate-900"],
            ] as const
          ).map(([tab, label, Icon, grad]) => {
            const active = activeTab === tab;
            return (
              <button
                key={tab}
                type="button"
                onClick={() => handleSelectTab(tab)}
                className={`inline-flex items-center gap-1.5 rounded-2xl border px-3.5 py-2.5 text-xs font-extrabold transition ${
                  active
                    ? `border-transparent bg-gradient-to-r ${grad} text-white shadow-sm`
                    : "border-slate-200 bg-white text-slate-800 hover:border-teal-400 hover:bg-teal-50"
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
              </button>
            );
          })}
        </div>

        {/* Status / Error */}
        {error && (
          <div className="rounded-2xl border border-rose-300 bg-rose-50 p-4 text-xs font-bold text-rose-900">
            {error}
          </div>
        )}

        {loading && (
          <div className="rounded-2xl border border-teal-200 bg-white p-6 text-center text-sm font-bold text-teal-900">
            Analizando tu perfil con el Cubo de Evidencia…
          </div>
        )}

        {/* Active Tab Output */}
        {!loading && response && (
          <>
            {(activeTab === "PATIENT_PLAIN" || activeTab === "CAREGIVER_PROXY") && (
              <PatientCubeView
                response={response}
                caregiverMode={activeTab === "CAREGIVER_PROXY"}
                onOpenTutorial={() => setTutorialOpen(true)}
                onOpenEvidenceTab={() => handleSelectTab("EVIDENCE_COVERAGE")}
                onOpenPolygenicTab={() => handleSelectTab("POLYGENIC_RISK")}
                onInspectFeatureEvidence={handleInspectFeatureEvidence}
              />
            )}

            {activeTab === "POLYGENIC_RISK" && (
              <CubePolygenicRiskPanel
                request={request}
                response={response}
                onUpdatePrsInputs={(nextPrs) =>
                  updateAndRun((prev) => ({
                    ...prev,
                    prs_inputs: nextPrs,
                  }))
                }
                onInspectFeatureEvidence={handleInspectFeatureEvidence}
              />
            )}

            {activeTab === "EVIDENCE_COVERAGE" && (
              <CubeEvidenceCoveragePanel
                request={request}
                response={response}
                manifest={manifest}
                ingestionStats={ingestionStats}
                focusedFeatureKey={focusedFeatureKey}
                onSelectFeatureKey={setFocusedFeatureKey}
              />
            )}

            {activeTab === "GP_PRIMARY_CARE_1PAGE" && (
              <GpBrief90sView
                response={response}
                egfr={request.patient.egfr}
                childPugh={request.patient.child_pugh}
                crpMgL={request.patient.crp_mg_l}
                onUpdateClinicalLabs={(patch: {
                  egfr?: number | null;
                  child_pugh?: ChildPughClass;
                  crp_mg_l?: number | null;
                }) =>
                  updateAndRun((prev) => ({
                    ...prev,
                    patient: { ...prev.patient, ...patch },
                  }))
                }
              />
            )}

            {activeTab === "SPECIALIST_LONGITUDINAL_PASSPORT" && (
              <SpecialistPassportView
                response={response}
                passport={passport}
                loadingPassport={loadingPassport}
                onExportPassport={handleExportPassport}
              />
            )}

            <footer className="rounded-2xl border border-slate-200 bg-white/90 p-3.5 text-center text-[11px] text-slate-600">
              {response.no_samd_disclaimer}
            </footer>
          </>
        )}
      </main>

      {/* Interactive 5-Step Tutorial Modal */}
      {tutorialOpen && <CubeLearningTutorial onClose={() => setTutorialOpen(false)} />}
    </div>
  );
}
