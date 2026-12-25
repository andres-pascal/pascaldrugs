"use client";

import Link from "next/link";
import { ArrowLeft, Building2, Mail, Scale, ShieldCheck } from "lucide-react";
import { APP_VERSION, CATALOG_METRICS, IS_NATIVE_SHELL } from "@/lib/brand";

export function TerminosClient() {
  return (
    <main className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <div className="mb-6">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-teal-800 shadow-xs transition hover:border-teal-300 hover:bg-teal-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Volver a Concomitant Pascal
        </Link>
      </div>

      <article className="space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
        <header className="space-y-2 border-b border-slate-100 pb-5">
          <div className="inline-flex items-center gap-2 rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-800">
            <Scale className="h-3.5 w-3.5" aria-hidden="true" />
            Términos de Uso · Aviso Legal · v{APP_VERSION}
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            {IS_NATIVE_SHELL
              ? "Términos de Uso y Aviso Legal"
              : "Términos de Uso, Licencias y Contacto Institucional"}
          </h1>
          <p className="text-sm leading-relaxed text-slate-600">
            {IS_NATIVE_SHELL ? (
              <>
                Condiciones aplicables al uso gratuito de <strong>Concomitant Pascal</strong> en sus
                entornos para pacientes, cuidadores y profesionales de la salud (100 % No-SaMD · 0 % PHI).
              </>
            ) : (
              <>
                Condiciones aplicables al uso de <strong>Concomitant Pascal</strong> (<code>drugsconcomitant.com</code>) en
                sus entornos gratuitos para pacientes/cuidadores y en sus módulos profesionales e institucionales.
              </>
            )}
          </p>
        </header>

        <section className="space-y-2 text-sm leading-relaxed text-slate-700">
          <h2 className="text-base font-bold text-slate-900">1. Naturaleza del servicio y alcance No-SaMD</h2>
          <p>
            Concomitant Pascal es una plataforma de referencia bibliográfica, alfabetización farmacológica y
            organización de esquemas de medicamentos basada en fuentes públicas verificables (CPIC CC0, FDA/OpenFDA,
            AEMPS CIMA RISP, EMA EPAR y RxNorm). <strong>No es un Producto Sanitario ni software dispositivo médico (No-SaMD)</strong>,
            no diagnostica enfermedades, no realiza prescripción automática ni reemplaza el juicio clínico independiente
            de médicos o químicos farmacéuticos.
          </p>
          <p className="text-xs text-slate-600">
            <strong>EN Summary:</strong> Concomitant Pascal is an educational and bibliographic pharmacological
            reference tool aligned with Non-Device CDS Criterion 4. It is not a medical device (Non-SaMD), does not
            diagnose or prescribe, and every clinical decision remains solely with the licensed clinician or pharmacist.
          </p>
        </section>

        <section className="space-y-2 text-sm leading-relaxed text-slate-700">
          <h2 className="text-base font-bold text-slate-900">2. Arquitectura 0 % PHI y uso prohibido de datos identificables</h2>
          <p>
            El usuario se compromete a <strong>no ingresar datos personales identificables de pacientes (PHI)</strong>{" "}
            —como nombres completos, RUT/DNI/CPF/CURP, números de historia clínica o direcciones— en campos libres ni
            consultas al servidor. Los botiquines, perfiles locales, lectura OCR de recetas y análisis de archivos
            genómicos operan localmente en el dispositivo del usuario. Consulta la{" "}
            <Link href="/privacidad" className="font-semibold text-teal-800 underline">
              Política de Privacidad (0 % PHI)
            </Link>
            .
          </p>
        </section>

        <section className="space-y-2 text-sm leading-relaxed text-slate-700">
          <h2 className="text-base font-bold text-slate-900">
            {IS_NATIVE_SHELL
              ? "3. Acceso gratuito y Propiedad Intelectual"
              : "3. Acceso gratuito para pacientes, Pascal Pro y Entorno Hospitalario B2B"}
          </h2>
          <ul className="list-disc space-y-1.5 pl-5">
            <li>
              <strong>Pacientes y Cuidadores (Para mí / Cuidador/a):</strong> acceso completo gratuito a pastillero,
              alertas esenciales, escáner local, farmacogenómica educativa y Tarjeta de Urgencias.
            </li>
            {!IS_NATIVE_SHELL ? (
              <li>
                <strong>Pascal Pro Clínico y Licencias Institucionales:</strong> activación sin cuentas mediante llaves
                criptográficas firmadas <strong>Ed25519</strong> con vigencia explícita. El entorno Hospitalario cubre
                hasta <strong>40 medicamentos</strong> con abordaje nutricional, hepático, metabólico y renal, y admite
                adecuación de protocolos institucionales o basados en stock bajo acuerdo comercial específico.
              </li>
            ) : (
              <li>
                <strong>Aplicación móvil v1.0 (100 % gratuita):</strong> todas las herramientas de consulta, alertas de
                interacciones, Radar Rápido multicapa y pastillero con alarmas locales se ofrecen sin cuentas, sin
                anuncios y sin compras dentro de la aplicación.
              </li>
            )}
            <li>
              <strong>Propiedad Intelectual:</strong> el código fuente, curación original del Cubo Comercial Limpio (
              {CATALOG_METRICS.inns} principios activos, {CATALOG_METRICS.combos} FDC, {CATALOG_METRICS.ddis} DDI
              curadas) e identidad visual son propiedad reservada de Concomitant Pascal. Queda prohibida la
              reventa o redistribución comercial no autorizada.
            </li>
          </ul>
        </section>

        <section className="space-y-2 text-sm leading-relaxed text-slate-700">
          <h2 className="text-base font-bold text-slate-900">4. Limitación de responsabilidad y vigencia</h2>
          <p>
            El servicio se ofrece «tal cual» con actualizaciones mensuales programadas y monitoreo continuo de
            disponibilidad.{" "}
            {!IS_NATIVE_SHELL && (
              <>
                La responsabilidad máxima derivada de cualquier licencia comercial individual o institucional
                se limita al importe efectivamente abonado por el cliente durante los doce (12) meses anteriores al evento,
                excluyéndose daños indirectos o lucro cesante.{" "}
              </>
            )}
            Toda indicación terapéutica es responsabilidad exclusiva del profesional habilitado y del centro de salud.
          </p>
        </section>

        {!IS_NATIVE_SHELL && (
          <section className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-4 text-xs leading-relaxed text-indigo-950">
            <div className="flex items-center gap-2 font-bold text-indigo-950">
              <Building2 className="h-4 w-4 text-indigo-700" aria-hidden="true" />
              Contacto oficial, soporte técnico y protocolos hospitalarios / Official Contact
            </div>
            <p className="mt-1.5">
              Para consultas sobre licencias <strong>Pascal Pro</strong>, activación del{" "}
              <strong>Entorno Hospitalario (≤40 medicamentos · 4 ejes)</strong>, adecuación de protocolos basados en
              stock, solicitudes de derechos de datos administrativos (Ley 21.719 Chile / RGPD) o incidencias técnicas:
            </p>
            <div className="mt-2.5 flex flex-wrap items-center gap-3">
              <a
                href="mailto:soporte@drugsconcomitant.com"
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-900 px-3 py-1.5 font-bold text-white hover:bg-indigo-950"
              >
                <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                soporte@drugsconcomitant.com
              </a>
              <a
                href="mailto:contacto@drugsconcomitant.com"
                className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-300 bg-white px-3 py-1.5 font-bold text-indigo-900 hover:bg-indigo-50"
              >
                <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                contacto@drugsconcomitant.com
              </a>
            </div>
          </section>
        )}

        <footer className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-4 text-xs text-slate-600">
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
            © 2025–2026 Concomitant Pascal · v{APP_VERSION} · Clean-Room · No-SaMD · 0 % PHI
          </span>
          <div className="flex flex-wrap items-center gap-3">
            <Link href="/rapido" className="font-semibold text-teal-800 underline">
              ⚡ Radar Rápido →
            </Link>
            <Link href="/aviso-clinico" className="font-semibold text-teal-800 underline">
              Aviso Clínico →
            </Link>
            <Link href="/privacidad" className="font-semibold text-teal-800 underline">
              Privacidad (0 % PHI) →
            </Link>
          </div>
        </footer>
      </article>
    </main>
  );
}
