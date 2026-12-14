import type { Metadata } from "next";
import { GuidelinesStandaloneClient } from "@/components/GuidelinesStandaloneClient";
import { SITE_URL } from "@/lib/brand";

export const metadata: Metadata = {
  title: "Guías Clínicas Internacionales y Líneas de Tratamiento | Concomitant Pascal",
  description:
    "Consulta abierta de 13 guías clínicas internacionales (ESC, ADA, KDIGO, GINA, GOLD, ARIA/EAACI, Maastricht VI, OMS AWaRe/VIH-TB, CPIC) con escaleras de 1.ª, 2.ª y 3.ª línea, grados de recomendación y adaptación local en 10 países.",
  alternates: {
    canonical: `${SITE_URL}/guias`,
  },
};

export default function GuidelinesPage() {
  return <GuidelinesStandaloneClient />;
}
