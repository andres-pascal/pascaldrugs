import type { Metadata } from "next";
import { ProLandingClient } from "@/components/ProLandingClient";

export const metadata: Metadata = {
  title: "Pascal Pro Clínico — Membrete, Dossier PDF y Plantillas HCE (0 % PHI)",
  description:
    "Herramienta de productividad clínica para médicos, residentes y farmacéuticos en LATAM y España: membrete y logo propios, Dossier Clínico PDF sin recortes, formatos RAYEN/TrakCare/Selene/Diraya y licencias Zero-PHI Ed25519.",
  alternates: {
    canonical: "/profesionales",
  },
};

export default function ProfesionalesPage() {
  return <ProLandingClient />;
}
