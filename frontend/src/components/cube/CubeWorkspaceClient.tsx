"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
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
import { CubeIngestionPanel } from "./CubeIngestionPanel";
import { GpBrief90sView } from "./GpBrief90sView";
import { PatientCubeView } from "./PatientCubeView";
import { SpecialistPassportView } from "./SpecialistPassportView";

export function CubeWorkspaceClient() {
  const [request, setRequest] = useState<CubeQueryRequest>(DEMO_SLICE_PRESETS[0].request);
  const [response, setResponse] = useState<CubeSliceResponse | null>(null);
  const [passport, setPassport] = useState<PassportExportResponse | null>(null);
  const [manifest, setManifest] = useState<KbManifestStatus | null>(null);
  const [loading, setLoading] = useState(false);
  const [loadingPassport, setLoadingPassport] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isWgsSubdomain, setIsWgsSubdomain] = useState(false);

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
          : "No fue posible consultar el Cubo v3.1. Verifica que el backend esté activo.",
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

  const handleSwitchAudience = (lens: AudienceLens) => {
    updateAndRun((prev) => ({ ...prev, audience: lens }));
    if (lens === "SPECIALIST_LONGITUDINAL_PASSPORT") {
      // Auto-build compact QR + FHIR when switching to Specialist Passport
      setTimeout(() => {
        exportCubePassport({
          cube_query: { ...request, audience: lens },
          include_fhir_bundle: true,
          unlock_vault_with_clinician_pin: false,
          patient_pseudonym: request.case_id || "ANON-CUBE31",
        })
          .then(setPassport)
          .catch(() => {});
      }, 50);
    }
  };

  const handleApplyReconciled = (bundle: ReconciledEvidenceBundle) => {
    updateAndRun((prev) => ({
      ...prev,
      case_id: "LOCAL_MULTI_SOURCE",
      assay: bundle.primaryAssay,
      variants: bundle.variants,
    }));
  };

  return (
    <div className="min-h-screen bg-[#F7F9F8] text-slate-900">
      {/* Top Navigation & Zero-PHI Governance Header */}
      <header className="no-print sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-md">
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
                Cubo de Consulta y de Acciones <span className="text-teal-700">v3.1</span>
              </h1>
              <p className="text-[11px] text-slate-600">
                Credibilidad Post-Prueba · Siguiente Examen Exacto · Acciones Día a Día · Brief APS &lt;90 s · Pasaporte QR/FHIR
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-1 font-bold text-amber-900 ring-1 ring-amber-200">
              Beta Privada · URL directa (noindex)
            </span>
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 font-bold text-emerald-900 ring-1 ring-emerald-200">
              <ShieldCheck className="h-3.5 w-3.5" />0 % PHI · Stateless RAM
            </span>
            {manifest && (
              <span className="hidden rounded-full bg-slate-100 px-2.5 py-1 font-mono font-semibold text-slate-700 sm:inline-block">
                KB v{manifest.kb_version} · {manifest.verified ? "SHA256 ✓" : "WARN"} ({manifest.bundle_sha256.slice(0, 10)})
              </span>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-5 px-4 py-5 sm:px-6">
        {/* Ingestion, Multi-Source Reconciler & Demo Slices */}
        <div className="no-print">
          <CubeIngestionPanel
            activeRequest={request}
            onLoadPreset={(presetReq) => {
              setRequest(presetReq);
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

        {/* 6 Life-Event Trigger Bar ("¿Va a pasar algo nuevo en tu salud?") */}
        <section className="no-print rounded-2xl border border-slate-200 bg-white p-3.5 shadow-2xs">
          <p className="flex items-center gap-1.5 text-xs font-extrabold text-slate-800">
            <Zap className="h-3.5 w-3.5 text-amber-600" />
            Disparadores por Evento Vital (despierta hallazgos dormidos justo cuando importan):
          </p>
          <div className="mt-2 flex flex-wrap gap-1.5">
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
                className="rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-bold text-slate-800 transition hover:border-teal-400 hover:bg-teal-50"
              >
                {ev.label}
              </button>
            ))}
          </div>
        </section>

        {/* 4 Switchable Audience Lenses (D6) */}
        <div className="no-print flex flex-wrap gap-2">
          {(
            [
              ["PATIENT_PLAIN", "Lente Paciente (Día a día)", User],
              ["CAREGIVER_PROXY", "Lente Cuidador/a", HeartHandshake],
              ["GP_PRIMARY_CARE_1PAGE", "Brief Médico APS (90 s)", Stethoscope],
              ["SPECIALIST_LONGITUDINAL_PASSPORT", "Pasaporte QR / FHIR / Genetista", QrCode],
            ] as const
          ).map(([lens, label, Icon]) => {
            const active = request.audience === lens;
            return (
              <button
                key={lens}
                type="button"
                onClick={() => handleSwitchAudience(lens)}
                className={`inline-flex items-center gap-1.5 rounded-xl border px-3.5 py-2 text-xs font-extrabold transition ${
                  active
                    ? "border-teal-800 bg-teal-800 text-white shadow-xs"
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
            Evaluando coordenadas 6D del Cubo v3.1 (credibilidad, calibración multi-ancestría y fenoconversión)…
          </div>
        )}

        {/* Active Lens Output */}
        {!loading && response && (
          <>
            {(request.audience === "PATIENT_PLAIN" || request.audience === "CAREGIVER_PROXY") && (
              <PatientCubeView
                response={response}
                caregiverMode={request.audience === "CAREGIVER_PROXY"}
              />
            )}

            {request.audience === "GP_PRIMARY_CARE_1PAGE" && (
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

            {request.audience === "SPECIALIST_LONGITUDINAL_PASSPORT" && (
              <SpecialistPassportView
                response={response}
                passport={passport}
                loadingPassport={loadingPassport}
                onExportPassport={handleExportPassport}
              />
            )}

            <footer className="rounded-xl border border-slate-200 bg-white/80 p-3 text-center text-[11px] text-slate-600">
              {response.no_samd_disclaimer}
            </footer>
          </>
        )}
      </main>
    </div>
  );
}
