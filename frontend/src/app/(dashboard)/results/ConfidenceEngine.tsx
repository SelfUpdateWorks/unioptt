"use client";
import { useState } from "react";
import type { ProgramMatchResult, StudentVectorInput } from "@/lib/types";

// ─── Types ────────────────────────────────────────────────────────────────────

export type ConfidenceLevel = "high" | "medium" | "low";

/** A single evidence item that supports or reduces confidence */
export interface ConfidenceSignal {
  met:   boolean;
  kind:  "positive" | "negative" | "conflict";
  label: string;
}

export interface ConfidenceResult {
  level:   ConfidenceLevel;
  /** 0–80 internal score — never display this directly */
  score:   number;
  label:   string;    // "Yüksek Güven" | "Orta Güven" | "Düşük Güven"
  summary: string;    // single-line human reason
  signals: ConfidenceSignal[];
}

// ─── Assessment detection ─────────────────────────────────────────────────────
//
// The backend sets every psychometric score to 50 when a battery has not
// been taken.  If ALL scores in a battery equal 50 → unassessed.

const RIASEC_KEYS = [
  "realistic", "investigative", "artistic",
  "social",    "enterprising",  "conventional",
] as const satisfies ReadonlyArray<keyof StudentVectorInput>;

const BIG5_KEYS = [
  "openness", "conscientiousness", "extraversion",
  "agreeableness", "emotional_stability",
] as const satisfies ReadonlyArray<keyof StudentVectorInput>;

const MPQ_KEYS = [
  "flexibility", "cultural_empathy", "social_initiative",
  "open_mindedness", "emotional_stability_mpq", "transition_safety",
] as const satisfies ReadonlyArray<keyof StudentVectorInput>;

function isAssessed(
  keys: ReadonlyArray<keyof StudentVectorInput>,
  v:    StudentVectorInput,
): boolean {
  return !keys.every(k => (v[k] as number) === 50);
}

function hasEnglishDeclared(v: StudentVectorInput): boolean {
  return v.languages.some(
    l => l.language_code.toLowerCase() === "en" && !!l.cefr_level,
  );
}

function isEnglishMedium(r: ProgramMatchResult): boolean {
  return /^en(glish)?$/i.test(r.language_of_instruction ?? "");
}

// ─── Scoring weights ──────────────────────────────────────────────────────────
//
//  Assessment completeness  →  max 30 pts
//  Profile completeness     →  max 30 pts
//  Program metadata quality →  max 20 pts
//                          ──────────────
//                  Maximum    80 pts   (before conflict penalties)
//
//  Thresholds:
//    High   ≥ 62   (≈ assessments done + reasonable profile + program data)
//    Medium  32–61  (some gaps — typically missing batteries or profile fields)
//    Low    <  32   (critical data absent — results rely on defaults)

// ─── Core engine ──────────────────────────────────────────────────────────────

export function computeConfidence(
  result: ProgramMatchResult,
  vector: StudentVectorInput | undefined,
): ConfidenceResult {

  // IMPORTANT: match_score is never read here.
  // Confidence measures certainty of the recommendation.
  // Match score measures compatibility. They are separate concepts.

  const signals: ConfidenceSignal[] = [];
  let score = 0;

  // ── No profile at all ────────────────────────────────────────────────────
  if (!vector) {
    signals.push({
      met: false, kind: "negative",
      label: "Profil verisi mevcut değil — eşleştirme varsayılan değerlere dayanıyor",
    });
    if (result.gross_tuition_usd > 0) {
      score += 8;
      signals.push({ met: true, kind: "positive", label: "Program maliyet verisi eksiksiz" });
    } else {
      signals.push({ met: false, kind: "negative", label: "Program maliyet verisi eksik" });
    }
    if (result.monthly_living_cost_usd > 0) {
      score += 6;
      signals.push({ met: true, kind: "positive", label: "Yaşam maliyeti verisi mevcut" });
    } else {
      signals.push({ met: false, kind: "negative", label: "Yaşam maliyeti verisi bulunamadı" });
    }
    if (result.language_of_instruction) {
      score += 6;
      signals.push({ met: true, kind: "positive", label: "Öğretim dili belirlendi" });
    } else {
      signals.push({ met: false, kind: "negative", label: "Öğretim dili belirtilmemiş" });
    }
    return finalize(score, signals);
  }

  const v = vector;

  // ── 1. Assessment completeness (max 30 pts) ──────────────────────────────

  if (isAssessed(RIASEC_KEYS, v)) {
    score += 10;
    signals.push({ met: true, kind: "positive", label: "RIASEC mesleki ilgi profili değerlendirildi" });
  } else {
    signals.push({ met: false, kind: "negative", label: "RIASEC değerlendirmesi henüz yapılmamış" });
  }

  if (isAssessed(BIG5_KEYS, v)) {
    score += 10;
    signals.push({ met: true, kind: "positive", label: "Big Five kişilik profili değerlendirildi" });
  } else {
    signals.push({ met: false, kind: "negative", label: "Big Five kişilik değerlendirmesi eksik" });
  }

  if (isAssessed(MPQ_KEYS, v)) {
    score += 10;
    signals.push({ met: true, kind: "positive", label: "MPQ-40 kültürel uyum profili değerlendirildi" });
  } else {
    signals.push({ met: false, kind: "negative", label: "MPQ-40 kültürel uyum değerlendirmesi eksik" });
  }

  // ── 2. Profile completeness (max 30 pts) ─────────────────────────────────

  if (v.gpa_unweighted > 0) {
    score += 8;
    signals.push({ met: true, kind: "positive", label: "Not ortalaması (GPA) mevcut" });
  } else {
    signals.push({ met: false, kind: "negative", label: "GPA girilmemiş — akademik uyum hesaplanamıyor" });
  }

  if (v.max_annual_budget_usd > 0) {
    score += 7;
    signals.push({ met: true, kind: "positive", label: "Yıllık bütçe bilgisi girildi" });
  } else {
    signals.push({ met: false, kind: "negative", label: "Bütçe belirtilmemiş — finansal uyum sınırlı" });
  }

  if (v.languages.length > 0 && v.languages[0].cefr_level) {
    score += 8;
    signals.push({ met: true, kind: "positive", label: "Dil yeterliliği (CEFR) belirlendi" });
  } else {
    signals.push({ met: false, kind: "negative", label: "Dil bilgisi belirtilmemiş" });
  }

  if (v.curriculum_type) {
    score += 4;
    signals.push({ met: true, kind: "positive", label: "Müfredat türü kayıtlı" });
  } else {
    signals.push({ met: false, kind: "negative", label: "Müfredat türü belirsiz" });
  }

  if ((v.prior_applications?.length ?? 0) > 0) {
    score += 3;
    signals.push({ met: true, kind: "positive", label: "Başvuru geçmişi mevcut — ek bağlam sağlandı" });
  }

  // ── 3. Program metadata quality (max 20 pts) ─────────────────────────────

  if (result.gross_tuition_usd > 0) {
    score += 8;
    signals.push({ met: true, kind: "positive", label: "Program maliyet verisi eksiksiz" });
  } else {
    signals.push({ met: false, kind: "negative", label: "Program maliyet verisi eksik" });
  }

  if (result.monthly_living_cost_usd > 0) {
    score += 6;
    signals.push({ met: true, kind: "positive", label: "Yaşam maliyeti verisi mevcut" });
  } else {
    signals.push({ met: false, kind: "negative", label: "Yaşam maliyeti verisi bulunamadı" });
  }

  if (result.language_of_instruction) {
    score += 6;
    signals.push({ met: true, kind: "positive", label: "Öğretim dili belirlendi" });
  } else {
    signals.push({ met: false, kind: "negative", label: "Öğretim dili belirtilmemiş" });
  }

  // ── 4. Conflict signals — penalty deductions ──────────────────────────────
  //
  //  These fire when two data points contradict each other, indicating that
  //  the matching engine had to make an assumption to bridge the gap.

  if (
    v.scholarship_need_level === "ESSENTIAL" &&
    result.scholarships_awarded.length === 0
  ) {
    score -= 5;
    signals.push({
      met: false, kind: "conflict",
      label: "Burs ihtiyacı 'zorunlu' ancak bu program için burs tespit edilmedi",
    });
  }

  if (isEnglishMedium(result) && !hasEnglishDeclared(v)) {
    score -= 8;
    signals.push({
      met: false, kind: "conflict",
      label: "Program İngilizce eğitim sunuyor ancak İngilizce dil verisi profilde eksik",
    });
  }

  if (result.requires_portfolio && !v.talents?.some(t => t.portfolio_url)) {
    score -= 3;
    signals.push({
      met: false, kind: "conflict",
      label: "Portfolyo gerektiriyor ancak portfolyo bilgisi profilde yer almıyor",
    });
  }

  score = Math.max(0, score);
  return finalize(score, signals);
}

// ─── Build result object ──────────────────────────────────────────────────────

function finalize(score: number, signals: ConfidenceSignal[]): ConfidenceResult {
  const level: ConfidenceLevel =
    score >= 62 ? "high" :
    score >= 32 ? "medium" :
    "low";

  const metCount      = signals.filter(s => s.met).length;
  const missingCount  = signals.filter(s => !s.met && s.kind === "negative").length;
  const conflictCount = signals.filter(s => s.kind === "conflict").length;

  let label: string;
  let summary: string;

  switch (level) {
    case "high":
      label   = "Yüksek Güven";
      summary = `${metCount} güçlü sinyal — tahmin güvenilir`;
      break;
    case "medium":
      label   = "Orta Güven";
      summary = `${missingCount + conflictCount} eksik sinyal — profili tamamla, güven artar`;
      break;
    default:
      label   = "Düşük Güven";
      summary = `${missingCount} kritik eksik — sonuçlar varsayıma dayanıyor`;
  }

  // Render order: conflicts first, then unmet negatives, then met positives
  const sorted: ConfidenceSignal[] = [
    ...signals.filter(s => s.kind === "conflict"),
    ...signals.filter(s => !s.met && s.kind === "negative"),
    ...signals.filter(s => s.met),
  ];

  return { level, score, label, summary, signals: sorted };
}

// ─── Level appearance config ──────────────────────────────────────────────────

const LEVEL_CFG = {
  high: {
    badge:   "bg-emerald-50 border-emerald-200 text-emerald-700 hover:bg-emerald-100",
    dot:     "bg-emerald-500",
    dots:    3,
    heading: "text-emerald-700",
  },
  medium: {
    badge:   "bg-amber-50 border-amber-200 text-amber-700 hover:bg-amber-100",
    dot:     "bg-amber-400",
    dots:    2,
    heading: "text-amber-700",
  },
  low: {
    badge:   "bg-slate-100 border-slate-200 text-slate-500 hover:bg-slate-200",
    dot:     "bg-slate-400",
    dots:    1,
    heading: "text-slate-500",
  },
} as const;

// ─── ConfidenceBadge component ────────────────────────────────────────────────
//
//  Renders as a compact inline badge.
//  Clicking it expands a signal-by-signal breakdown.

export function ConfidenceBadge({
  result,
  vector,
}: {
  result: ProgramMatchResult;
  vector?: StudentVectorInput;
}) {
  const [open, setOpen] = useState(false);
  const conf = computeConfidence(result, vector);
  const cfg  = LEVEL_CFG[conf.level];

  return (
    <div>
      {/* ── Compact badge (always visible) ──────────────────────────── */}
      <button
        type="button"
        onClick={() => setOpen(o => !o)}
        className={`inline-flex items-center gap-2 px-2.5 py-1 rounded-full border text-xs font-semibold transition-colors ${cfg.badge}`}
        aria-expanded={open}
        aria-label={`${conf.label} — sinyal detaylarını göster`}
      >
        {/* Three-dot indicator */}
        <span className="flex gap-0.5">
          {[1, 2, 3].map(i => (
            <span
              key={i}
              className={`w-1.5 h-1.5 rounded-full transition-colors ${
                i <= cfg.dots ? cfg.dot : "bg-slate-200"
              }`}
            />
          ))}
        </span>
        <span>{conf.label}</span>
        <span className="opacity-50 text-[10px]">{open ? "▲" : "▼"}</span>
      </button>

      {/* ── Expanded signal panel ────────────────────────────────────── */}
      {open && (
        <div className="mt-2 rounded-xl border border-slate-100 bg-white shadow-sm overflow-hidden">
          {/* Panel header */}
          <div className="flex items-center justify-between px-3 pt-3 pb-2 border-b border-slate-100">
            <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
              Tavsiye Güven Sinyalleri
            </p>
            <span className={`text-xs font-semibold ${cfg.heading}`}>
              {conf.label}
            </span>
          </div>

          {/* Signal list */}
          <div className="px-3 py-2.5 space-y-1.5">
            {conf.signals.map((sig, i) => (
              <div key={i} className="flex items-start gap-2">
                <span
                  className={`text-xs font-bold shrink-0 mt-0.5 leading-none ${
                    sig.kind === "conflict"
                      ? "text-rose-500"
                      : sig.met
                      ? "text-emerald-500"
                      : "text-slate-300"
                  }`}
                >
                  {sig.kind === "conflict" ? "⚠" : sig.met ? "✓" : "✗"}
                </span>
                <span
                  className={`text-xs leading-snug ${
                    sig.kind === "conflict"
                      ? "text-rose-700"
                      : sig.met
                      ? "text-slate-700"
                      : "text-slate-400"
                  }`}
                >
                  {sig.label}
                </span>
              </div>
            ))}
          </div>

          {/* Summary footer */}
          <div className="px-3 py-2 bg-slate-50 border-t border-slate-100">
            <p className="text-[10px] text-slate-400 italic">{conf.summary}</p>
            <p className="text-[10px] text-slate-300 mt-0.5">
              * Güven = tavsiye kesinliği · Eşleşme skoru = profil uyumu · İkisi bağımsızdır
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
