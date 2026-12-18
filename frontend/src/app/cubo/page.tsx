import type { Metadata } from "next";
import { CubeWorkspaceClient } from "@/components/cube/CubeWorkspaceClient";

export const metadata: Metadata = {
  title: "Cubo Genómico v3.1 (Beta Privada · 0 % PHI) | Concomitant Pascal",
  description:
    "Evalúa credibilidad post-prueba (WGS, WES, Sanger, tellmeGen/23andMe), siguiente examen exacto, acciones rutinarias basadas en evidencia, Brief APS <90 s y Pasaporte QR/FHIR IPS-LAC sin subir ADN.",
  robots: {
    index: false,
    follow: false,
    nocache: true,
    googleBot: {
      index: false,
      follow: false,
    },
  },
};

export default function CuboPage() {
  return <CubeWorkspaceClient />;
}
