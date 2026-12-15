import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Clock,
  Layers,
  ShieldAlert,
  Sparkles,
  Stethoscope,
} from "lucide-react";
import {
  getComboBySlug,
  getInteractionBySlug,
  getSeoCatalog,
  getTopStaticInteractionSlugs,
  SITE_URL,
} from "@/lib/seoCatalog";

export const dynamicParams = true;
export const revalidate = false;

export function generateStaticParams() {
  return getTopStaticInteractionSlugs(200);
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const item = getInteractionBySlug(slug);
  if (!item) return {};

  const title = `¿Se puede tomar ${item.drug_a_es} con ${item.drug_b_es}? Interacción y alternativas`;
  const leadHeadline = item.patient_title_es?.trim() || item.title_es;
  const description = `${leadHeadline}. ${item.patient_summary_es}`.slice(0, 160);

  return {
    title,
    description,
    alternates: {
      canonical: `/interacciones/${item.slug}`,
    },
    openGraph: {
      title: `${title} · Pascal`,
      description,
      url: `${SITE_URL}/interacciones/${item.slug}`,
      type: "article",
    },
  };
}

export default async function InteractionDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const item = getInteractionBySlug(slug);
  if (!item) notFound();
  const seoCatalog = getSeoCatalog();

  const isMajor = item.severity === "major";
  const relatedCombos = item.related_combo_slugs
    .map((cs) => getComboBySlug(cs))
    .filter((c): c is NonNullable<typeof c> => Boolean(c));
  const relatedInteractions = item.related_interaction_slugs
    .map((ds) => getInteractionBySlug(ds))
    .filter((d): d is NonNullable<typeof d> => Boolean(d));

  const spacingAnswer = item.spacing_solvable
    ? `Sí: separar las tomas en el pastillero suele evitar este bloqueo de absorción. ${item.management_es}`
    : `No: separar las horas de toma NO evita esta interacción porque ocurre en el metabolismo o en el efecto farmacológico en el organismo. ${item.management_es}`;

  const jsonLd = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "MedicalWebPage",
        "@id": `${SITE_URL}/interacciones/${item.slug}#webpage`,
        url: `${SITE_URL}/interacciones/${item.slug}`,
        name: `¿Se puede tomar ${item.drug_a_es} con ${item.drug_b_es}?`,
        description: item.patient_summary_es,
        inLanguage: "es",
        lastReviewed: seoCatalog.reviewed_iso,
        medicalAudience: [
          { "@type": "MedicalAudience", audienceType: "Patients" },
          { "@type": "MedicalAudience", audienceType: "Clinicians" },
        ],
        citation: item.source,
      },
      {
        "@type": "FAQPage",
        mainEntity: [
          {
            "@type": "Question",
            name: `¿Se puede tomar ${item.drug_a_es} junto con ${item.drug_b_es}?`,
            acceptedAnswer: {
              "@type": "Answer",
              text: `${item.patient_title_es?.trim() || item.title_es}. ${item.patient_summary_es}`,
            },
          },
          {
            "@type": "Question",
            name: `¿Separar las horas evita la interacción entre ${item.drug_a_es} y ${item.drug_b_es}?`,
            acceptedAnswer: {
              "@type": "Answer",
              text: spacingAnswer,
            },
          },
          ...(item.alternative_discussion_es
            ? [
                {
                  "@type": "Question",
                  name: `¿Qué alternativas existen a combinar ${item.drug_a_es} con ${item.drug_b_es}?`,
                  acceptedAnswer: {
                    "@type": "Answer",
                    text: item.alternative_discussion_es,
                  },
                },
              ]
            : []),
        ],
      },
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: "Pascal", item: `${SITE_URL}/` },
          { "@type": "ListItem", position: 2, name: "Interacciones", item: `${SITE_URL}/interacciones` },
          {
            "@type": "ListItem",
            position: 3,
            name: `${item.drug_a_es} + ${item.drug_b_es}`,
            item: `${SITE_URL}/interacciones/${item.slug}`,
          },
        ],
      },
    ],
  };

  return (
    <main className="mx-auto max-w-4xl px-4 pt-8 pb-24 sm:px-6 sm:py-10">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <nav aria-label="Migas de pan" className="mb-6 flex flex-wrap items-center gap-2 text-xs font-semibold text-slate-600">
        <Link href="/" className="inline-flex items-center gap-1 text-teal-800 hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Analizador Pascal
        </Link>
        <span aria-hidden="true">/</span>
        <Link href="/interacciones" className="text-teal-800 hover:underline">
          Interacciones
        </Link>
        <span aria-hidden="true">/</span>
        <span className="text-slate-900">
          {item.drug_a_es} + {item.drug_b_es}
        </span>
      </nav>

      <article className="space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
        <header className="space-y-3 border-b border-slate-200 pb-5">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ring-1 ${
                isMajor
                  ? "bg-rose-50 text-rose-900 ring-rose-300"
                  : "bg-amber-50 text-amber-950 ring-amber-300"
              }`}
            >
              <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
              {isMajor ? "Prioridad alta · Pascal Guardián" : "Vigilancia / ajuste · Pascal Atento"}
            </span>
            <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">
              <Clock className="h-3.5 w-3.5" aria-hidden="true" />
              {item.spacing_solvable
                ? "Se maneja separando horarios"
                : "Separar las horas NO evita este cruce"}
            </span>
          </div>

          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
            ¿Se puede tomar {item.drug_a_es} con {item.drug_b_es}?
          </h1>
          <p className={`text-base font-bold ${isMajor ? "text-rose-900" : "text-amber-950"}`}>
            {item.patient_title_es}
          </p>

          {(item.drug_a_brands.length > 0 || item.drug_b_brands.length > 0) && (
            <p className="text-xs text-slate-600">
              Marcas habituales en España y LATAM:{" "}
              {item.drug_a_brands.length > 0 && (
                <span>
                  <strong>{item.drug_a_es}</strong> ({item.drug_a_brands.join(", ")})
                </span>
              )}
              {item.drug_a_brands.length > 0 && item.drug_b_brands.length > 0 && " · "}
              {item.drug_b_brands.length > 0 && (
                <span>
                  <strong>{item.drug_b_es}</strong> ({item.drug_b_brands.join(", ")})
                </span>
              )}
              .
            </p>
          )}
        </header>

        {/* Primary interactive CTA into Pascal */}
        <section className="rounded-2xl border border-teal-300 bg-gradient-to-r from-teal-50 via-white to-emerald-50/70 p-4 sm:p-5">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="space-y-1">
              <h2 className="text-sm font-extrabold text-teal-950">
                ¿Tomas otros remedios además de {item.drug_a_es} y {item.drug_b_es}?
              </h2>
              <p className="text-xs text-slate-700">
                Abre esta pareja en Pascal para añadir tu edad, país, embarazo/lactancia, pastillero horario y el resto
                de tu botiquín (100 % gratis, sin registro y 0 % PHI).
              </p>
            </div>
            <Link
              href={`/?meds=${encodeURIComponent(item.analyze_meds)}`}
              className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-teal-800 px-4 py-2.5 text-sm font-bold text-white shadow-xs transition hover:bg-teal-900"
            >
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              Analizar en Pascal
            </Link>
          </div>
        </section>

        {/* Plain-language explanation */}
        <section className="space-y-2">
          <h2 className="text-lg font-bold text-slate-900">Explicación clara para pacientes y cuidadores</h2>
          <p className="text-sm leading-relaxed text-slate-700">{item.patient_summary_es}</p>
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-800">
            <strong className="text-slate-950">Qué conviene hacer:</strong> {item.management_es}
          </div>
        </section>

        {/* Spacing check */}
        <section className="space-y-2">
          <h2 className="text-base font-bold text-slate-900">
            ¿Separar las horas evita esta interacción?
          </h2>
          <p className="text-sm leading-relaxed text-slate-700">{spacingAnswer}</p>
        </section>

        {/* Therapeutic alternatives */}
        {item.alternative_discussion_es && (
          <section className="space-y-2 rounded-xl border border-emerald-200 bg-emerald-50/60 p-4">
            <h2 className="flex items-center gap-2 text-base font-bold text-emerald-950">
              <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
              Alternativas terapéuticas para comentar con tu médico o farmacéutico
            </h2>
            <p className="text-sm leading-relaxed text-emerald-950/90">{item.alternative_discussion_es}</p>
          </section>
        )}

        {/* Red flags */}
        {item.red_flag_symptoms_es.length > 0 && (
          <section className="space-y-2 rounded-xl border border-rose-200 bg-rose-50/60 p-4">
            <h2 className="flex items-center gap-2 text-base font-bold text-rose-950">
              <AlertTriangle className="h-4 w-4 text-rose-700" aria-hidden="true" />
              Signos de alarma que requieren valoración médica
            </h2>
            <ul className="list-disc space-y-1 pl-5 text-sm text-rose-950/90">
              {item.red_flag_symptoms_es.map((rf) => (
                <li key={rf}>{rf}</li>
              ))}
            </ul>
          </section>
        )}

        {/* Clinical detail */}
        <section className="space-y-2 border-t border-slate-200 pt-5">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Stethoscope className="h-4 w-4 text-teal-700" aria-hidden="true" />
            Detalle técnico y farmacología clínica
          </h2>
          <p className="text-sm leading-relaxed text-slate-700">{item.clinical_detail_es}</p>
          <div className="flex flex-wrap gap-2 pt-1 text-xs text-slate-600">
            <span className="rounded-lg bg-slate-100 px-2.5 py-1 font-semibold">
              Mecanismo:{" "}
              {item.mechanism_type === "PK"
                ? "Farmacocinético (PK)"
                : item.mechanism_type === "PK+PD"
                  ? "Mixto farmacocinético + farmacodinámico (PK+PD)"
                  : "Farmacodinámico (PD)"}
            </span>
            {item.shared_pathways.map((pw) => (
              <span key={pw} className="rounded-lg bg-slate-100 px-2.5 py-1 font-medium">
                Vía: {pw}
              </span>
            ))}
            <span className="rounded-lg bg-teal-50 px-2.5 py-1 font-semibold text-teal-900">
              Fuente: {item.source}
            </span>
          </div>
        </section>

        {/* Related FDC combinations */}
        {relatedCombos.length > 0 && (
          <section className="space-y-2.5 border-t border-slate-200 pt-5">
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <Layers className="h-4 w-4 text-indigo-700" aria-hidden="true" />
              Combinaciones en 1 pastilla que contienen alguno de estos principios activos
            </h2>
            <div className="flex flex-wrap gap-2">
              {relatedCombos.map((c) => (
                <Link
                  key={c.slug}
                  href={`/combinaciones/${c.slug}`}
                  className="inline-flex items-center gap-1 rounded-xl border border-indigo-200 bg-indigo-50/50 px-3 py-1.5 text-xs font-semibold text-indigo-950 transition hover:bg-indigo-100"
                >
                  {c.short_name}
                  <ArrowRight className="h-3 w-3" aria-hidden="true" />
                </Link>
              ))}
            </div>
          </section>
        )}

        {/* Related sibling interactions */}
        {relatedInteractions.length > 0 && (
          <section className="space-y-2.5 border-t border-slate-200 pt-5">
            <h2 className="text-base font-bold text-slate-900">Otras interacciones relacionadas</h2>
            <div className="grid gap-2 sm:grid-cols-2">
              {relatedInteractions.map((rel) => (
                <Link
                  key={rel.slug}
                  href={`/interacciones/${rel.slug}`}
                  className="rounded-xl border border-slate-200 bg-slate-50/60 p-3 text-xs transition hover:border-teal-400 hover:bg-teal-50/40"
                >
                  <div className="font-bold text-slate-900">
                    {rel.drug_a_es} + {rel.drug_b_es}
                  </div>
                  <div className="mt-0.5 line-clamp-1 text-slate-600">{rel.patient_title_es}</div>
                </Link>
              ))}
            </div>
          </section>
        )}

        <footer className="border-t border-slate-200 pt-4 text-xs text-slate-500">
          Información educativa revisada el {seoCatalog.reviewed_iso} (Pascal v{seoCatalog.version}). No suspendas un
          tratamiento crónico por tu cuenta sin confirmarlo con tu médico o farmacéutico.{" "}
          <Link href="/aviso-clinico" className="font-semibold text-teal-800 underline">
            Ver aviso clínico y fuentes
          </Link>
          .
        </footer>
      </article>

      {/* Sticky Mobile Bottom CTA — immediate 1-tap auto-analysis on phones */}
      <div className="fixed inset-x-0 bottom-0 z-30 border-t border-slate-200 bg-white/95 px-4 pt-2.5 pb-safe shadow-[0_-4px_18px_-6px_rgba(15,23,42,0.18)] backdrop-blur-md sm:hidden">
        <Link
          href={`/?meds=${encodeURIComponent(item.analyze_meds)}`}
          className="flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-teal-800 px-4 py-2.5 text-sm font-extrabold text-white shadow-sm hover:bg-teal-900"
        >
          <Sparkles className="h-4 w-4 shrink-0" aria-hidden="true" />
          Analizar {item.drug_a_es} + {item.drug_b_es} en Pascal →
        </Link>
      </div>
    </main>
  );
}
