import type { Metadata } from "next";
import { PharmacologicalGraphAtlas } from "@/components/PharmacologicalGraphAtlas";

export const metadata: Metadata = {
  title: "Atlas del Grafo Farmacológico Multicapa — Comunidades y Fármacos Puente | Concomitant Pascal",
  description:
    "Exploración por teoría de grafos del Cubo de Conocimiento de Concomitant Pascal: comunidades terapéuticas emergentes, fármacos puente entre especialidades (Brandes y participación P), equivalencia estructural cross-ATC y auditoría topológica (0 % PHI · No-SaMD).",
  alternates: {
    canonical: "/grafo",
  },
};

export default function GrafoPage() {
  return <PharmacologicalGraphAtlas />;
}
