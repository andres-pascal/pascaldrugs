import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft, Layers, Sparkles } from "lucide-react";
import { CATALOG_METRICS, SITE_URL } from "@/lib/brand";
import { COMBO_CATEGORY_META, getSeoCatalog } from "@/lib/seoCatalog";
import { SeoDirectoryExplorer, type DirectoryCardItem, type DirectoryGroup } from "@/components/SeoDirectoryExplorer";

export const metadata: Metadata = {
  title: `${CATALOG_METRICS.combos} Combinaciones Fijas en 1 Pastilla (Pylera, VIH/PrEP, TB, Hep C, Cardio y Diabetes)`,
  description: `Descubre qué principios activos contienen ${CATALOG_METRICS.combos} medicamentos combinados (Pylera, Biktarvy, TLD, Truvada, Epclusa, Maviret, RHZE, Exforge, Janumet, Symbicort, Stalevo) y revisa sus interacciones gratis.`,
  alternates: {
    canonical: "/combinaciones",
  },
  openGraph: {
    title: `Guía de ${CATALOG_METRICS.combos} Combinaciones Fijas (FDC) · Concomitant Pascal`,
    description:
      "Desempaqueta medicamentos que ya vienen combinados en una sola pastilla para detectar interacciones ocultas, horarios y duplicidades.",
    url: `${SITE_URL}/combinaciones`,
  },
};

function normForSearch(s: string): string {
  return s
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}

export default function CombinacionesIndexPage() {
  const seoCatalog = getSeoCatalog();
  const orderedKeys = ["vih_prep", "infecciones_tb_vhc", "cardio_diabetes", "dolor_resp_neuro", "otros"];
  const groups: DirectoryGroup[] = orderedKeys.map((key) => ({
    key,
    label: COMBO_CATEGORY_META[key]?.label || key,
    description: COMBO_CATEGORY_META[key]?.description || "",
  }));

  const items: DirectoryCardItem[] = seoCatalog.combos.map((combo) => ({
    slug: combo.slug,
    href: `/combinaciones/${combo.slug}`,
    title: combo.brand_display,
    subtitle: combo.note_es,
    badge: `${combo.ingredients.length} activos`,
    badgeTone: combo.category === "vih_prep" ? "indigo" : "teal",
    groupKey: combo.category,
    searchHaystack: normForSearch(
      `${combo.brand_display} ${combo.aliases.join(" ")} ${combo.note_es} ${combo.ingredients.map((i) => `${i.inn_es} ${i.inn_en}`).join(" ")}`,
    ),
  }));

  return (
    <main className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-teal-800 hover:text-teal-950"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Volver al analizador Pascal
        </Link>
        <Link
          href="/interacciones"
          className="text-sm font-semibold text-teal-800 underline hover:text-teal-950"
        >
          Ver guía de {seoCatalog.counts.interactions} interacciones →
        </Link>
      </div>

      <header className="mb-8 rounded-2xl border border-indigo-200/80 bg-white p-6 shadow-xs sm:p-8">
        <div className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-indigo-900 ring-1 ring-indigo-200">
          <Layers className="h-3.5 w-3.5" aria-hidden="true" />
          {seoCatalog.counts.combos} Combinaciones a Dosis Fija (FDC) · Revisión {seoCatalog.reviewed_iso}
        </div>
        <h1 className="mt-3 text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
          Medicamentos Combinados en 1 Sola Pastilla (España y LATAM)
        </h1>
        <p className="mt-2 max-w-3xl text-sm leading-relaxed text-slate-700">
          Muchos tratamientos frecuentes unen 2, 3 o 4 principios activos en un único comprimido (como{" "}
          <strong>Pylera</strong>, <strong>Biktarvy</strong>, <strong>TLD</strong>, <strong>Truvada</strong>,{" "}
          <strong>Epclusa</strong>, <strong>RHZE</strong>, <strong>Exforge</strong> o <strong>Janumet</strong>). Pascal
          los desempaqueta automáticamente para que ninguna interacción o duplicidad pase desapercibida.
        </p>
        <div className="mt-4">
          <Link
            href="/"
            className="inline-flex items-center gap-2 rounded-xl bg-teal-800 px-4 py-2.5 text-sm font-bold text-white shadow-xs transition hover:bg-teal-900"
          >
            <Sparkles className="h-4 w-4" aria-hidden="true" />
            Analizar mi tratamiento en Pascal
          </Link>
        </div>
      </header>

      <SeoDirectoryExplorer
        placeholder="Buscar combinación o principio activo (ej. Pylera, Biktarvy, TLD, Truvada, Epclusa, RHZE, Exforge, Janumet, Stalevo)..."
        items={items}
        groups={groups}
      />
    </main>
  );
}
