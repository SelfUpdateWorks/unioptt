"use client";
/**
 * ScholarshipsPanel — Section 7: Scholarships
 * Auto-awarded (no action needed) vs apply-required (student must act).
 * task_id links to the corresponding task in ActionPlan when present.
 */
import type { ScholarshipSummary } from "@/lib/types";

interface Props {
  scholarships: ScholarshipSummary;
}

export function ScholarshipsPanel({ scholarships }: Props) {
  const { auto_awarded, apply_required } = scholarships;
  const totalCount = auto_awarded.length + apply_required.length;

  if (totalCount === 0) {
    return (
      <div className="bg-white border border-slate-100 rounded-2xl shadow-sm p-5">
        <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-3">Burslar</p>
        <p className="text-sm text-slate-400 italic">Bu program için burs bilgisi bulunamadı.</p>
      </div>
    );
  }

  return (
    <div className="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden">
      <div className="px-5 pt-4 pb-3 border-b border-slate-50 flex items-center justify-between">
        <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">Burslar</p>
        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700">
          {totalCount} fırsat
        </span>
      </div>

      <div className="p-4 space-y-4">
        {/* Auto-awarded */}
        {auto_awarded.length > 0 && (
          <div>
            <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-2">
              ✅ Otomatik Hak Kazanıldı
            </p>
            <div className="space-y-2">
              {auto_awarded.map((s, i) => (
                <div key={i} className="flex items-start gap-3 p-3 bg-emerald-50 border border-emerald-200 rounded-xl">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-bold text-emerald-800">{s.name}</p>
                    {s.amount_label && (
                      <p className="text-[11px] font-semibold text-emerald-600 mt-0.5">{s.amount_label}</p>
                    )}
                    {s.notes && (
                      <p className="text-[11px] text-emerald-700 mt-0.5">{s.notes}</p>
                    )}
                  </div>
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700 font-bold shrink-0">
                    Otomatik
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Apply-required */}
        {apply_required.length > 0 && (
          <div>
            <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-2">
              📋 Başvuru Gerektiren
            </p>
            <div className="space-y-2">
              {apply_required.map((s, i) => (
                <div key={i} className="flex items-start gap-3 p-3 bg-amber-50 border border-amber-200 rounded-xl">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-bold text-amber-800">{s.name}</p>
                    {s.amount_label && (
                      <p className="text-[11px] font-semibold text-amber-600 mt-0.5">{s.amount_label}</p>
                    )}
                    {s.notes && (
                      <p className="text-[11px] text-amber-700 mt-0.5">{s.notes}</p>
                    )}
                  </div>
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-100 text-amber-700 font-bold shrink-0 whitespace-nowrap">
                    Başvur
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
