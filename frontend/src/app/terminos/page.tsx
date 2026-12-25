import type { Metadata } from "next";
import { TerminosClient } from "@/components/TerminosClient";
import { IS_NATIVE_SHELL } from "@/lib/brand";

export const metadata: Metadata = {
  title: "Términos de Uso y Aviso Legal · Terms of Use & Legal Notice",
  description: IS_NATIVE_SHELL
    ? "Términos de uso, alcance No-SaMD y arquitectura 0 % PHI de Concomitant Pascal."
    : "Términos de uso, alcance No-SaMD, arquitectura 0 % PHI, licencias comerciales Ed25519 y contacto institucional de Concomitant Pascal (soporte@drugsconcomitant.com).",
  alternates: {
    canonical: "/terminos",
  },
};

export default function TerminosPage() {
  return <TerminosClient />;
}
