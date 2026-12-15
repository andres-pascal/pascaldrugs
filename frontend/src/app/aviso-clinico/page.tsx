import type { Metadata } from "next";
import { AvisoClinicoClient } from "@/components/AvisoClinicoClient";
import { APP_VERSION } from "@/lib/brand";

export const metadata: Metadata = {
  title: "Aviso Clínico y Gobernanza · Clinical Notice (Non-SaMD)",
  description: `Alcance regulatorio separado HCP (FDA Non-Device CDS Jan 2026) vs Paciente/Cuidador (EU MDR MDCG 2019-11 Rev. 1), validación clínica y Cubo Comercial Limpio multidioma ES/EN/PT de Concomitant Pascal v${APP_VERSION}.`,
  alternates: {
    canonical: "/aviso-clinico",
  },
};

export default function AvisoClinicoPage() {
  return <AvisoClinicoClient />;
}
