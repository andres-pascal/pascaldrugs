import type { Metadata } from "next";
import { PrivacidadClient } from "@/components/PrivacidadClient";

export const metadata: Metadata = {
  title: "Privacidad y Cero Datos Personales · Zero-PHI Privacy Policy",
  description:
    "Política de privacidad multidioma ES/EN/PT de Concomitant Pascal: sin cuentas, 0 % PHI en servidor, OCR/WASM y genómica 100 % en dispositivo, licencias Ed25519, IndexedDB y cifrado AES-256-GCM. Contacto: soporte@drugsconcomitant.com.",
  alternates: {
    canonical: "/privacidad",
  },
};

export default function PrivacidadPage() {
  return <PrivacidadClient />;
}
