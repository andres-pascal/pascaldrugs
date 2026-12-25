import type { MetadataRoute } from "next";

export const dynamic = "force-static";

export default function manifest(): MetadataRoute.Manifest {
  return {
    id: "/",
    name: "Concomitant Pascal — Seguridad e Interacciones de Medicamentos",
    short_name: "Pascal Meds",
    description:
      "Verificador gratuito y sin registro de interacciones de medicamentos, combinaciones fijas, pastillero diario y farmacogenómica poblacional para España y LATAM.",
    start_url: "/",
    scope: "/",
    display: "standalone",
    orientation: "portrait-primary",
    background_color: "#f5f7f6",
    theme_color: "#0f766e",
    lang: "es",
    categories: ["medical", "health"],
    icons: [
      {
        src: "/icons/icon-192.png",
        sizes: "192x192",
        type: "image/png",
        purpose: "any",
      },
      {
        src: "/icons/icon-512.png",
        sizes: "512x512",
        type: "image/png",
        purpose: "any",
      },
      {
        src: "/icons/icon-maskable-512.png",
        sizes: "512x512",
        type: "image/png",
        purpose: "maskable",
      },
    ],
  };
}
