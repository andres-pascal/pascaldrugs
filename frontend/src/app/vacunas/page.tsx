import type { Metadata } from "next";
import { VaccinesStandaloneClient } from "@/components/VaccinesStandaloneClient";
import { SITE_URL } from "@/lib/brand";

export const metadata: Metadata = {
  title: "Vacunas por Edad, Medicamentos, Alergias y Calendario Local | Concomitant Pascal",
  description:
    "Guía educativa de vacunas (No-SaMD · 0 % PHI) con evidencia internacional (OMS, OPS, CDC ACIP, ACR/EULAR) y 10 programas nacionales: cruces con inmunosupresores y anticoagulantes, embarazo, alergias reales vs. mitos y efectos secundarios.",
  alternates: {
    canonical: `${SITE_URL}/vacunas`,
  },
};

export default function VaccinesPage() {
  return <VaccinesStandaloneClient />;
}
