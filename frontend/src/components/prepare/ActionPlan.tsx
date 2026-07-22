"use client";
/**
 * ActionPlan — Section 3: Personalized Action Plan
 *
 * Renders the full task list from PrepareResponse.tasks.
 * Tasks arrive pre-sorted from the backend (critical → high → medium → low).
 * No re-sorting here — backend is authoritative.
 *
 * Each task card is collapsible: collapsed shows title + badges,
 * expanded shows reason, completion_rule, estimated_impact, and CTA.
 */
import { useState } from "react";
import type { PrepareTask } from "@/lib/types";

// ── Constants ─────────────────────────────────────────────────────────────────

const PRIORITY_CFG: Record<string, { bg: string; text: string; border: string; bar: string; label: string }> = {
  critical: { bg: "bg-red-50",     text: "text-red-700",    border: "border-red-200",    bar: "bg-red-500",    label: "Kritik"  },
  high:     { bg: "bg-orange-50",  text: "text-orange-700", border: "border-orange-200", bar: "bg-orange-500", label: "Yüksek"  },
  medium:   { bg: "bg-amber-50",   text: "text-amber-700",  border: "border-amber-200",  bar: "bg-amber-400",  label: "Orta"    },
  low:      { bg: "bg-slate-50",   text: "text-slate-600",  border: "border-slate-200",  bar: "bg-slate-300",  label: "Düşük"   },
};

const CAT_ICONS: Record<string, string> = {
  language: "🌐", academic: "🎓", portfolio: "🎨",
  financial: "💰", documents: "📄", application: "📋",
};

const EFFORT_ICONS: Record<string, string> = { low: "⚡", medium: "🔧", high: "🔥" };

// ── Task card ─────────────────────────────────────────────────────────────────

function TaskCard({
  task,
  expanded,
  onToggle,
}: {
  task:     PrepareTask;
  expanded: boolean;
  onToggle: () => void;
}) {
  const p = PRIORITY_CFG[task.priority] ?? PRIORITY_CFG.low;

  return (
    <div className={`bg-white border rounded-xl overflow-hidden transition-shadow hover:shadow-sm ${
      task.is_on_critical_path ? "border-l-4 " + p.border : "border-slate-100"
    }`}>
      {/* Collapsed row */}
      <button
        onClick={onToggle}
        className="w-full text-left px-4 py-3 flex items-start gap-3"
      >
        {/* Priority bar */}
        <div className={`w-1 self-stretch rounded-full shrink-0 ${p.bar}`} />

        {/* Icon + title */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-1.5 flex-wrap mb-0.5">
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${p.bg} ${p.text}`}>
              {p.label}
            </span>
            {task.is_blocking && (
              <span className="text-[10px] text-red-500 font-semibold">🔒 Engelleyici</span>
            )}
            {task.is_on_critical_path && (
              <span className="text-[10px] text-slate-400">⚡ Kritik Yol</span>
            )}
          </div>
          <p className="text-sm font-bold text-slate-900 leading-snug">
            {CAT_ICONS[task.category] ?? "📌"} {task.title}
          </p>
          <p className="text-[11px] text-slate-500 mt-0.5 line-clamp-1">{task.reason}</p>
        </div>

        {/* Badges */}
        <div className="shrink-0 flex flex-col items-end gap-1 ml-2">
          {task.estimated_duration_months > 0 && (
            <span className="text-[10px] text-slate-500 whitespace-nowrap">
              {task.estimated_duration_months} ay
            </span>
          )}
          <span className="text-[10px] text-slate-400 whitespace-nowrap">
            {EFFORT_ICONS[task.effort_level]} {task.effort_label}
          </span>
          <span className="text-slate-300 text-[11px] mt-1">{expanded ? "▲" : "▼"}</span>
        </div>
      </button>

      {/* Expanded detail */}
      {expanded && (
        <div className="px-4 pb-4 pt-1 border-t border-slate-50 space-y-3">
          <InfoRow label="Neden bu görev?" value={task.reason} />
          <InfoRow label="Tamamlama kuralı"  value={task.completion_rule} />
          <InfoRow label="Etkisi"            value={task.estimated_impact} />

          {task.depends_on.length > 0 && (
            <div>
              <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-1">
                Ön koşullar
              </p>
              <div className="flex gap-1.5 flex-wrap">
                {task.depends_on.map(dep => (
                  <span key={dep} className="text-[10px] px-2 py-0.5 bg-slate-100 text-slate-600 rounded-full font-mono">
                    {dep}
                  </span>
                ))}
              </div>
            </div>
          )}

          {task.cta_url && task.cta_label && (
            <a
              href={task.cta_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-[12px] font-semibold text-brand-600 hover:text-brand-800 mt-1"
            >
              {task.cta_label} →
            </a>
          )}
        </div>
      )}
    </div>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-0.5">
        {label}
      </p>
      <p className="text-[12px] text-slate-700 leading-relaxed">{value}</p>
    </div>
  );
}

// ── Priority group ────────────────────────────────────────────────────────────

function PriorityGroup({
  priority, tasks, expandedId, onToggle,
}: {
  priority:   string;
  tasks:      PrepareTask[];
  expandedId: string | null;
  onToggle:   (id: string) => void;
}) {
  const p = PRIORITY_CFG[priority] ?? PRIORITY_CFG.low;
  if (tasks.length === 0) return null;

  return (
    <div className="space-y-1.5">
      <div className="flex items-center gap-2 px-1">
        <div className={`w-1.5 h-1.5 rounded-full ${p.bar}`} />
        <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
          {p.label} Öncelik — {tasks.length} görev
        </p>
      </div>
      {tasks.map(t => (
        <TaskCard
          key={t.task_id}
          task={t}
          expanded={expandedId === t.task_id}
          onToggle={() => onToggle(t.task_id)}
        />
      ))}
    </div>
  );
}

// ── Main ──────────────────────────────────────────────────────────────────────

interface Props {
  tasks: PrepareTask[];
}

export function ActionPlan({ tasks }: Props) {
  const [expandedId, setExpandedId] = useState<string | null>(
    // Auto-expand the first task (recommended next action is always first)
    tasks[0]?.task_id ?? null,
  );

  function toggle(id: string) {
    setExpandedId(prev => (prev === id ? null : id));
  }

  const byPriority: Record<string, PrepareTask[]> = {
    critical: [], high: [], medium: [], low: [],
  };
  for (const t of tasks) {
    (byPriority[t.priority] ?? byPriority.low).push(t);
  }

  if (tasks.length === 0) {
    return (
      <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-6 text-center">
        <p className="text-3xl mb-2">🎉</p>
        <p className="font-bold text-emerald-800">Tüm gereksinimler karşılanıyor!</p>
        <p className="text-sm text-emerald-700 mt-1">Başvuru için hazırsın.</p>
      </div>
    );
  }

  return (
    <div className="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden">
      {/* Header */}
      <div className="px-5 pt-5 pb-3 border-b border-slate-50 flex items-center justify-between">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
            Kişisel Aksiyon Planı
          </p>
          <p className="text-xs text-slate-500 mt-0.5">{tasks.length} görev · öncelik sırasıyla</p>
        </div>
        <span className="text-xs text-slate-400 font-medium">Detay için tıkla</span>
      </div>

      <div className="px-4 py-4 space-y-4">
        {(["critical", "high", "medium", "low"] as const).map(priority => (
          <PriorityGroup
            key={priority}
            priority={priority}
            tasks={byPriority[priority]}
            expandedId={expandedId}
            onToggle={toggle}
          />
        ))}
      </div>
    </div>
  );
}
