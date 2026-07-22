"use client";
import Link from "next/link";
import { useShortlist } from "@/lib/shortlist";

/**
 * Appears at the bottom of the Explore workspace when the shortlist has ≥1 entry.
 * Sticky so it floats above the card grid as the student scrolls.
 */
export function ShortlistDock() {
  const { entries, count, MAX_ENTRIES, removeEntry } = useShortlist();

  if (count === 0) return null;

  return (
    <div className="sticky bottom-4 z-20 pointer-events-none">
      <div className="max-w-5xl mx-auto px-0">
        <div className="pointer-events-auto bg-slate-900 border border-slate-700 rounded-2xl shadow-xl p-3 flex items-center gap-3">

          {/* Count + label */}
          <div className="shrink-0 flex items-center gap-2 pl-1">
            <span className="text-white font-black text-sm tabular-nums">{count}</span>
            <span className="text-slate-400 text-xs">/ {MAX_ENTRIES}</span>
            <span className="text-slate-500 text-xs hidden sm:inline">kayıtlı</span>
          </div>

          {/* University chips */}
          <div className="flex-1 flex items-center gap-1.5 flex-wrap min-w-0">
            {entries.map(e => (
              <span
                key={e.id}
                className="inline-flex items-center gap-1 px-2.5 py-1 bg-slate-800 border border-slate-600 rounded-full text-[11px] text-slate-200 max-w-[120px]"
              >
                <span className="truncate">{e.universityName}</span>
                <button
                  onClick={() => removeEntry(e.id)}
                  className="shrink-0 text-slate-500 hover:text-slate-200 ml-0.5 text-xs leading-none"
                  aria-label={`${e.universityName} çıkar`}
                >
                  ×
                </button>
              </span>
            ))}
          </div>

          {/* CTA */}
          <Link
            href="/results/choose"
            className="shrink-0 px-4 py-2 bg-brand-600 hover:bg-brand-700 text-white text-xs font-bold rounded-xl transition-colors whitespace-nowrap"
          >
            Seç → ({count})
          </Link>
        </div>
      </div>
    </div>
  );
}
