import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Clock,
  Dna,
  Layers,
  Pill,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import {
  COMBO_CATEGORY_META,
  getComboBySlug,
  getInteractionBySlug,
  getSeoCatalog,
  getTopStaticComboSlugs,
  SITE_URL,
} from "@/lib/seoCatalog";

export const dynamicParams = true;
export const revalidate = false;

export function generateStaticParams() {
  return getTopStaticComboSlugs(80);
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const combo = getComboBySlug(slug);
  if (!combo) return {};

  const ingNames = combo.ingredients.map((i) => i.inn_es).join(" + ");
  const title = `${combo.short_name} (${ingNames}): qué contiene, horarios e interacciones`;
  const description = `${combo.note_es} Revisa sus ${combo.ingredients.length} principios activos y comprueba gratis sus interacciones en Pascal.`.slice(0, 160);

  return {
    title,
    description,
    alternates: {
      canonical: `/combinaciones/${combo.slug}`,
    },
    openGraph: {
      title: `${combo.short_name} · Combinación fija e interacciones · Pascal`,
      description,
      url: `${SITE_URL}/combinaciones/${combo.slug}`,
      type: "article",
    },
  };
}

export default async function ComboDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const combo = getComboBySlug(slug);
  if (!combo) notFound();
  const seoCatalog = getSeoCatalog();

  const relatedInteractions = combo.related_interaction_slugs
    .map((ds) => getInteractionBySlug(ds))
    .filter((d): d is NonNullable<typeof d> => Boolean(d));

  const ingNames = combo.ingredients.map((i) => i.inn_es).join(", ");
  const catLabel = COMBO_CATEGORY_META[combo.category]?.label || "Combinación a dosis fija";

  const jsonLd = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "MedicalWebPage",
        "@id": `${SITE_URL}/combinaciones/${combo.slug}#webpage`,
        url: `${SITE_URL}/combinaciones/${combo.slug}`,
        name: `${combo.brand_display}: principios activos, horarios e interacciones`,
        description: combo.note_es,
        inLanguage: "es",
        lastReviewed: seoCatalog.reviewed_iso,
        medicalAudience: [
          { "@type": "MedicalAudience", audienceType: "Patients" },
          { "@type": "MedicalAudience", audienceType: "Clinicians" },
        ],
      },
      {
        "@type": "FAQPage",
        mainEntity: [
          {
            "@type": "Question",
            name: `¿Qué principios activos contiene ${combo.short_name}?`,
            acceptedAnswer: {
              "@type": "Answer",
              text: `${combo.brand_display} combina ${combo.ingredients.length} principios activos en una sola presentación: ${ingNames}. ${combo.note_es}`,
            },
          },
          {
            "@type": "Question",
            name: `¿Cómo revisar las interacciones de ${combo.short_name} con otros medicamentos?`,
            acceptedAnswer: {
              "@type": "Answer",
              text: `Al escribir "${combo.short_name}" en Concomitant Pascal, el motor desempaqueta automáticamente ${ingNames} y cruza cada uno contra el resto de tus medicamentos, edad, país y farmacogenómica poblacional.`,
            },
          },
        ],
      },
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: "Pascal", item: `${SITE_URL}/` },
          { "@type": "ListItem", position: 2, name: "Combinaciones fijas", item: `${SITE_URL}/combinaciones` },
          {
            "@type": "ListItem",
            position: 3,
            name: combo.short_name,
            item: `${SITE_URL}/combinaciones/${combo.slug}`,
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
        <Link href="/combinaciones" className="text-teal-800 hover:underline">
          Combinaciones fijas
        </Link>
        <span aria-hidden="true">/</span>
        <span className="text-slate-900">{combo.short_name}</span>
      </nav>

      <article className="space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
        <header className="space-y-3 border-b border-slate-200 pb-5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-indigo-900 ring-1 ring-indigo-200">
              <Layers className="h-3.5 w-3.5" aria-hidden="true" />
              Combinación fija · {combo.ingredients.length} principios activos
            </span>
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">
              {catLabel}
            </span>
          </div>

          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
            {combo.brand_display}
          </h1>
          <p className="text-sm leading-relaxed text-slate-700">{combo.note_es}</p>
          {combo.aliases.length > 1 && (
            <p className="text-xs text-slate-500">
              También buscado como: <span className="font-medium text-slate-700">{combo.aliases.join(" · ")}</span>
            </p>
          )}
        </header>

        {/* 1-click CTA to load this FDC directly into Pascal */}
        <section className="rounded-2xl border border-teal-300 bg-gradient-to-r from-teal-50 via-white to-indigo-50/50 p-4 sm:p-5">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="space-y-1">
              <h2 className="text-sm font-extrabold text-teal-950">
                ¿Tomas {combo.short_name} junto a otros medicamentos o suplementos?
              </h2>
              <p className="text-xs text-slate-700">
                Ábrelo en Pascal para desempaquetar sus {combo.ingredients.length} principios activos y cruzarlo al
                instante con el resto de tu tratamiento y pastillero diario.
              </p>
            </div>
            <Link
              href={`/?meds=${encodeURIComponent(combo.analyze_med)}`}
              className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-teal-800 px-4 py-2.5 text-sm font-bold text-white shadow-xs transition hover:bg-teal-900"
            >
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              Revisar {combo.short_name} en Pascal
            </Link>
          </div>
        </section>

        {/* Unpacked Ingredients */}
        <section className="space-y-3">
          <h2 className="text-lg font-bold text-slate-900">
            Principios activos incluidos ({combo.ingredients.length})
          </h2>
          <div className="space-y-3">
            {combo.ingredients.map((ing) => (
              <div
                key={ing.inn_en}
                className="space-y-2 rounded-xl border border-slate-200 bg-slate-50/60 p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="inline-flex items-center gap-2 text-base font-bold text-slate-900">
                    <Pill className="h-4 w-4 text-teal-700" aria-hidden="true" />
                    {ing.inn_es}
                  </h3>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-slate-700 ring-1 ring-slate-200">
                      <Clock className="h-3 w-3 text-teal-700" aria-hidden="true" />
                      {ing.food_label_es}
                    </span>
                    {ing.pgx_genes.length > 0 && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-teal-100 px-2.5 py-0.5 text-[11px] font-bold text-teal-900">
                        <Dna className="h-3 w-3" aria-hidden="true" />
                        PGx {ing.pgx_genes.join(", ")}
                      </span>
                    )}
                  </div>
                </div>
                <p className="text-xs font-medium text-slate-600">{ing.class_es}</p>
                {ing.patient_role_es && (
                  <p className="text-sm text-slate-800">{ing.patient_role_es}</p>
                )}
                {ing.swallowing_note_es && (
                  <p className="text-xs font-semibold text-teal-900">
                    Horario / toma: {ing.swallowing_note_es}
                  </p>
                )}
                {ing.tips_es.length > 0 && (
                  <ul className="list-disc space-y-0.5 pl-5 text-xs text-slate-700">
                    {ing.tips_es.map((tip) => (
                      <li key={tip}>{tip}</li>
                    ))}
                  </ul>
                )}
                {ing.red_flags_es.length > 0 && (
                  <div className="flex items-start gap-1.5 rounded-lg bg-rose-50/70 px-2.5 py-1.5 text-xs text-rose-950">
                    <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-700" aria-hidden="true" />
                    <span>
                      <strong>Signos de alarma:</strong> {ing.red_flags_es.join(" · ")}.
                    </span>
                  </div>
                )}
              </div>
            ))}
          </div>
        </section>

        {/* Related curated interactions */}
        {relatedInteractions.length > 0 && (
          <section className="space-y-3 border-t border-slate-200 pt-5">
            <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900">
              <ShieldAlert className="h-4 w-4 text-rose-700" aria-hidden="true" />
              Interacciones frecuentes a vigilar con {combo.short_name}
            </h2>
            <div className="grid gap-2.5 sm:grid-cols-2">
              {relatedInteractions.map((ddi) => (
                <Link
                  key={ddi.slug}
                  href={`/interacciones/${ddi.slug}`}
                  className="group flex flex-col justify-between gap-1.5 rounded-xl border border-slate-200 bg-white p-3.5 text-xs transition hover:border-teal-400 hover:bg-teal-50/30"
                >
                  <div className="space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold text-slate-900 group-hover:text-teal-900">
                        {ddi.drug_a_es} + {ddi.drug_b_es}
                      </span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          ddi.severity === "major"
                            ? "bg-rose-100 text-rose-900"
                            : "bg-amber-100 text-amber-950"
                        }`}
                      >
                        {ddi.severity === "major" ? "Prioridad alta" : "Vigilar"}
                      </span>
                    </div>
                    <p className="line-clamp-2 text-slate-600">{ddi.patient_title_es}</p>
                  </div>
                  <span className="inline-flex items-center gap-1 font-semibold text-teal-800">
                    Ver detalle y alternativas
                    <ArrowRight className="h-3 w-3" aria-hidden="true" />
                  </span>
                </Link>
              ))}
            </div>
          </section>
        )}

        <footer className="border-t border-slate-200 pt-4 text-xs text-slate-500">
          Ficha orientativa revisada el {seoCatalog.reviewed_iso} (Pascal v{seoCatalog.version}). Consulta siempre con
          tu médico o químico farmacéutico antes de suspender o modificar una combinación prescrita.{" "}
          <Link href="/aviso-clinico" className="font-semibold text-teal-800 underline">
            Ver aviso clínico y fuentes
          </Link>
          .
        </footer>
      </article>

      {/* Sticky Mobile Bottom CTA — immediate 1-tap auto-analysis on phones */}
      <div className="fixed inset-x-0 bottom-0 z-30 border-t border-slate-200 bg-white/95 px-4 pt-2.5 pb-safe shadow-[0_-4px_18px_-6px_rgba(15,23,42,0.18)] backdrop-blur-md sm:hidden">
        <Link
          href={`/?meds=${encodeURIComponent(combo.analyze_med)}`}
          className="flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-teal-800 px-4 py-2.5 text-sm font-extrabold text-white shadow-sm hover:bg-teal-900"
        >
          <Sparkles className="h-4 w-4 shrink-0" aria-hidden="true" />
          Revisar {combo.short_name} en Pascal →
        </Link>
      </div>
    </main>
  );
}
