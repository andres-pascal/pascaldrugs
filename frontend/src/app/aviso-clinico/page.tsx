import type { Metadata } from "next";
import { AvisoClinicoClient } from "@/components/AvisoClinicoClient";

export const metadata: Metadata = {
  title: "Aviso Clínico y Gobernanza · Clinical Notice (Non-SaMD)",
  description:
    "Alcance regulatorio separado HCP (FDA Non-Device CDS Jan 2026) vs Paciente/Cuidador (EU MDR MDCG 2019-11 Rev. 1), validación clínica y Cubo Comercial Limpio multidioma ES/EN/PT de Concomitant Pascal v2.2.0.",
  alternates: {
    canonical: "/aviso-clinico",
  },
};

export default function AvisoClinicoPage() {
  return <AvisoClinicoClient />;
}
