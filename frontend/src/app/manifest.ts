import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Drugs Concomitant Pascal — Seguridad e Interacciones de Medicamentos",
    short_name: "Pascal Meds",
    description:
      "Verificador gratuito y sin registro de interacciones de medicamentos, combinaciones fijas, pastillero diario y farmacogenómica poblacional para España y LATAM.",
    start_url: "/",
    display: "standalone",
    background_color: "#f5f7f6",
    theme_color: "#0f766e",
    lang: "es",
    icons: [
      {
        src: "/pascal/pascal-welcome.jpg",
        sizes: "512x512",
        type: "image/jpeg",
      },
    ],
  };
}
