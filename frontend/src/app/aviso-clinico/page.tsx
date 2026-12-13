import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft, BookOpenCheck, Database, Scale, ShieldCheck, Stethoscope } from "lucide-react";

export const metadata: Metadata = {
  title: "Aviso Clínico y Gobernanza",
  description:
    "Alcance clínico ambulatorio, validación médica (40 casos trazadores, 28 corridas multi-rol y 20 escenarios del ciclo vital), Cubo Comercial Limpio multidioma ES/EN/PT y postura No-SaMD de Concomitant Pascal v2.1.0.",
  alternates: {
    canonical: "/aviso-clinico",
  },
};

export default function AvisoClinicoPage() {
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
          <div className="inline-flex items-center gap-2 rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-800">
            <Stethoscope className="h-3.5 w-3.5" aria-hidden="true" />
            Gobernanza Clínica · Versión 2.1.0 · Multidioma ES/EN/PT · Cubo Comercial Limpio (2026-12)
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Aviso Clínico, Alcance y Fuentes Científicas
          </h1>
          <p className="text-sm leading-relaxed text-slate-600">
            <strong>Concomitant Pascal</strong> es una plataforma web de referencia farmacológica de acceso gratuito
            para pacientes, cuidadores y profesionales en Latinoamérica y España, con herramientas opcionales de
            productividad profesional (<Link href="/profesionales" className="font-semibold text-indigo-800 underline">Pascal Pro Clínico</Link>).
          </p>
        </header>

        <section className="rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-sm text-amber-950">
          <h2 className="flex items-center gap-2 font-bold text-amber-950">
            <ShieldCheck className="h-4 w-4 text-amber-700" aria-hidden="true" />
            Límite regulatorio estricto (No es Producto Sanitario / No-SaMD)
          </h2>
          <ul className="mt-2 list-disc space-y-1.5 pl-5 leading-relaxed">
            <li>
              Pascal tiene fines exclusivamente <strong>educativos, informativos y bibliográficos</strong> (criterios
              editoriales DISCERN), operando estrictamente fuera de la clasificación de producto sanitario software
              (<strong>No-SaMD</strong> bajo <strong>FDA Clinical Decision Support Software Guidance, 2022 / rev. Ene 2026</strong>{" "}
              y <strong>EU MDR MDCG 2019-11 Rev. 1, Jun 2025</strong>).
            </li>
            <li>
              <strong>No diagnostica enfermedades, no prescribe ni ajusta dosis y no descarta urgencias médicas.</strong>
            </li>
            <li>
              <strong>Cero ingreso de cifras de laboratorio personales:</strong> el módulo de exámenes ofrece exclusivamente
              tablas bibliográficas de umbrales publicados indexadas al régimen farmacológico y educación pre-analítica
              («Día de Examen») para pacientes y cuidadores, sin recibir ni procesar valores numéricos del paciente.
            </li>
            <li>
              <strong>Nunca suspendas ni modifiques de golpe</strong> un medicamento crónico esencial (anticoagulantes,
              antiagregantes post-stent, antihipertensivos, antiepilépticos, insulina, corticoides prolongados o
              psicofármacos) sin indicación directa de tu médico o farmacéutico.
            </li>
            <li>
              Las probabilidades farmacogenómicas mostradas sin un examen ingresado corresponden a frecuencias
              <strong> poblacionales</strong> (CPIC CC0 / AEMPS MUH 16/2024 / FDA PGx) y no equivalen a un estudio genético personal.
            </li>
          </ul>
        </section>

        <section className="space-y-2.5 text-sm leading-relaxed text-slate-700">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <BookOpenCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
            Validación Clínica Médica (v1.0.0)
          </h2>
          <p>
            Antes de abrir la versión <code>v1.0.0</code>, el motor completo fue auditado por médico mediante un
            protocolo de <strong>40 viñetas clínicas trazadoras</strong> distribuidas en 4 lotes: contraindicaciones
            graves (nitratos+PDE5, ergotamina+macrólidos, Paxlovid, Triple Whammy, Sintrom, litio, alergia a
            penicilina, síndrome de Reye pediátrico, hiperpotasemia), consulta ambulatoria cotidiana, embarazo y
            pediatría, geriatría con carga anticolinérgica (ACB), farmacogenómica y módulo pasivo anti-nocebo en texto
            libre, así como controles negativos para evitar sobrealerta innecesaria.
          </p>
          <p className="rounded-lg bg-slate-50 p-3 text-xs text-slate-700">
            <strong>Calibraciones clínicas aprobadas en firma médica (2026-12-03):</strong> (1) las consultas
            originadas en Europa conservan vigilancia técnica <em>moderada</em> en estatinas por prevalencia europea de{" "}
            <code>SLCO1B1</code> (manteniendo a Pascal en tono calmo si no hay choques), mientras fuera de Europa
            permanecen en <em>estándar</em> sin DDI; (2) las compuertas pre-prescripción graves (ej.{" "}
            <code>HLA-B*58:01</code> en alopurinol) escalan a <em>prioridad</em> ante genotipo positivo conocido o{" "}
            <em>inicio de novo</em>, evitando alarmar innecesariamente a quien ya tolera la terapia crónica hace meses.
          </p>
        </section>

        <section className="space-y-2.5 text-sm leading-relaxed text-slate-700">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Database className="h-4 w-4 text-teal-700" aria-hidden="true" />
            Arquitectura «Cubo de Conocimiento Curado» (Offline-First)
          </h2>
          <p>
            En producción, Pascal consulta exclusivamente su <strong>Cubo Curado local</strong> (
            <code>PASCAL_ENABLE_LIVE_APIS=false</code>) con actualización periódica quincenal/mensual e informe de
            diferencias revisado por criterio médico. Esto garantiza tiempos de respuesta inferiores a 50 ms,
            reproducibilidad clínica e inmunidad frente a caídas o límites de APIs externas.
          </p>
          <ul className="list-disc space-y-1 pl-5">
            <li>
              <strong>Catálogo curado ES/LATAM (v1.6.0):</strong> 382 principios activos y suplementos de alta rotación
              y subespecialidad oral, 125 combinaciones a dosis fija (FDC: incluyendo VIH/PrEP, tuberculosis, hepatitis C,
              H. pylori, Parkinson, cardiometabolismo y anticoncepción), marcas locales de España y LATAM con 0
              colisiones de alias, 64 pares con guías farmacogenómicas CPIC/FDA/AEMPS y 248 reglas DDI curadas de alto
              impacto.
            </li>
            <li>
              <strong>Guías Clínicas Internacionales + Capa Local bajo demanda (v1.6.0):</strong> 12 síntesis editoriales
              originales de guías internacionales de referencia (ESC, ADA, KDIGO, GINA, GOLD, Maastricht VI, OMS AWaRe/VIH-TB,
              CPIC CC0, ATA, ACR y USPSTF) junto a deltas locales bajo demanda para 10 jurisdicciones (MINSAL/GES, GuíaSalud/IPT,
              CENETEC, RIAS/PBS, MSAL, MINSA, CONITEC/SUS, DGS, NICE y ACC-AHA/FDA) más referencia OPS/OMS HEARTS, siempre con
              trazabilidad de año y enlace directo a la fuente oficial y sin copia literal de textos con derechos reservados.
            </li>
            <li>
              <strong>Respaldo regulatorio 100 % apto para uso comercial:</strong> perfiles precalculados globales de{" "}
              <strong>OpenFDA FAERS y Drug Labels (SPL sección 7)</strong>, <strong>AEMPS CIMA</strong> (prospectos
              y suministro para España), <strong>EMA EPAR</strong>, <strong>RxNorm (NLM)</strong> y guías{" "}
              <strong>CPIC (CC0)</strong> junto a los 17 biomarcadores de la Cartera Común SNS España (AEMPS MUH 16/2024).
            </li>
          </ul>
        </section>

        <section className="space-y-2.5 text-sm leading-relaxed text-slate-700">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Scale className="h-4 w-4 text-teal-700" aria-hidden="true" />
            Independencia Editorial y Separación de Licencias
          </h2>
          <ul className="list-disc space-y-1.5 pl-5">
            <li>
              <strong>Sin conflictos de interés:</strong> proyecto 100 % independiente, sin publicidad, sin patrocinio
              de laboratorios ni venta de pruebas genéticas; financiado de forma transparente mediante licencias opcionales
              de productividad profesional (Pascal Pro Clínico). La seguridad clínica esencial permanece 100 % gratuita.
            </li>
            <li>
              <strong>Código fuente, catálogo curado e ilustraciones:</strong> propiedad intelectual reservada
              (repositorio privado). Herramienta de referencia bibliográfica y productividad documental (No-SaMD bajo
              criterios MDCG 2019-11 Rev. 1 y FDA CDS).
            </li>
            <li>
              <strong>Datasets públicos y regulatorios:</strong> <strong>CPIC</strong> (dominio público CC0),{" "}
              <strong>RxNorm / OpenFDA / FDA CYP &amp; PGx Tables</strong> (dominio público EE. UU.; datos de OpenFDA no
              avalados ni certificados por la FDA), <strong>AEMPS CIMA y Base de Biomarcadores MUH 16/2024</strong>{" "}
              (reutilización RISP Ley 37/2007) y <strong>EMA EPAR / Guías OMS</strong>.
            </li>
          </ul>
        </section>

        <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4 text-xs text-slate-500">
          <span>Concomitant Pascal · v2.1.0 · Multidioma ES / EN / PT · Cubo Comercial Limpio (2026-12)</span>
          <Link href="/privacidad" className="font-semibold text-teal-800 underline hover:text-teal-950">
            Ver Política de Privacidad (0 % PHI) →
          </Link>
        </footer>
      </article>
    </main>
  );
}
