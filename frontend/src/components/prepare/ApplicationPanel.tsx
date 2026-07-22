"use client";
/**
 * ApplicationPanel — Section 6: Application Information
 * Renders platform, deadlines (with day counters), and required documents.
 * All fields pre-computed by backend. No date arithmetic in React.
 */
import type { ApplicationInfo } from "@/lib/types";

interface Props {
  application: ApplicationInfo;
}

function DaysChip({ daysUntil, isPast }: { daysUntil: number | null; isPast: boolean }) {
  if (isPast)             return <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-100 text-slate-500">Geçti</span>;
  if (daysUntil === null) return <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-50 text-amber-600">Tarih bilinmiyor</span>;
  if (daysUntil <= 30)    return <span className="text-[10px] px-2 py-0.5 rounded-full bg-red-50 text-red-600 font-bold">{daysUntil} gün kaldı</span>;
  if (daysUntil <= 90)    return <span className="text-[10px] px-2 py-0.5 rounded-full bg-orange-50 text-orange-600 font-bold">{daysUntil} gün kaldı</span>;
  return <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-600">{daysUntil} gün kaldı</span>;
}

export function ApplicationPanel({ application }: Props) {
  const { platform, deadlines, rolling_admissions, required_documents } = application;

  return (
    <div className="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden">
      <div className="px-5 pt-4 pb-3 border-b border-slate-50">
        <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">Başvuru Bilgileri</p>
      </div>

      <div className="p-4 space-y-4">
        {/* Platform */}
        <div>
          <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-2">Başvuru Platformu</p>
          {platform.name ? (
            <div className="flex items-center gap-3">
              <div className="flex-1">
                <p className="text-sm font-bold text-slate-900">{platform.name}</p>
                {platform.is_inferred && (
                  <p className="text-[10px] text-amber-600 mt-0.5">⚠ Tahmini — doğrulamanız önerilir</p>
                )}
              </div>
              <div className="flex flex-col gap-1">
                {platform.primary_url && (
                  <a href={platform.primary_url} target="_blank" rel="noopener noreferrer"
                    className="text-[11px] font-semibold text-brand-600 hover:text-brand-800">
                    Platforma git →
                  </a>
                )}
                {platform.direct_application_url && (
                  <a href={platform.direct_application_url} target="_blank" rel="noopener noreferrer"
                    className="text-[11px] font-semibold text-emerald-600 hover:text-emerald-800">
                    Doğrudan başvur →
                  </a>
                )}
              </div>
            </div>
          ) : (
            <p className="text-sm text-slate-400 italic">Başvuru platformu bilinmiyor</p>
          )}
        </div>

        {/* Deadlines */}
        <div>
          <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-2">Son Başvuru Tarihleri</p>
          {rolling_admissions && (
            <div className="flex items-center gap-2 mb-2">
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-teal-50 text-teal-700 font-bold">Sürekli Başvuru</span>
              <span className="text-[10px] text-slate-500">Sabit son tarih yok</span>
            </div>
          )}
          {deadlines.length === 0 && !rolling_admissions && (
            <div className="flex items-center gap-2 py-2 px-3 bg-amber-50 border border-amber-200 rounded-xl">
              <span className="text-amber-600">⚠</span>
              <p className="text-[12px] text-amber-700">Son başvuru tarihi henüz doğrulanmamış</p>
            </div>
          )}
          {deadlines.map((d, i) => (
            <div key={i} className="flex items-center justify-between py-2 border-b border-slate-50 last:border-0">
              <div>
                <p className="text-sm font-semibold text-slate-800">{d.label}</p>
                <p className="text-[10px] text-slate-400 capitalize">{d.round} · {d.intake}</p>
              </div>
              <DaysChip daysUntil={d.days_until} isPast={d.is_past} />
            </div>
          ))}
        </div>

        {/* Required documents */}
        {required_documents.length > 0 && (
          <div>
            <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-2">Gerekli Belgeler</p>
            <div className="space-y-1.5">
              {required_documents.map(doc => (
                <div key={doc.doc_id} className="flex items-center gap-2">
                  <span className="text-slate-300 text-xs">◻</span>
                  <span className="text-[12px] text-slate-700">{doc.label}</span>
                  {doc.is_inferred && (
                    <span className="text-[10px] text-amber-500 ml-auto">tahmini</span>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
