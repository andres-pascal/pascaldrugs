"use client";

import { useState } from "react";
import {
  Camera,
  Check,
  ClipboardCopy,
  Download,
  Lock,
  QrCode,
  ScanLine,
  ShieldAlert,
  Unlock,
} from "lucide-react";
import { QrCodeSvg } from "@/components/QrCodeSvg";
import { CubeQrCameraModal } from "./CubeQrCameraModal";
import {
  decodeCube31QrPayload,
  isCube31QrPayload,
  type CompactQrPayload,
  type CubeSliceResponse,
  type PassportExportResponse,
} from "@/lib/cube";

interface SpecialistPassportViewProps {
  response: CubeSliceResponse;
  passport: PassportExportResponse | null;
  loadingPassport: boolean;
  onExportPassport: (unlockVaultWithPin: boolean) => void;
}

export function SpecialistPassportView({
  response,
  passport,
  loadingPassport,
  onExportPassport,
}: SpecialistPassportViewProps) {
  const [pinInput, setPinInput] = useState("");
  const [antiAmyloidChecked, setAntiAmyloidChecked] = useState(false);
  const [vaultError, setVaultError] = useState<string | null>(null);
  const [qrScanInput, setQrScanInput] = useState("");
  const [decodedOffline, setDecodedOffline] = useState<CompactQrPayload | null>(null);
  const [decodeErr, setDecodeErr] = useState<string | null>(null);
  const [copiedQr, setCopiedQr] = useState(false);
  const [cameraOpen, setCameraOpen] = useState(false);

  const handleUnlockVault = () => {
    if (!antiAmyloidChecked) {
      setVaultError("Debes confirmar explícitamente el contexto clínico de evaluación anti-amiloide.");
      return;
    }
    if (pinInput.trim().length < 4) {
      setVaultError("Ingresa un PIN clínico local de al menos 4 dígitos.");
      return;
    }
    setVaultError(null);
    onExportPassport(true);
  };

  const handleDecodeOffline = (raw: string) => {
    setQrScanInput(raw);
    if (!raw.trim()) {
      setDecodedOffline(null);
      setDecodeErr(null);
      return;
    }
    if (!isCube31QrPayload(raw)) {
      setDecodedOffline(null);
      setDecodeErr("El código debe comenzar por 'CUBE31:' (pasaporte offline del Cubo v3.2).");
      return;
    }
    try {
      const parsed = decodeCube31QrPayload(raw);
      setDecodedOffline(parsed);
      setDecodeErr(null);
    } catch (err) {
      setDecodedOffline(null);
      setDecodeErr(err instanceof Error ? err.message : "No se pudo decodificar el código CUBE31.");
    }
  };

  const downloadFhir = () => {
    if (!passport?.fhir_r4_ips_lac_bundle) return;
    const blob = new Blob([JSON.stringify(passport.fhir_r4_ips_lac_bundle, null, 2)], {
      type: "application/fhir+json;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `pasaporte-genomico-fhir-ips-lac-${response.dominant_ancestry.toLowerCase()}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      {/* Offline U-PGx Compact QR Card + FHIR R4 / IPS-LAC Export */}
      <div className="rounded-2xl border border-teal-200 bg-white p-4 shadow-2xs sm:p-5">
        <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
          <div className="space-y-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-100 px-2.5 py-0.5 text-[11px] font-extrabold text-teal-950">
              <QrCode className="h-3.5 w-3.5" /> Pasaporte Genómico Offline (Estilo U-PGx · ≤1,8 KB · 0 % PHI)
            </span>
            <h2 className="text-base font-extrabold text-slate-900">
              Continuidad Longitudinal y Exportación HL7 FHIR R4 / IPS-LAC
            </h2>
            <p className="max-w-xl text-xs text-slate-600">
              El código QR comprime todo el perfil accionable en el propio código (funciona en urgencias o clínicas sin internet ni login). Complementado con Bundle estándar FHIR R4 compatible con OPS/PAHO LACPASS.
            </p>

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                type="button"
                disabled={loadingPassport}
                onClick={() => onExportPassport(false)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-bold text-white hover:bg-teal-900 disabled:opacity-50"
              >
                <QrCode className="h-3.5 w-3.5" />
                {loadingPassport ? "Generando Pasaporte…" : "Generar / Actualizar QR + FHIR"}
              </button>

              {passport?.fhir_r4_ips_lac_bundle && (
                <button
                  type="button"
                  onClick={downloadFhir}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-300 bg-indigo-50 px-3.5 py-2 text-xs font-bold text-indigo-950 hover:bg-indigo-100"
                >
                  <Download className="h-3.5 w-3.5" />
                  Descargar HL7 FHIR R4 / IPS-LAC (.json)
                </button>
              )}

              {passport?.qr_payload_encoded && (
                <button
                  type="button"
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(passport.qr_payload_encoded);
                      setCopiedQr(true);
                      setTimeout(() => setCopiedQr(false), 2000);
                    } catch {
                      // ignore
                    }
                  }}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-bold text-slate-800 hover:bg-slate-50"
                >
                  {copiedQr ? <Check className="h-3.5 w-3.5" /> : <ClipboardCopy className="h-3.5 w-3.5" />}
                  {copiedQr ? "Código CUBE31 copiado" : "Copiar CUBE31:"}
                </button>
              )}
            </div>
          </div>

          {passport?.qr_payload_encoded && (
            <div className="flex flex-col items-center gap-1.5 rounded-2xl border border-slate-200 bg-slate-50 p-3">
              <QrCodeSvg
                value={passport.qr_payload_encoded}
                size={156}
                expandable
                label="Pasaporte Genómico Offline CUBE31"
                fullscreenCaption="Escanea este QR en consulta o urgencias (100 % offline, 0 % PHI)"
              />
              <span className="text-[11px] font-bold text-teal-900">
                {passport.qr_payload_bytes} / 1.800 bytes{" "}
                {passport.qr_within_1800_byte_limit ? "✓" : "⚠"}
              </span>
            </div>
          )}
        </div>

        {/* Emergency Banners */}
        {passport && passport.emergency_banners.length > 0 && (
          <div className="mt-4 rounded-xl border border-rose-300 bg-rose-50 p-3 text-xs text-rose-950">
            <p className="flex items-center gap-1.5 font-extrabold text-rose-900">
              <ShieldAlert className="h-4 w-4" /> Banners Permanentes de Emergencia
            </p>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {passport.emergency_banners.map((b, i) => (
                <span key={i} className="rounded-lg bg-rose-700 px-2.5 py-1 text-[11px] font-extrabold text-white">
                  {b}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* PIN-Gated Conditional Vault (APOE e4/e4) */}
        {passport && passport.vaulted_findings_locked.length > 0 && (
          <div className="mt-4 rounded-xl border border-slate-300 bg-slate-50 p-3.5 text-xs space-y-2">
            <div className="flex items-center gap-1.5 font-extrabold text-slate-900">
              <Lock className="h-4 w-4 text-slate-700" />
              Bóveda Condicional Bloqueada: {passport.vaulted_findings_locked.join(", ")}
            </div>
            <p className="text-slate-600">
              Oculto por defecto para evitar daño psicosocial en tamizaje asintomático. Desbloquear únicamente en evaluación neurológica de riesgo ARIA para terapia anti-amiloide (FDA exige confirmación CLIA).
            </p>
            <label className="flex items-center gap-2 font-semibold text-slate-800">
              <input
                type="checkbox"
                checked={antiAmyloidChecked}
                onChange={(e) => setAntiAmyloidChecked(e.target.checked)}
              />
              Confirmo contexto clínico de evaluación anti-amiloide (lecanemab/donanemab)
            </label>
            <div className="flex flex-wrap items-center gap-2">
              <input
                type="password"
                value={pinInput}
                onChange={(e) => setPinInput(e.target.value)}
                placeholder="PIN clínico (4+ dígitos)"
                className="w-44 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
              />
              <button
                type="button"
                onClick={handleUnlockVault}
                className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-bold text-white hover:bg-slate-800"
              >
                <Unlock className="h-3.5 w-3.5" />
                Desbloquear Bóveda
              </button>
            </div>
            {vaultError && <p className="font-semibold text-rose-700">{vaultError}</p>}
          </div>
        )}
      </div>

      {/* Zero-Login Offline CUBE31: QR Reader (Paste / USB 2D Barcode Scanner Fallback for Desktop GPs) */}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs">
        <div className="flex items-center gap-2">
          <ScanLine className="h-4 w-4 text-teal-700" />
          <h3 className="text-sm font-extrabold text-slate-900">
            Lector Instantáneo Offline para Médicos sin Login (Pegar CUBE31: o Lector USB 2D)
          </h3>
        </div>
        <p className="mt-1 text-xs text-slate-600">
          Funciona 100 % en el navegador sin conexión ni servidor: escanea con un lector USB 2D de farmacia/hospital o pega un código <code>CUBE31:…</code>.
        </p>
        <div className="mt-2.5 flex flex-col gap-2 sm:flex-row">
          <input
            type="text"
            value={qrScanInput}
            onChange={(e) => handleDecodeOffline(e.target.value)}
            placeholder="CUBE31:eJx..."
            className="flex-1 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 font-mono text-xs text-slate-900"
          />
          <button
            type="button"
            onClick={() => setCameraOpen(true)}
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-teal-800 px-3 py-2 text-xs font-bold text-white hover:bg-teal-900"
          >
            <Camera className="h-3.5 w-3.5" />
            Escanear con cámara
          </button>
          {passport?.qr_payload_encoded && (
            <button
              type="button"
              onClick={() => handleDecodeOffline(passport.qr_payload_encoded)}
              className="rounded-xl border border-teal-300 bg-teal-50 px-3 py-2 text-xs font-bold text-teal-900 hover:bg-teal-100"
            >
              Probar QR actual
            </button>
          )}
        </div>
        {cameraOpen && (
          <CubeQrCameraModal
            onDetected={(raw) => handleDecodeOffline(raw)}
            onClose={() => setCameraOpen(false)}
          />
        )}
        {decodeErr && <p className="mt-1.5 text-xs font-semibold text-rose-700">{decodeErr}</p>}
        {decodedOffline && (
          <div className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50/60 p-3.5 text-xs space-y-2">
            <p className="font-extrabold text-emerald-950">
              Decodificado offline ✓ · Motor v{decodedOffline.v} · Ancestría {decodedOffline.anc} · KB{" "}
              <code>{decodedOffline.kb}</code>
            </p>
            {decodedOffline.emg.length > 0 && (
              <p className="font-extrabold text-rose-800">
                EMERGENCIAS: {decodedOffline.emg.join(" | ")}
              </p>
            )}
            <div className="grid gap-1.5 sm:grid-cols-2">
              {decodedOffline.pgx.map((item, idx) => (
                <div key={idx} className="rounded-lg bg-white p-2 ring-1 ring-emerald-200">
                  <span className="font-extrabold text-slate-900">
                    {item.g} (Tier {item.t} · {item.st})
                  </span>
                  <p className="text-[11px] text-slate-700">{item.act}</p>
                </div>
              ))}
            </div>
            {decodedOffline.bld.length > 0 && (
              <p className="text-[11px] font-semibold text-amber-900">
                Puntos ciegos declarados: {decodedOffline.bld.join(", ")}
              </p>
            )}
          </div>
        )}
      </section>

      {/* Geneticist / Biologist Molecular Provenance Drawer */}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs">
        <h3 className="text-sm font-extrabold text-slate-900">
          Cajón Técnico de Procedencia Biológica (Genetista / Biólogo — FDA Criterio 4)
        </h3>
        <p className="mt-0.5 text-xs text-slate-600">
          Verificación transparente por locus: ensayo de origen, rsID/HGVS, coordenadas/build, DP/GQ/VAF, faseado y códigos internos del motor v{response.engine_version}.
        </p>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] uppercase text-slate-600">
              <tr>
                <th className="px-2.5 py-2">Locus / Dominio</th>
                <th className="px-2.5 py-2">Estado Epistémico</th>
                <th className="px-2.5 py-2">Fuente / Grado</th>
                <th className="px-2.5 py-2">rsID / HGVS</th>
                <th className="px-2.5 py-2">Build / DP / GQ</th>
                <th className="px-2.5 py-2">Subcódigos QC</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {response.cells.map((cell) => {
                const p = cell.provenance_detail || {};
                return (
                  <tr key={cell.cell_id}>
                    <td className="px-2.5 py-2 font-extrabold text-slate-900">{cell.gene_or_domain}</td>
                    <td className="px-2.5 py-2">
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-bold">
                        {cell.credibility_verdict.epistemic_state}
                      </span>
                    </td>
                    <td className="px-2.5 py-2 text-slate-700">
                      {String(p.source_label || p.source_platform || cell.coordinates.d1_assay_credibility.split("|")[0])}
                      {p.source_lab_grade ? ` (${String(p.source_lab_grade)})` : ""}
                    </td>
                    <td className="px-2.5 py-2 font-mono text-[11px] text-slate-700">
                      {[p.rsid, p.hgvs_c].filter(Boolean).join(" · ") || "—"}
                    </td>
                    <td className="px-2.5 py-2 font-mono text-[11px] text-slate-700">
                      {[
                        p.build ? String(p.build) : null,
                        p.dp !== undefined && p.dp !== null ? `DP:${String(p.dp)}` : null,
                        p.gq !== undefined && p.gq !== null ? `GQ:${String(p.gq)}` : null,
                      ]
                        .filter(Boolean)
                        .join(" ") || "—"}
                    </td>
                    <td className="px-2.5 py-2 font-mono text-[10px] text-slate-600">
                      {cell.credibility_verdict.subcodes.join(", ") || "—"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
