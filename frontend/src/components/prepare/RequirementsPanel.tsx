"use client";
/**
 * RequirementsPanel — Sections 4 & 5: Missing + Completed Requirements
 *
 * Two stacked cards — one for what's missing, one for what's done.
 * All data is pre-computed by the backend; this component only renders.
 */
import type { CompletedRequirement, MissingRequirement } from "@/lib/types";

// ── Severity config ───────────────────────────────────────────────────────────
const SEV_CFG: Record<string, { bg: string; text: string; border: string; dot: string; label: string }> = {
  critical: { bg: "bg-red-50",    text: "text-red-700",    border: "border-red-200",    dot: "bg-red-500",    label: "Kritik"  },
  high:     { bg: "bg-orange-50", text: "text-orange-700", border: "border-orange-200", dot: "bg-orange-500", label: "Yüksek"  },
  medium:   { bg: "bg-amber-50",  text: "text-amber-700",  border: "border-amber-200",  dot: "bg-amber-400",  label: "Orta"    },
  low:      { bg: "bg-slate-50",  text: "text-slate-600",  border: "border-slate-200",  dot: "bg-slate-300",  label: "Düşük"   },
};

// ── Missing requirements ──────────────────────────────────────────────────────

function MissingRow({ req }: { req: MissingRequirement }) {
  const s = SEV_CFG[req.severity] ?? SEV_CFG.low;

  return (
    <div className={`rounded-xl border p-3 ${s.border} ${s.bg}`}>
      <div className="flex items-start gap-3">
        <span className="text-xl shrink-0 leading-none mt-0.5">{req.icon}</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-1.5 flex-wrap mb-0.5">
            <p className="text-sm font-bold text-slate-900">{req.label}</p>
            <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded-full ${s.text} ${s.bg}`}>
              {s.label}
            </span>
            {req.is_blocking && (
              <span className="text-[10px] text-red-500 font-semibold">🔒 Engel</span>
            )}
          </div>
          <p className="text-[12px] text-slate-600 leading-relaxed">{req.detail}</p>
        </div>
      </div>
    </div>
  );
}

// ── Completed requirements ────────────────────────────────────────────────────

function CompletedRow({ req }: { req: CompletedRequirement }) {
  return (
    <div className="flex items-start gap-3 py-2 border-b border-slate-50 last:border-0">
      <span className="text-xl shrink-0 leading-none mt-0.5">{req.icon}</span>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-1.5">
          <p className="text-sm font-semibold text-slate-700">{req.label}</p>
          <span className="text-emerald-500 text-xs">✓</span>
        </div>
        {req.detail && (
          <p className="text-[11px] text-slate-500 mt-0.5">{req.detail}</p>
        )}
      </div>
    </div>
  );
}

// ── Main ──────────────────────────────────────────────────────────────────────

interface Props {
  missing:   MissingRequirement[];
  completed: CompletedRequirement[];
}

export function RequirementsPanel({ missing, completed }: Props) {
  return (
    <div className="space-y-3">
      {/* Missing */}
      {missing.length > 0 && (
        <div className="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden">
          <div className="px-5 pt-4 pb-3 border-b border-slate-50">
            <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
              Eksik Gereksinimler
            </p>
            <p className="text-xs text-slate-500 mt-0.5">
              {missing.filter(r => r.is_blocking).length} engelleyici · {missing.length} toplam
            </p>
          </div>
          <div className="p-4 space-y-2">
            {missing.map(req => (
              <MissingRow key={req.category} req={req} />
            ))}
          </div>
        </div>
      )}

      {/* Completed */}
      {completed.length > 0 && (
        <div className="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden">
          <div className="px-5 pt-4 pb-3 border-b border-slate-50">
            <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
              Tamamlanan Gereksinimler
            </p>
            <p className="text-xs text-slate-500 mt-0.5">{completed.length} kategori karşılandı</p>
          </div>
          <div className="px-4 pt-2 pb-3">
            {completed.map(req => (
              <CompletedRow key={req.category} req={req} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
