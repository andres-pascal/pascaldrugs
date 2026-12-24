import type { Metadata } from "next";
import { ProLandingClient } from "@/components/ProLandingClient";

export const metadata: Metadata = {
  title: "Pascal Pro & Hospitalario — Optimizador con Grafo MBE, Petitorio en Stock y 4-Ejes (0 % PHI)",
  description:
    "Seguridad clínica 100 % abierta y gratis para pacientes y profesionales. Activa Prueba Pro 14 días sin tarjeta para resoluciones complejas ilimitadas con Grafo MBE, petitorio basado en stock (≤1.500 fármacos), Dossier PDF/HCE y Entorno Hospitalario 4-Ejes (≤40 fármacos · 0 % PHI).",
  alternates: {
    canonical: "/profesionales",
  },
};

export default function ProfesionalesPage() {
  return <ProLandingClient />;
}
