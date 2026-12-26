import type { Metadata, Viewport } from "next";
import { NativeBottomTabBar } from "@/components/NativeBottomTabBar";
import { NativeShellInitializer } from "@/components/NativeShellInitializer";
import { ServiceWorkerRegistrar } from "@/components/ServiceWorkerRegistrar";
import { CATALOG_METRICS, IS_NATIVE_SHELL } from "@/lib/brand";
import { LocaleProvider } from "@/lib/i18n/LocaleContext";
import "./globals.css";

const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "https://drugsconcomitant.com").replace(/\/+$/, "");

const GLOBAL_JSON_LD = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "WebApplication",
      "@id": `${SITE_URL}/#app`,
      name: "Concomitant Pascal",
      alternateName: "Pascal Interacciones de Medicamentos",
      url: SITE_URL,
      applicationCategory: "HealthApplication",
      operatingSystem: "Web",
      inLanguage: ["es", "en", "pt"],
      isAccessibleForFree: true,
      offers: {
        "@type": "Offer",
        price: "0",
        priceCurrency: "USD",
      },
      description: `Herramienta pública, gratuita y sin registro (0 % PHI) para revisar interacciones de medicamentos, ${CATALOG_METRICS.combos} combinaciones fijas (VIH/PrEP, H. pylori, tuberculosis, hepatitis C, cardiometabolismo), horarios de pastillero y farmacogenómica poblacional en España y Latinoamérica.`,
      audience: {
        "@type": "MedicalAudience",
        audienceType: "Patients, Caregivers, Clinicians",
      },
    },
    {
      "@type": "WebSite",
      "@id": `${SITE_URL}/#website`,
      url: SITE_URL,
      name: "Concomitant Pascal",
      inLanguage: ["es", "en", "pt"],
      potentialAction: {
        "@type": "SearchAction",
        target: `${SITE_URL}/?meds={search_term_string}`,
        "query-input": "required name=search_term_string",
      },
    },
  ],
};

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  alternates: {
    canonical: "/",
  },
  title: {
    default: "Pascal · Interacciones de Medicamentos, Combinaciones y Pastillero (LATAM y España)",
    template: "%s · Pascal",
  },
  description: `Revisa gratis y sin registro si tus medicamentos tienen interacciones, duplicidades o choques de horario. Incluye ${CATALOG_METRICS.inns} principios activos, ${CATALOG_METRICS.combos} combinaciones fijas (Pylera, Biktarvy, TLD, Truvada, Epclusa, Exforge, Janumet) y farmacogenómica poblacional CPIC/AEMPS.`,
  applicationName: "Concomitant Pascal",
  keywords: [
    "interacciones medicamentos",
    "interacciones de medicamentos",
    "se puede tomar juntos",
    "verificador de interacciones",
    "combinaciones de medicamentos",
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
    icon: [
      { url: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
      { url: "/icons/icon-512.png", sizes: "512x512", type: "image/png" },
    ],
    apple: [{ url: "/icons/apple-touch-icon.png", sizes: "180x180", type: "image/png" }],
  },
  appleWebApp: {
    capable: true,
    title: "Pascal Meds",
    statusBarStyle: "default",
  },
  openGraph: {
    type: "website",
    locale: "es_ES",
    url: SITE_URL,
    siteName: "Concomitant Pascal",
    title: "Pascal · Verificador gratuito de interacciones y seguridad de medicamentos",
    description: `Revisa tus medicamentos con lenguaje claro para pacientes, cuidadores y profesionales: interacciones, horarios, duplicidades, ${CATALOG_METRICS.combos} combinaciones fijas y farmacogenómica sin registro ni datos personales.`,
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
  viewportFit: "cover",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="es">
      <body
        className={`min-h-screen bg-[#f5f7f6] text-slate-900 antialiased selection:bg-teal-100 selection:text-teal-900 ${
          IS_NATIVE_SHELL ? "pb-20" : ""
        }`}
      >
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(GLOBAL_JSON_LD) }}
        />
        <ServiceWorkerRegistrar />
        <LocaleProvider>
          <NativeShellInitializer />
          {children}
          <NativeBottomTabBar />
        </LocaleProvider>
      </body>
    </html>
  );
}
