import type { Metadata } from "next";
import { QuickRadarClient } from "@/components/QuickRadarClient";

export const metadata: Metadata = {
  title: "Radar Rápido Multicapa (10 s) · Concomitant Pascal",
  description:
    "Introduce solo los medicamentos y obtén en segundos el semáforo de alertas y el veredicto en 5 capas: DDI/CYP, BAP-Rx (5 lentes + Pirámide I–IV), Guardia PK-Temporal, tolerabilidad SmPC §4.8 y alertas regulatorias 100 % offline (No-SaMD · 0 % PHI).",
  alternates: {
    canonical: "/rapido",
  },
};

export default function QuickRadarPage() {
  return <QuickRadarClient />;
}
