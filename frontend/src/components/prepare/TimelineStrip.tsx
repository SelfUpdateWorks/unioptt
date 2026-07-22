"use client";
/**
 * TimelineStrip — Section 9: Preparation Timeline
 *
 * Renders 4 fixed phase columns (always present, even when empty).
 * Task pills are placed in the phase matching their timeline_start_month.
 * Critical path tasks are highlighted.
 *
 * All timeline data is pre-computed by the backend:
 *   timeline.phases[].task_ids   → which tasks appear in each phase
 *   tasks[].is_on_critical_path  → whether to highlight
 *   tasks[].timeline_end_month   → shown as "ends month X"
 */
import type { PreparationTimeline, PrepareTask } from "@/lib/types";

// ── Priority color for pills ──────────────────────────────────────────────────
const PILL_CFG: Record<string, { bg: string; text: string; ring: string }> = {
  critical: { bg: "bg-red-100",    text: "text-red-700",    ring: "ring-red-400"    },
  high:     { bg: "bg-orange-100", text: "text-orange-700", ring: "ring-orange-400" },
  medium:   { bg: "bg-amber-100",  text: "text-amber-700",  ring: "ring-amber-400"  },
  low:      { bg: "bg-slate-100",  text: "text-slate-600",  ring: "ring-slate-300"  },
};

const CAT_ICONS: Record<string, string> = {
  language: "🌐", academic: "🎓", portfolio: "🎨",
  financial: "💰", documents: "📄", application: "📋",
};

// ── Phase column ──────────────────────────────────────────────────────────────
function PhaseColumn({
  label,
  monthRange,
  taskIds,
  taskMap,
  criticalIds,
}: {
  label:       string;
  monthRange:  [number, number];
  taskIds:     string[];
  taskMap:     Map<string, PrepareTask>;
  criticalIds: Set<string>;
}) {
  const isFirstPhase = monthRange[0] === 0;

  return (
    <div className="flex-1 min-w-0">
      {/* Phase header */}
      <div className={`px-2 py-1.5 rounded-t-lg border-b-2 ${
        isFirstPhase
          ? "bg-brand-50 border-brand-300"
          : "bg-slate-50 border-slate-200"
      }`}>
        <p className={`text-[10px] font-bold uppercase tracking-wider leading-tight ${
          isFirstPhase ? "text-brand-700" : "text-slate-500"
        }`}>
          {label}
        </p>
        <p className="text-[9px] text-slate-400 mt-0.5">
          Ay {monthRange[0]}–{monthRange[1]}
        </p>
      </div>

      {/* Task pills */}
      <div className="pt-2 space-y-1.5 min-h-[80px]">
        {taskIds.length === 0 && (
          <p className="text-[10px] text-slate-300 italic px-1 pt-1">—</p>
        )}
        {taskIds.map(tid => {
          const task = taskMap.get(tid);
          if (!task) return null;
          const p = PILL_CFG[task.priority] ?? PILL_CFG.low;
          const isCritPath = criticalIds.has(tid);

          return (
            <div
              key={tid}
              className={`rounded-lg px-2 py-1.5 text-[10px] font-medium leading-tight ${p.bg} ${p.text} ${
                isCritPath ? `ring-1 ${p.ring}` : ""
              }`}
            >
              <span className="mr-1">{CAT_ICONS[task.category] ?? "📌"}</span>
              <span className="break-words">{task.title}</span>
              {task.timeline_end_month > 0 && (
                <p className="text-[9px] opacity-70 mt-0.5">
                  → Ay {task.timeline_end_month}
                  {isCritPath && " ⚡"}
                </p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ── Main ──────────────────────────────────────────────────────────────────────
interface Props {
  timeline: PreparationTimeline;
  tasks:    PrepareTask[];
}

export function TimelineStrip({ timeline, tasks }: Props) {
  const taskMap   = new Map(tasks.map(t => [t.task_id, t]));
  const criticalIds = new Set(timeline.critical_path_task_ids);

  return (
    <div className="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden">
      {/* Header */}
      <div className="px-5 pt-4 pb-3 border-b border-slate-50 flex items-center justify-between">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
            Hazırlık Takvimi
          </p>
          {timeline.total_months !== null ? (
            <p className="text-xs text-slate-500 mt-0.5">
              Toplam kritik yol: <span className="font-bold text-slate-700">{timeline.total_months} ay</span>
            </p>
          ) : (
            <p className="text-xs text-amber-600 mt-0.5">⚠ Başvuru tarihi bilinmeden toplam süre hesaplanamıyor</p>
          )}
        </div>
        {criticalIds.size > 0 && (
          <div className="flex items-center gap-1 text-[10px] text-slate-400">
            <span className="w-2 h-2 rounded-full border border-slate-400 inline-block" />
            Kritik yol
          </div>
        )}
      </div>

      {/* Phase columns */}
      <div className="p-4">
        <div className="flex gap-2 overflow-x-auto pb-1">
          {timeline.phases.map((phase, i) => (
            <PhaseColumn
              key={i}
              label={phase.label}
              monthRange={phase.month_range}
              taskIds={phase.task_ids}
              taskMap={taskMap}
              criticalIds={criticalIds}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
