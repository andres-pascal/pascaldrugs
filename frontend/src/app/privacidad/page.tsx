import type { Metadata } from "next";
import { PrivacidadClient } from "@/components/PrivacidadClient";

export const metadata: Metadata = {
  title: "Privacidad y Cero Datos Personales · Zero-PHI Privacy Policy",
  description:
    "Política de privacidad multidioma ES/EN/PT de Concomitant Pascal v2.2.0: sin cuentas, 0% PHI en servidor, OCR/WASM 100% en dispositivo, licencias Ed25519, IndexedDB y cifrado AES-256-GCM.",
  alternates: {
    canonical: "/privacidad",
  },
};

export default function PrivacidadPage() {
  return <PrivacidadClient />;
}
