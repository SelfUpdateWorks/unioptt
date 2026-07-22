"use client";
/**
 * PreparePage — /results/prepare
 *
 * Section map (from user spec):
 *  1. Shortlisted Programs      — program selector pill tabs
 *  2. Overall Preparation Progress — ReadinessWidget
 *  3. Personalized Action Plan  — ActionPlan
 *  4. Missing Requirements      — RequirementsPanel (top half)
 *  5. Completed Requirements    — RequirementsPanel (bottom half)
 *  6. Application Information   — ApplicationPanel
 *  7. Scholarships              — ScholarshipsPanel
 *  8. AI Coach Recommendations  — CoachPanel
 *  9. Preparation Timeline      — TimelineStrip
 *
 * Data flow:
 *  shortlist hook    → Section 1 (always available)
 *  usePrepare hook   → Sections 2–9 (fetches real API, falls back to mock)
 *
 * Business logic: zero. All computation in backend (task_generator.py,
 * readiness.py). React renders what PrepareResponse sends.
 */
import Link from "next/link";
import { useState, useEffect } from "react";
import { useShortlist }              from "@/lib/shortlist";
import { track } from "@/lib/analytics";
import { usePrepare }                from "@/lib/use-prepare";
import { ReadinessWidget }           from "@/components/prepare/ReadinessWidget";
import { ActionPlan }                from "@/components/prepare/ActionPlan";
import { RequirementsPanel }         from "@/components/prepare/RequirementsPanel";
import { ApplicationPanel }          from "@/components/prepare/ApplicationPanel";
import { ScholarshipsPanel }         from "@/components/prepare/ScholarshipsPanel";
import { CoachPanel }                from "@/components/prepare/CoachPanel";
import { TimelineStrip }             from "@/components/prepare/TimelineStrip";
import type { ShortlistEntry }       from "@/lib/types";

// ── Section header ────────────────────────────────────────────────────────────
function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 px-1">
      {children}
    </p>
  );
}

// ── Score badge ───────────────────────────────────────────────────────────────
function ScoreBadge({ score }: { score: number }) {
  const cls =
    score >= 80 ? "text-emerald-600" :
    score >= 65 ? "text-brand-600"   :
                  "text-amber-600";
  return <span className={`text-xs font-black tabular-nums ${cls}`}>{Math.round(score)}</span>;
}

// ── Section 1: Program selector ───────────────────────────────────────────────
function ProgramSelector({
  entries,
  selectedId,
  onSelect,
}: {
  entries:    ShortlistEntry[];
  selectedId: string | null;
  onSelect:   (id: string) => void;
}) {
  return (
    <div className="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden">
      <div className="px-5 pt-4 pb-2 border-b border-slate-50">
        <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
          Shortlist'indeki Programlar
        </p>
        <p className="text-xs text-slate-400 mt-0.5">
          Hazırlık planı görmek istediğin programı seç
        </p>
      </div>
      <div className="p-3 flex flex-col gap-1.5">
        {entries.map(entry => {
          const isSelected = entry.id === selectedId;
          return (
            <button
              key={entry.id}
              onClick={() => onSelect(entry.id)}
              className={`w-full text-left rounded-xl px-3 py-2.5 flex items-center gap-3 transition-colors ${
                isSelected
                  ? "bg-brand-50 border border-brand-200"
                  : "bg-slate-50 border border-slate-100 hover:bg-slate-100"
              }`}
            >
              <div className="flex-1 min-w-0">
                <p className={`text-sm font-bold leading-snug truncate ${
                  isSelected ? "text-brand-800" : "text-slate-800"
                }`}>
                  {entry.universityName}
                </p>
                <p className="text-[10px] text-slate-500 truncate">{entry.programmeName}</p>
                <p className="text-[10px] text-slate-400 mt-0.5">
                  📍 {entry.city}, {entry.country}
                  {entry.netTuitionUsd === 0 ? (
                    <span className="ml-1.5 text-emerald-600 font-semibold">Ücretsiz</span>
                  ) : (
                    <span className="ml-1.5">${(entry.totalAnnualCostUsd / 1000).toFixed(1)}k/yıl</span>
                  )}
                </p>
              </div>
              <div className="shrink-0 text-right">
                <ScoreBadge score={entry.matchScore} />
                {isSelected && (
                  <p className="text-[9px] text-brand-500 font-bold mt-0.5">Seçili</p>
                )}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}

// ── Skeleton loader ───────────────────────────────────────────────────────────
function SkeletonCard({ lines = 3 }: { lines?: number }) {
  return (
    <div className="bg-white border border-slate-100 rounded-2xl shadow-sm p-5 space-y-3 animate-pulse">
      <div className="h-2 w-24 bg-slate-100 rounded" />
      {Array.from({ length: lines }).map((_, i) => (
        <div key={i} className={`h-3 bg-slate-100 rounded ${i === lines - 1 ? "w-2/3" : "w-full"}`} />
      ))}
    </div>
  );
}

// ── Mock badge ────────────────────────────────────────────────────────────────
function MockBadge() {
  return (
    <div className="flex items-center gap-2 px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-xl text-[10px] text-slate-500">
      <span className="w-1.5 h-1.5 rounded-full bg-amber-400 inline-block" />
      Demo verisi — hazırlık motoru bağlandığında gerçek plan görüntülenir
    </div>
  );
}

// ── Empty shortlist state ─────────────────────────────────────────────────────
function EmptyShortlist() {
  return (
    <div className="bg-white border border-slate-100 rounded-2xl shadow-sm p-10 text-center">
      <p className="text-4xl mb-3">📋</p>
      <p className="font-semibold text-slate-800 mb-1">Henüz shortlist yok</p>
      <p className="text-sm text-slate-400 mb-6">
        Keşfet'te üniversiteleri kaydet, ardından buraya gel.
      </p>
      <Link href="/results/explore" className="btn-primary">
        Keşfet →
      </Link>
    </div>
  );
}

// ── Prepare workspace (Sections 2–9) ──────────────────────────────────────────
function PrepareWorkspace({ entry }: { entry: ShortlistEntry }) {
  const { data, loading, isMock } = usePrepare(entry.id, entry);

  if (loading) {
    return (
      <div className="space-y-3">
        <SkeletonCard lines={4} />
        <SkeletonCard lines={5} />
        <SkeletonCard lines={3} />
      </div>
    );
  }

  if (!data) return null;

  return (
    <div className="space-y-3">
      {/* Mock badge — shown when backend endpoint not yet available */}
      {isMock && <MockBadge />}

      {/* Program banner */}
      <div className="bg-slate-900 text-white rounded-2xl px-5 py-4 flex items-center gap-4">
        <span className="text-3xl shrink-0">{data.program.flag_emoji}</span>
        <div className="flex-1 min-w-0">
          <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-0.5">
            Seçili Program
          </p>
          <p className="font-bold text-base leading-snug truncate">{data.program.university_name}</p>
          <p className="text-[12px] text-slate-300 truncate">{data.program.program_name}</p>
          <p className="text-[11px] text-slate-500 mt-1">
            📍 {data.program.city} · {data.program.language_of_instruction} · {data.program.pathway_type}
          </p>
        </div>
        <div className="shrink-0 text-right">
          <p className="text-2xl font-black tabular-nums text-emerald-400">{data.program.match_score}</p>
          <p className="text-[9px] text-slate-500">eşleşme</p>
        </div>
      </div>

      {/* Section 2: Readiness */}
      <ReadinessWidget readiness={data.readiness} tasks={data.tasks} />

      {/* Section 3: Action Plan */}
      <ActionPlan tasks={data.tasks} />

      {/* Sections 4+5: Requirements */}
      <RequirementsPanel
        missing={data.missing_requirements}
        completed={data.completed_requirements}
      />

      {/* Section 6: Application */}
      <ApplicationPanel application={data.application} />

      {/* Section 7: Scholarships */}
      <ScholarshipsPanel scholarships={data.scholarships} />

      {/* Section 8: Coach */}
      <CoachPanel
        warnings={data.warnings}
        dataQuality={data.data_quality}
      />

      {/* Section 9: Timeline */}
      <TimelineStrip timeline={data.timeline} tasks={data.tasks} />
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────
export default function PreparePage() {
  const { entries, count } = useShortlist();
  const [selectedId, setSelectedId] = useState<string | null>(entries[0]?.id ?? null);

  const selectedEntry = entries.find(e => e.id === selectedId) ?? null;

  // Sync selectedId when shortlist changes (entry removed)
  if (selectedId && !entries.some(e => e.id === selectedId)) {
    setSelectedId(entries[0]?.id ?? null);
  }

  // Track page visit whenever the selected program changes (covers initial load too)
  useEffect(() => {
    if (selectedEntry) {
      track("prepare_page_visited", { university_name: selectedEntry.universityName });
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedEntry?.id]);

  return (
    <div className="space-y-3 pb-10">
      {/* Page header */}
      <div>
        <h1 className="text-xl font-bold text-slate-900">Hazırlan</h1>
        <p className="text-sm text-slate-400 mt-0.5">
          Kişisel aksiyon planı · başvuru takvimi · burs fırsatları
        </p>
      </div>

      {/* Empty state */}
      {count === 0 && <EmptyShortlist />}

      {/* Section 1: Program selector */}
      {count > 0 && (
        <ProgramSelector
          entries={entries}
          selectedId={selectedId}
          onSelect={setSelectedId}
        />
      )}

      {/* Sections 2–9: Workspace */}
      {selectedEntry && <PrepareWorkspace key={selectedEntry.id} entry={selectedEntry} />}
    </div>
  );
}
