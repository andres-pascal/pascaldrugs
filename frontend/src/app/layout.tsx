import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL || "https://drugsconcomitant.com"),
  title: {
    default: "Pascal · Interacciones de Medicamentos, Pastillero y Farmacogenómica (LATAM y España)",
    template: "%s · Pascal",
  },
  description:
    "Herramienta abierta, gratuita y sin registro para revisar combinaciones de medicamentos, duplicidades, horarios, embarazo, pediatría, farmacogenómica poblacional (CPIC/ClinPGx) y posibles efectos adversos en Latinoamérica y España.",
  applicationName: "Drugs Concomitant Pascal",
  keywords: [
    "interacciones medicamentos",
    "farmacogenómica",
    "concomitancia",
    "pastillero",
    "efectos adversos",
    "CPIC",
    "AEMPS CIMA",
    "LATAM",
    "España",
  ],
  icons: {
    icon: "/pascal/pascal-welcome.jpg",
    apple: "/pascal/pascal-welcome.jpg",
  },
  openGraph: {
    type: "website",
    locale: "es_ES",
    siteName: "Drugs Concomitant Pascal",
    title: "Pascal · Acompañante abierto de seguridad y combinaciones de medicamentos",
    description:
      "Revisa tus medicamentos con lenguaje claro para pacientes, cuidadores y profesionales: interacciones, horarios, duplicidades, farmacogenómica y detección pasiva sin registro ni datos personales.",
    images: [
      {
        url: "/pascal/pascal-welcome.jpg",
        width: 512,
        height: 512,
        alt: "Pascal, perro Fila Brasileiro negro acompañante de seguridad farmacológica",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Pascal · Seguridad y combinaciones de medicamentos (LATAM y España)",
    description:
      "Consulta gratuita, anónima y basada en evidencia científica abierta para pacientes, cuidadores y profesionales.",
    images: ["/pascal/pascal-welcome.jpg"],
  },
  robots: {
    index: true,
    follow: true,
  },
};

export const viewport: Viewport = {
  themeColor: "#0f766e",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="es">
      <body className="min-h-screen bg-[#f5f7f6] text-slate-900 antialiased selection:bg-teal-100 selection:text-teal-900">
        {children}
      </body>
    </html>
  );
}
