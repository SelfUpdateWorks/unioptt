"use client";
/**
 * CoachPanel — Section 8: AI Coach Recommendations
 *
 * Renders:
 *  • Warnings (error / warning / info) with optional CTA
 *  • Data quality confidence badge + reasons
 *  • Per-section source provenance accordion
 *
 * No logic — everything comes from PrepareResponse.warnings + data_quality.
 */
import { useState } from "react";
import type { PrepareWarning, DataQuality } from "@/lib/types";

// ── Warning severity config ───────────────────────────────────────────────────
const SEV_CFG = {
  error:   { bg: "bg-red-50",   border: "border-red-200",   text: "text-red-700",   icon: "🚨" },
  warning: { bg: "bg-amber-50", border: "border-amber-200", text: "text-amber-700", icon: "⚠️" },
  info:    { bg: "bg-blue-50",  border: "border-blue-200",  text: "text-blue-700",  icon: "ℹ️" },
};

// ── Confidence config ─────────────────────────────────────────────────────────
const CONF_CFG = {
  high:   { bg: "bg-emerald-50", text: "text-emerald-700", border: "border-emerald-200", label: "Yüksek Güven" },
  medium: { bg: "bg-amber-50",   text: "text-amber-700",   border: "border-amber-200",   label: "Orta Güven"   },
  low:    { bg: "bg-red-50",     text: "text-red-700",     border: "border-red-200",     label: "Düşük Güven"  },
};

const SOURCE_LABELS: Record<string, { label: string; color: string }> = {
  official:       { label: "Resmi",        color: "text-emerald-600" },
  inferred:       { label: "Çıkarım",      color: "text-blue-600"    },
  country_default:{ label: "Ülke geneli",  color: "text-amber-600"   },
  unknown:        { label: "Bilinmiyor",   color: "text-slate-400"   },
};

const SECTION_LABELS: Record<string, string> = {
  language:              "Dil şartı",
  academic:              "Akademik",
  portfolio:             "Portfolyo",
  financial:             "Finansal",
  required_documents:    "Belgeler",
  application_platform:  "Platform",
  application_deadlines: "Son tarih",
};

// ── Warning card ──────────────────────────────────────────────────────────────
function WarningCard({ w }: { w: PrepareWarning }) {
  const s = SEV_CFG[w.severity] ?? SEV_CFG.info;
  return (
    <div className={`rounded-xl border p-3 ${s.bg} ${s.border}`}>
      <div className="flex items-start gap-2">
        <span className="text-base shrink-0 leading-snug">{s.icon}</span>
        <div className="flex-1 min-w-0">
          <p className={`text-[12px] leading-relaxed ${s.text}`}>{w.message}</p>
          {w.action_label && w.action_url && (
            <a
              href={w.action_url}
              target="_blank"
              rel="noopener noreferrer"
              className={`inline-block mt-1.5 text-[11px] font-semibold underline ${s.text}`}
            >
              {w.action_label} →
            </a>
          )}
        </div>
      </div>
    </div>
  );
}

// ── Main ──────────────────────────────────────────────────────────────────────
interface Props {
  warnings:    PrepareWarning[];
  dataQuality: DataQuality;
}

export function CoachPanel({ warnings, dataQuality }: Props) {
  const [showSections, setShowSections] = useState(false);
  const conf = CONF_CFG[dataQuality.confidence] ?? CONF_CFG.low;

  return (
    <div className="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden">
      <div className="px-5 pt-4 pb-3 border-b border-slate-50 flex items-center justify-between">
        <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
          Hazırlık Koçu
        </p>
        {/* Confidence badge */}
        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${conf.bg} ${conf.text} ${conf.border}`}>
          {conf.label}
        </span>
      </div>

      <div className="p-4 space-y-3">
        {/* Warnings */}
        {warnings.length > 0 && (
          <div className="space-y-2">
            {warnings.map((w, i) => <WarningCard key={i} w={w} />)}
          </div>
        )}

        {/* Confidence reasons */}
        {dataQuality.confidence_reasons.length > 0 && (
          <div className={`rounded-xl border p-3 ${conf.border} ${conf.bg}`}>
            <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-1.5">
              Güven düşürücü faktörler
            </p>
            <ul className="space-y-1">
              {dataQuality.confidence_reasons.map((r, i) => (
                <li key={i} className={`text-[11px] leading-relaxed flex gap-1.5 ${conf.text}`}>
                  <span className="shrink-0 mt-0.5">·</span>
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Section provenance accordion */}
        <button
          onClick={() => setShowSections(v => !v)}
          className="flex items-center gap-1 text-[11px] text-slate-400 hover:text-slate-600"
        >
          {showSections ? "▲" : "▼"} Veri kaynakları {showSections ? "gizle" : "göster"}
        </button>

        {showSections && (
          <div className="rounded-xl border border-slate-100 overflow-hidden divide-y divide-slate-50">
            {Object.entries(dataQuality.sections).map(([key, sec]) => {
              const src = SOURCE_LABELS[sec.source] ?? { label: sec.source, color: "text-slate-400" };
              return (
                <div key={key} className="flex items-center gap-3 px-3 py-2">
                  <span className="text-[11px] text-slate-600 flex-1">
                    {SECTION_LABELS[key] ?? key}
                  </span>
                  <span className={`text-[10px] font-semibold ${src.color}`}>{src.label}</span>
                  {sec.last_verified && (
                    <span className="text-[10px] text-slate-300">{sec.last_verified}</span>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
