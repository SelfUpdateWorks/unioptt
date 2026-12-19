"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { verificationApi, type ProgrammeVerification } from "@/lib/api";
import { useShortlist, toSlug } from "@/lib/shortlist";
import { useResultsContext } from "@/lib/results-context";
import type { ShortlistEntry, ProgramMatchResult } from "@/lib/types";

const STATUS_CONFIG = {
  "exploring":    { label: "Keşfediliyor",  bg: "bg-slate-100",   text: "text-slate-600"   },
  "evaluating":   { label: "Değerlendiriliyor", bg: "bg-brand-50", text: "text-brand-700"   },
  "first-choice": { label: "İlk Tercih",    bg: "bg-emerald-50",  text: "text-emerald-700" },
} as const;

/** One row of the shortlist.
 *
 *  The row used to show `entry.matchScore`, the number frozen at the moment
 *  the programme was saved, while the detail page behind "Değerlendir" shows
 *  the live result. After any profile change the two disagreed, and a
 *  programme the new profile no longer qualifies for opened onto "Program
 *  bulunamadı". The row now shows the live score whenever the current ranking
 *  holds the programme, says so when the saved number differs, and says
 *  plainly when the programme has dropped out of the ranking.
 *  (Manual test round, 18 December 2026.)
 */
/** Whether the research agent has checked this programme against the
 *  university's own pages. Shortlisting a programme queues that check; the
 *  badge tells the student it is happening, and when it is done. */
function VerificationBadge({ v }: { v?: ProgrammeVerification }) {
  if (!v) return null;
  if (v.status === "verified") {
    const date = v.verified_at
      ? new Date(v.verified_at).toLocaleDateString("tr-TR", { day: "numeric", month: "short", year: "numeric" })
      : null;
    return (
      <span
        className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700"
        title="Başvuru koşulları üniversitenin kendi sayfalarından kaynaklı olarak kontrol edildi."
      >
        ✓ Resmî sayfalardan kontrol edildi{date ? ` · ${date}` : ""}
      </span>
    );
  }
  if (v.status === "queued" || v.status === "running") {
    return (
      <span
        className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-sky-50 text-sky-700"
        title="Bu programın koşulları üniversitenin kendi sayfalarından kontrol ediliyor. Hazır olunca Hazırlan sayfası kaynaklı bilgiyle güncellenir."
      >
        ⏳ Resmî sayfalar kontrol ediliyor
      </span>
    );
  }
  return null;
}

function ShortlistRow({ entry, live, ranked, verification, onRemove }: {
  entry:    ShortlistEntry;
  /** The programme in the current ranking, or null if it is not there. */
  live:     ProgramMatchResult | null;
  /** False while there is no current ranking to compare against. */
  ranked:   boolean;
  verification?: ProgrammeVerification;
  onRemove: () => void;
}) {
  const cfg      = STATUS_CONFIG[entry.status];
  const score    = live ? live.match_score : entry.matchScore;
  const dropped  = ranked && !live;
  const moved    = live != null && Math.round(live.match_score) !== Math.round(entry.matchScore);
  const scoreCls =
    score >= 80 ? "text-emerald-600" : score >= 65 ? "text-brand-600" : "text-amber-600";

  return (
    <div className="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden">
      <div className="p-4">
        <div className="flex items-start gap-3">
          {/* Info */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap mb-1">
              <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${cfg.bg} ${cfg.text}`}>
                {cfg.label}
              </span>
              {dropped && (
                <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-50 text-amber-700">
                  Güncel profilinle eşleşmiyor
                </span>
              )}
              <VerificationBadge v={verification} />
            </div>
            <p className="font-bold text-slate-900 text-sm leading-snug">
              {entry.universityName}
            </p>
            <p className="text-xs text-slate-600 mt-0.5">{entry.programmeName}</p>
            <p className="text-[11px] text-slate-400 mt-1">
              📍 {entry.city}, {entry.country}
              <span className="mx-1.5 text-slate-200">·</span>
              🌐 {entry.languageOfInstruction}
              <span className="mx-1.5 text-slate-200">·</span>
              {entry.netTuitionUsd === 0
                ? <span className="text-emerald-600 font-semibold">Ücretsiz</span>
                : <span>${(entry.totalAnnualCostUsd / 1000).toFixed(1)}k/yıl</span>}
            </p>
          </div>

          {/* Score */}
          <div className={`shrink-0 text-right`}>
            <span className={`text-2xl font-black tabular-nums ${dropped ? "text-slate-300" : scoreCls}`}>
              {score.toFixed(0)}
            </span>
            <p className="text-[10px] text-slate-400">/ 100</p>
            {moved && (
              <p className="text-[10px] text-slate-400 mt-0.5">eklerken {entry.matchScore.toFixed(0)}</p>
            )}
            {dropped && (
              <p className="text-[10px] text-slate-400 mt-0.5">eklerkenki puan</p>
            )}
          </div>
        </div>
      </div>

      {/* Actions */}
      <div className="flex border-t border-slate-100 divide-x divide-slate-100">
        <Link
          href={`/results/choose/${encodeURIComponent(toSlug(entry.universityName, entry.programmeName))}`}
          className="flex-1 py-2.5 text-center text-xs font-semibold text-brand-700 hover:bg-brand-50 transition-colors"
        >
          Değerlendir →
        </Link>
        <button
          onClick={onRemove}
          className="px-5 py-2.5 text-xs text-slate-400 hover:text-red-500 hover:bg-red-50 transition-colors"
        >
          Çıkar
        </button>
      </div>
    </div>
  );
}

export default function ChoosePage() {
  const { entries, count, MAX_ENTRIES, removeEntry } = useShortlist();
  const { results } = useResultsContext();
  const liveBySlug = new Map(
    (results?.results ?? []).map(r => [toSlug(r.university_name, r.program_name), r]),
  );

  // Verification badges. Best-effort: if the call fails the rows simply show none.
  const [verification, setVerification] = useState<Record<string, ProgrammeVerification>>({});
  const slugKey = entries.map(e => e.id).join(",");
  useEffect(() => {
    if (!slugKey) return;
    let cancelled = false;
    verificationApi.status(slugKey.split(","))
      .then(v => { if (!cancelled) setVerification(v); })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [slugKey]);

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Seçim Yap</h1>
          <p className="text-sm text-slate-400 mt-0.5">
            Shortlist — {count}/{MAX_ENTRIES} üniversite
          </p>
        </div>
        <Link href="/results/explore" className="btn-secondary text-xs px-3 py-2">
          + Keşfet'e Git
        </Link>
      </div>

      {/* Empty state */}
      {count === 0 && (
        <div className="bg-white border border-slate-100 rounded-2xl shadow-sm p-10 text-center">
          <p className="text-4xl mb-3">♡</p>
          <p className="font-semibold text-slate-800 mb-1">Shortlist'in boş</p>
          <p className="text-sm text-slate-400 mb-6">
            Keşfet'e git, ilgini çeken üniversiteleri ♡ ile kaydet ve buraya geri dön.
          </p>
          <Link href="/results/explore" className="btn-primary">
            Keşfet →
          </Link>
        </div>
      )}

      {/* Shortlist rows */}
      {count > 0 && (
        <div className="space-y-2">
          {entries.map(entry => (
            <ShortlistRow
              key={entry.id}
              entry={entry}
              live={liveBySlug.get(entry.id) ?? null}
              ranked={results != null}
              verification={verification[entry.id]}
              onRemove={() => removeEntry(entry.id)}
            />
          ))}
        </div>
      )}

      {/* Prompt to fill remaining slots */}
      {count > 0 && count < MAX_ENTRIES && (
        <div className="text-center py-3">
          <p className="text-sm text-slate-400 mb-2">
            {MAX_ENTRIES - count} slot daha boş — daha fazla seçenek ekle.
          </p>
          <Link href="/results/explore" className="text-sm font-semibold text-brand-600 hover:text-brand-800">
            + Keşfet'e Git
          </Link>
        </div>
      )}

      {/* Phase 2 coming soon teaser */}
      {count >= 2 && (
        <div className="p-4 bg-slate-50 border border-slate-100 rounded-2xl text-center">
          <p className="text-xs text-slate-400 font-medium">
            Faz 2 · Karar Desteği (yakında)
          </p>
          <p className="text-sm text-slate-600 mt-1">
            "Neden bu / Neden değil" analizi, öncelik ağırlıkları ve takas özeti
          </p>
        </div>
      )}
    </div>
  );
}
