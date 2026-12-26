"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BookOpen, Pill, Syringe, Zap } from "lucide-react";
import { IS_NATIVE_SHELL } from "@/lib/brand";
import { triggerNativeHaptic } from "@/lib/nativeBridge";

const NATIVE_TABS: Array<{
  href: string;
  label: string;
  match: (pathname: string) => boolean;
  Icon: typeof Pill;
}> = [
  {
    href: "/",
    label: "Analizar",
    match: (p) => p === "/" || p === "/index.html",
    Icon: Pill,
  },
  {
    href: "/rapido",
    label: "Radar 10s",
    match: (p) => p.startsWith("/rapido"),
    Icon: Zap,
  },
  {
    href: "/guias",
    label: "Guías MBE",
    match: (p) => p.startsWith("/guias"),
    Icon: BookOpen,
  },
  {
    href: "/vacunas",
    label: "Vacunas",
    match: (p) => p.startsWith("/vacunas"),
    Icon: Syringe,
  },
];

/**
 * Native iOS/Android Bottom Tab Bar (Phase 1 · v2.58.0 · Apple 4.2 native navigation parity).
 * Rendered EXCLUSIVELY inside the Capacitor native shell (`IS_NATIVE_SHELL === true`) with
 * `safe-area-inset-bottom` clearance and light haptic feedback; hidden on Web and during print.
 */
export function NativeBottomTabBar() {
  const pathname = usePathname() || "/";
  if (!IS_NATIVE_SHELL) return null;

  return (
    <nav
      aria-label="Navegación principal móvil"
      data-testid="native-bottom-tab-bar"
      className="pb-safe fixed inset-x-0 bottom-0 z-50 border-t border-slate-200/90 bg-white/95 backdrop-blur-md print:hidden"
    >
      <div className="mx-auto grid max-w-lg grid-cols-4 px-1 pt-1.5">
        {NATIVE_TABS.map(({ href, label, match, Icon }) => {
          const active = match(pathname);
          return (
            <Link
              key={href}
              href={href}
              onClick={() => void triggerNativeHaptic("LIGHT")}
              aria-current={active ? "page" : undefined}
              className={`flex flex-col items-center justify-center gap-0.5 rounded-xl py-1 text-[10.5px] font-bold transition ${
                active
                  ? "bg-teal-50 text-teal-800"
                  : "text-slate-500 hover:bg-slate-50 hover:text-slate-800"
              }`}
            >
              <Icon
                className={`h-5 w-5 ${active ? "stroke-[2.4] text-teal-700" : "stroke-[1.9]"}`}
                aria-hidden="true"
              />
              <span>{label}</span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
