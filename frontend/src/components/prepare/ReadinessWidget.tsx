"use client";
/**
 * ReadinessWidget — Section 2: Overall Preparation Progress
 *
 * Renders:
 *  • SVG arc ring showing overall_readiness (0–100) in the readiness color
 *  • Band label + color badge
 *  • Completed percentage: 6-dot category strip
 *  • Recommended next action CTA
 *  • Estimated months to ready
 *
 * Consumes PrepareResponse.readiness. No computation — renders what backend sends.
 */
import type { ReadinessSummary, PrepareTask } from "@/lib/types";

// ── Color map (semantic token → Tailwind classes + hex for SVG) ───────────────
const COLOR: Record<string, { hex: string; bg: string; text: string; border: string }> = {
  green:  { hex: "#10b981", bg: "bg-emerald-50",  text: "text-emerald-700",  border: "border-emerald-200" },
  teal:   { hex: "#14b8a6", bg: "bg-teal-50",     text: "text-teal-700",     border: "border-teal-200"    },
  amber:  { hex: "#f59e0b", bg: "bg-amber-50",    text: "text-amber-700",    border: "border-amber-200"   },
  orange: { hex: "#f97316", bg: "bg-orange-50",   text: "text-orange-700",   border: "border-orange-200"  },
  red:    { hex: "#ef4444", bg: "bg-red-50",       text: "text-red-700",     border: "border-red-200"     },
};

const CAT_ICONS: Record<string, string> = {
  language: "🌐", academic: "🎓", portfolio: "🎨",
  financial: "💰", documents: "📄", application: "📋",
};
const ALL_CATS = ["language", "academic", "portfolio", "financial", "documents", "application"];

// ── SVG arc ring ──────────────────────────────────────────────────────────────
function ReadinessRing({
  value, colorHex,
}: {
  value: number;
  colorHex: string;
}) {
  const R    = 52;
  const CIRC = 2 * Math.PI * R;
  const offset = CIRC * (1 - Math.min(100, Math.max(0, value)) / 100);

  return (
    <svg width="128" height="128" viewBox="0 0 128 128" className="shrink-0">
      {/* Track */}
      <circle cx="64" cy="64" r={R} fill="none" stroke="#f1f5f9" strokeWidth="12" />
      {/* Progress arc */}
      <circle
        cx="64" cy="64" r={R}
        fill="none"
        stroke={colorHex}
        strokeWidth="12"
        strokeDasharray={CIRC}
        strokeDashoffset={offset}
        strokeLinecap="round"
        transform="rotate(-90 64 64)"
        style={{ transition: "stroke-dashoffset 0.6s ease" }}
      />
    </svg>
  );
}

// ── Props ─────────────────────────────────────────────────────────────────────
interface Props {
  readiness:   ReadinessSummary;
  tasks:       PrepareTask[];
}

export function ReadinessWidget({ readiness, tasks }: Props) {
  const c = COLOR[readiness.color] ?? COLOR.orange;

  // Which categories have at least one pending task (incomplete)
  const incompleteCats = new Set(tasks.map(t => t.category));

  const action = readiness.recommended_next_action;

  return (
    <div className="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden">
      {/* Header */}
      <div className="px-5 pt-5 pb-3 border-b border-slate-50">
        <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
          Hazırlık Puanı
        </p>
      </div>

      {/* Ring + score */}
      <div className="px-5 py-4 flex items-center gap-5">
        <div className="relative shrink-0">
          <ReadinessRing value={readiness.overall_readiness} colorHex={c.hex} />
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-2xl font-black text-slate-900 tabular-nums leading-none">
              {readiness.overall_readiness}
            </span>
            <span className="text-[9px] text-slate-400 mt-0.5">/ 100</span>
          </div>
        </div>

        <div className="flex-1 min-w-0 space-y-2.5">
          {/* Band label */}
          <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-bold border ${c.bg} ${c.text} ${c.border}`}>
            {readiness.label}
          </span>

          {/* Category completion strip */}
          <div>
            <p className="text-[10px] text-slate-400 mb-1.5">
              {readiness.completed_percentage}% kategori tamamlandı
            </p>
            <div className="flex gap-1.5 flex-wrap">
              {ALL_CATS.map(cat => {
                const done = !incompleteCats.has(cat);
                return (
                  <span
                    key={cat}
                    title={cat}
                    className={`text-base leading-none ${done ? "opacity-100" : "opacity-25"}`}
                  >
                    {CAT_ICONS[cat]}
                  </span>
                );
              })}
            </div>
          </div>

          {/* Time to ready */}
          {readiness.estimated_ready_in_months !== null && (
            <p className="text-[11px] text-slate-500">
              Tahmini hazır:&nbsp;
              <span className="font-bold text-slate-700">
                {readiness.estimated_ready_in_months === 0
                  ? "Şu an hazır"
                  : `${readiness.estimated_ready_in_months} ay`}
              </span>
            </p>
          )}
          {readiness.estimated_ready_in_months === null && (
            <p className="text-[11px] text-amber-600">
              ⚠ Başvuru tarihi bilinmeden takvim hesaplanamıyor
            </p>
          )}
        </div>
      </div>

      {/* Recommended next action */}
      {action && (
        <div className={`mx-4 mb-4 px-4 py-3 rounded-xl border ${c.border} ${c.bg}`}>
          <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-1">
            Önerilen İlk Adım
          </p>
          <p className={`text-sm font-bold ${c.text}`}>{action.title}</p>
          <div className="flex items-center gap-2 mt-1 flex-wrap">
            <span className="text-[10px] text-slate-500">
              {CAT_ICONS[action.category]} {action.category}
            </span>
            {action.estimated_duration_months > 0 && (
              <span className="text-[10px] text-slate-400">
                · {action.estimated_duration_months} ay
              </span>
            )}
            {action.cta_url && action.cta_label && (
              <a
                href={action.cta_url}
                target="_blank"
                rel="noopener noreferrer"
                className="ml-auto text-[11px] font-semibold text-brand-600 hover:text-brand-800"
              >
                {action.cta_label} →
              </a>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
