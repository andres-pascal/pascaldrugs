"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowRight, Search } from "lucide-react";
import { CATALOG_METRICS } from "@/lib/brand";

export interface DirectoryCardItem {
  slug: string;
  href: string;
  title: string;
  subtitle: string;
  badge: string;
  badgeTone: "rose" | "amber" | "indigo" | "teal";
  searchHaystack: string;
  groupKey: string;
}

export interface DirectoryGroup {
  key: string;
  label: string;
  description: string;
}

interface SeoDirectoryExplorerProps {
  placeholder: string;
  items: DirectoryCardItem[];
  groups: DirectoryGroup[];
}

function badgeClass(tone: DirectoryCardItem["badgeTone"]): string {
  switch (tone) {
    case "rose":
      return "bg-rose-100 text-rose-900 ring-rose-200";
    case "amber":
      return "bg-amber-100 text-amber-950 ring-amber-200";
    case "indigo":
      return "bg-indigo-100 text-indigo-900 ring-indigo-200";
    default:
      return "bg-teal-100 text-teal-900 ring-teal-200";
  }
}

export function SeoDirectoryExplorer({ placeholder, items, groups }: SeoDirectoryExplorerProps) {
  const [query, setQuery] = useState("");
  const [activeGroup, setActiveGroup] = useState<string>("all");

  const normQuery = query
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();

  const filtered = useMemo(() => {
    return items.filter((item) => {
      if (activeGroup !== "all" && item.groupKey !== activeGroup) return false;
      if (!normQuery) return true;
      return normQuery.split(/\s+/).every((tok) => item.searchHaystack.includes(tok));
    });
  }, [items, activeGroup, normQuery]);

  const groupedToShow = useMemo(() => {
    return groups
      .filter((g) => activeGroup === "all" || g.key === activeGroup)
      .map((g) => ({
        ...g,
        cards: filtered.filter((item) => item.groupKey === g.key),
      }))
      .filter((g) => g.cards.length > 0);
  }, [groups, activeGroup, filtered]);

  return (
    <div className="space-y-6">
      <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={placeholder}
            aria-label={placeholder}
            className="w-full rounded-xl border border-slate-300 bg-slate-50/70 py-2.5 pl-10 pr-4 text-sm text-slate-900 placeholder:text-slate-500 focus:border-teal-700 focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-600/20"
          />
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setActiveGroup("all")}
            className={`rounded-lg px-3 py-1 text-xs font-semibold transition ${
              activeGroup === "all"
                ? "bg-teal-800 text-white"
                : "bg-slate-100 text-slate-700 hover:bg-slate-200"
            }`}
          >
            Todos ({items.length})
          </button>
          {groups.map((g) => {
            const count = items.filter((i) => i.groupKey === g.key).length;
            if (count === 0) return null;
            const active = activeGroup === g.key;
            return (
              <button
                key={g.key}
                type="button"
                onClick={() => setActiveGroup(g.key)}
                className={`rounded-lg px-3 py-1 text-xs font-semibold transition ${
                  active ? "bg-teal-800 text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {g.label} ({count})
              </button>
            );
          })}
        </div>
      </div>

      {groupedToShow.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-600">
          No encontramos coincidencias directas para &ldquo;{query}&rdquo; en este directorio.{" "}
          <Link href={`/?meds=${encodeURIComponent(query)}`} className="font-bold text-teal-800 underline">
            Búscalo en el analizador completo Pascal ({CATALOG_METRICS.inns} activos · {CATALOG_METRICS.combos} combinaciones · FDA/AEMPS/CPIC) →
          </Link>
        </div>
      ) : (
        groupedToShow.map((grp) => (
          <section key={grp.key} className="space-y-3">
            <div>
              <h2 className="text-lg font-extrabold text-slate-900">{grp.label}</h2>
              <p className="text-xs text-slate-600">{grp.description}</p>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              {grp.cards.map((card) => (
                <Link
                  key={card.slug}
                  href={card.href}
                  className="group flex flex-col justify-between gap-2 rounded-xl border border-slate-200 bg-white p-4 shadow-2xs transition hover:border-teal-400 hover:bg-teal-50/30"
                >
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h3 className="text-sm font-bold text-slate-900 group-hover:text-teal-900">
                        {card.title}
                      </h3>
                      <span className={`rounded-full px-2 py-0.5 text-[11px] font-bold ring-1 ${badgeClass(card.badgeTone)}`}>
                        {card.badge}
                      </span>
                    </div>
                    <p className="line-clamp-2 text-xs leading-relaxed text-slate-600">{card.subtitle}</p>
                  </div>
                  <span className="inline-flex items-center gap-1 text-xs font-semibold text-teal-800 group-hover:translate-x-0.5 transition-transform">
                    Ver explicación y alternativas
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </span>
                </Link>
              ))}
            </div>
          </section>
        ))
      )}
    </div>
  );
}
