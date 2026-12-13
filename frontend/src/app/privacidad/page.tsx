import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft, EyeOff, KeyRound, Lock, ServerOff, ShieldCheck } from "lucide-react";

export const metadata: Metadata = {
  title: "Privacidad y Cero Datos Personales (0 % PHI)",
  description:
    "Política de privacidad de Pascal v1.5.0: sin cuentas, 0% PHI en servidor, licencias Zero-PHI Ed25519, procesamiento efímero en RAM y cifrado AES-256-GCM.",
  alternates: {
    canonical: "/privacidad",
  },
};

export default function PrivacidadPage() {
  return (
    <main className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <div className="mb-6">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-teal-800 shadow-xs transition hover:border-teal-300 hover:bg-teal-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Volver a Pascal
        </Link>
      </div>

      <article className="space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
        <header className="space-y-2 border-b border-slate-100 pb-5">
          <div className="inline-flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
            <Lock className="h-3.5 w-3.5" aria-hidden="true" />
            Privacidad desde el Diseño · RGPD Art. 9 · Ley 21.719 (Chile) · 0 % PHI
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Política de Privacidad y Protección de Datos de Salud
          </h1>
          <p className="text-sm leading-relaxed text-slate-600">
            En <strong>Pascal</strong> los datos de salud nunca deben convertirse en mercancía ni quedar expuestos en
            servidores de terceros. Diseñamos la arquitectura para que puedas consultar con tranquilidad sin crear
            cuentas ni entregar tu identidad.
          </p>
        </header>

        <section className="grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-sm">
            <h2 className="flex items-center gap-2 font-bold text-slate-900">
              <ServerOff className="h-4 w-4 text-teal-700" aria-hidden="true" />
              Cero cuentas y cero PHI en servidor
            </h2>
            <p className="mt-1.5 leading-relaxed text-slate-700">
              No pedimos nombre, correo, RUT/DNI, teléfono ni registro de usuario. El servidor procesa tu lista de
              medicamentos y rango etario solo durante milisegundos para construir la respuesta y{" "}
              <strong>no guarda tu consulta ni tu perfil clínico en disco ni en logs</strong>.
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-sm">
            <h2 className="flex items-center gap-2 font-bold text-slate-900">
              <EyeOff className="h-4 w-4 text-teal-700" aria-hidden="true" />
              Texto libre pasivo: 100 % efímero en RAM
            </h2>
            <p className="mt-1.5 leading-relaxed text-slate-700">
              Si decides usar el módulo opcional para escribir una molestia con tus palabras, ese texto se evalúa{" "}
              <strong>exclusivamente en memoria volátil</strong> y se descarta al instante. Jamás se registra en bases
              de datos, archivos de auditoría ni enlaces compartidos.
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-sm">
            <h2 className="flex items-center gap-2 font-bold text-slate-900">
              <KeyRound className="h-4 w-4 text-teal-700" aria-hidden="true" />
              Enlace / QR <code>#case=</code> y PIN AES-256-GCM
            </h2>
            <p className="mt-1.5 leading-relaxed text-slate-700">
              Al compartir un plan con tu familia o profesional mediante enlace o QR, el caso viaja únicamente en el
              fragmento local del navegador (<code>#case=...</code>), que por estándar HTTP nunca se envía al servidor.
              Además, puedes protegerlo con un <strong>PIN opcional cifrado de extremo a extremo (AES-256-GCM)</strong>{" "}
              antes de enviarlo por WhatsApp o correo.
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-sm">
            <h2 className="flex items-center gap-2 font-bold text-slate-900">
              <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
              Botiquín local, país pasivo y buzón anónimo
            </h2>
            <p className="mt-1.5 leading-relaxed text-slate-700">
              Tus botiquines, preferencia de país y bitácora viven únicamente en tu dispositivo (<code>localStorage</code>)
              y puedes borrarlos en 1 clic. La detección inicial de país usa solo tu zona horaria/idioma local (sin GPS ni
              IP). Tanto la cola de marcas faltantes como las valoraciones del piloto guardan únicamente conteos agregados
              sin texto libre ni identificadores (0 % PHI).
            </p>
          </div>
        </section>

        <section className="space-y-2 text-sm leading-relaxed text-slate-700">
          <h2 className="text-base font-bold text-slate-900">Cookies, analítica y servicios de terceros</h2>
          <ul className="list-disc space-y-1 pl-5">
            <li>
              <strong>Sin cookies publicitarias ni píxeles de rastreo:</strong> Pascal no utiliza Google Analytics, Meta
              Pixel ni redes de anuncios.
            </li>
            <li>
              <strong>Operación offline-first en producción:</strong> tus consultas no se reenvían en tiempo real a
              servidores de terceros (OpenFDA, RxNorm o CPIC); se resuelven localmente contra el Cubo Curado.
            </li>
            <li>
              <strong>Licencias Pascal Pro Clínico (Zero-PHI Ed25519):</strong> si activas una licencia profesional, la
              verificación utiliza firma criptográfica sin estado (Ed25519) sin vincular tu llave con ninguna consulta de
              pacientes. Tu membrete, nombre profesional y logotipo se almacenan únicamente en el <code>localStorage</code>{" "}
              de tu navegador y jamás se suben al servidor.
            </li>
            <li>
              <strong>Portales externos opcionales:</strong> si haces clic voluntariamente en un enlace hacia un
              prospecto oficial (AEMPS CIMA) o un portal nacional de farmacovigilancia (NotificaRAM, ISP, ANMAT,
              WHO-UMC), pasarás a regirte por la política de privacidad de dicho organismo público.
            </li>
          </ul>
        </section>

        <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4 text-xs text-slate-500">
          <span>Drugs Concomitant Pascal · v1.5.0 · 0 % PHI en servidor</span>
          <Link href="/aviso-clinico" className="font-semibold text-teal-800 underline hover:text-teal-950">
            Ver Aviso Clínico y Licencias →
          </Link>
        </footer>
      </article>
    </main>
  );
}
