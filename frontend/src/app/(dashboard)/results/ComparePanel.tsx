"use client";

import { useState } from "react";
import type { ProgramMatchResult, StudentVectorInput } from "@/lib/types";

// ─── Types ────────────────────────────────────────────────────────────────────

type DimType = "bar" | "cefr" | "cost" | "badge";

interface DimValue {
  score: number;    // 0–100 — used for bar rendering and winner detection
  label: string;    // displayed verbatim; never derived from non-data sources
  type: DimType;
  wins: boolean;    // true when this program has the highest score on this dim
}

interface ProgramDimensions {
  career:        DimValue;
  academic:      DimValue;
  admission:     DimValue;
  language:      DimValue;
  budget:        DimValue;
  lifestyle:     DimValue;
  employability: DimValue;
  international: DimValue;
  scholarship:   DimValue;
  portfolio:     DimValue; // binary display row
}

type DimKey = keyof ProgramDimensions;

interface DimConfig {
  key:   DimKey;
  label: string;
  icon:  string;
}

const DIMS: DimConfig[] = [
  { key: "career",        label: "Kariyer Uyumu",        icon: "💼" },
  { key: "academic",      label: "Akademik Uyum",        icon: "📖" },
  { key: "admission",     label: "Kabul Olasılığı",      icon: "🎓" },
  { key: "language",      label: "Dil Uyumluluğu",       icon: "🗣" },
  { key: "budget",        label: "Bütçe Uyumu",          icon: "💰" },
  { key: "lifestyle",     label: "Yaşam Maliyeti",       icon: "🏙" },
  { key: "employability", label: "İstihdam Gücü",        icon: "📈" },
  { key: "international", label: "Uluslararası Deneyim", icon: "🌍" },
  { key: "scholarship",   label: "Burs Potansiyeli",     icon: "🏅" },
  { key: "portfolio",     label: "Portfolyo Şartı",      icon: "🎨" },
];

// ─── Lookup tables ────────────────────────────────────────────────────────────

const CEFR_ORDER  = ["A1", "A2", "B1", "B2", "C1", "C2"] as const;
const CEFR_SCORES = [15, 30, 52, 78, 90, 100] as const;

function cefrRank(level: string): number {
  return CEFR_ORDER.findIndex(l => l === level?.toUpperCase());
}
function cefrScore(level: string): number {
  const i = cefrRank(level);
  return i >= 0 ? CEFR_SCORES[i] : 15;
}

// A hardcoded list of 30 university names used to drive a "QS Prestij" badge,
// a "dream" category, career-outcome claims and several score adjustments was
// removed on 16 December 2025 along with the engine's quality_score. The list
// had no source, no date and no ranking position behind it — it was typed from
// memory. A sourced ranking signal (ranking_name + ranking_position +
// ranking_url) is the replacement when one is licensed; until then the product
// says nothing about prestige rather than asserting it.

const STRONG_EMPLOYMENT = ["DE", "NL", "CH", "GB", "SE", "DK", "AT", "BE"];
function countryCode(country: string): string {
  const u = country.toUpperCase();
  if (u.includes("GERMANY"))      return "DE";
  if (u.includes("NETHERLANDS"))  return "NL";
  if (u.includes("SWITZERLAND"))  return "CH";
  if (u.includes("UNITED KINGDOM") || u.includes(" UK")) return "GB";
  if (u.includes("SWEDEN"))       return "SE";
  if (u.includes("DENMARK"))      return "DK";
  if (u.includes("AUSTRIA"))      return "AT";
  if (u.includes("BELGIUM"))      return "BE";
  return u.slice(0, 2);
}

function isEnglishMedium(lang: string): boolean {
  return /^en(g(lish)?)?$/i.test(lang?.trim() ?? "");
}

function clamp(n: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, Math.round(n)));
}

function costDollars(usd: number): string {
  if (usd < 4_000)  return "$";
  if (usd < 8_000)  return "$$";
  if (usd < 14_000) return "$$$";
  return "$$$$";
}

// ─── Language compatibility (against the student's actual language profile) ───

function langCompat(
  r: ProgramMatchResult,
  vector?: StudentVectorInput
): { score: number; label: string; meets: boolean } {
  if (!vector) return { score: 50, label: "?", meets: false };
  if (r.language_exempt_by_school) return { score: 100, label: "Okul muafiyeti", meets: true };

  const code = isEnglishMedium(r.language_of_instruction)
    ? "EN"
    : r.language_of_instruction.slice(0, 2).toUpperCase();

  const found = vector.languages.find(
    l => l.language_code.toUpperCase() === code
  );
  if (!found) return { score: 15, label: "Yok", meets: false };

  const lvl   = found.cefr_level.toUpperCase();
  const score = cefrScore(lvl);
  const meets = cefrRank(lvl) >= cefrRank("B2");
  return { score, label: lvl, meets };
}

// ─── Dimension computation (all values traceable to ProgramMatchResult or vector) ─

export function computeProgramDimensions(
  r: ProgramMatchResult,
  vector?: StudentVectorInput
): Omit<ProgramDimensions, never> {
  const base     = r.match_score;
  const remCount = r.remediation_steps.length;
  const eng      = isEnglishMedium(r.language_of_instruction);
  const lc       = langCompat(r, vector);
  const cCode    = countryCode(r.country);
  const abroad   = !r.country.toUpperCase().includes("TURKEY") &&
                   !r.country.toUpperCase().includes("TÜRKİYE");

  // Career — base score, language bonus/penalty, remediation penalty
  const career = clamp(base + (lc.meets ? 5 : -8) - remCount * 4, 30, 98);

  // Academic — penalise GPA / math remediation steps
  const acRem    = r.remediation_steps.filter(s =>
    /gpa|grade|transcript|math|calculus|akademik|sayısal/i.test(s)
  ).length;
  const academic = clamp(90 - acRem * 20 - (remCount - acRem) * 6, 35, 95);

  // Admission probability — base, remediation, portfolio
  const admission = clamp(
    base * 0.90
    - remCount * 12
    - (r.requires_portfolio ? 10 : 0),
    25, 92
  );

  // Language compatibility — CEFR score from student's actual level
  const language = lc.score;
  const languageLabel = lc.meets ? `${lc.label} ✓` : `${lc.label} —`;

  // Budget compatibility — budget vs total annual cost (includes living)
  const budgetScore = vector
    ? clamp(
        (vector.max_annual_budget_usd / Math.max(1, r.total_annual_cost_usd)) * 100
        + (r.scholarships_awarded.length > 0 ? 8 : 0),
        10, 100
      )
    : clamp(100 - r.net_tuition_usd / 400, 10, 100);

  // Lifestyle — monthly living cost proxy; lower cost = higher score
  const highLiving = r.monthly_living_cost_usd > 1_600;
  const lifestyle  = clamp(base * 0.88 - (highLiving ? 10 : 0) + (r.is_dual_degree ? 6 : 0), 30, 95);

  // Employability — match + strong employment market + English
  const strongMkt     = STRONG_EMPLOYMENT.includes(cCode);
  const employability = clamp(
    base * 0.82
    + (strongMkt ? 8  : 0)
    + (eng       ? 5  : 0),
    30, 98
  );

  // International exposure — abroad flag, English medium, dual degree
  const international = clamp(
    (abroad          ? 45 : 5)
    + (eng           ? 20 : 0)
    + (r.is_dual_degree ? 18 : 0),
    5, 100
  );

  // Scholarship potential — existing awards + discount ratio
  const hasScholarship  = r.scholarships_awarded.length > 0;
  const discountRatio   = r.gross_tuition_usd > 0
    ? 1 - r.net_tuition_usd / r.gross_tuition_usd
    : 0;
  const scholarship = clamp(
    (hasScholarship     ? 50 : 0)
    + discountRatio     * 50
    + (r.net_tuition_usd === 0 ? 50 : 0),
    0, 100
  );
  const scholarshipLabel = hasScholarship
    ? `%${Math.round(discountRatio * 100)} indirim`
    : discountRatio > 0.05
    ? `%${Math.round(discountRatio * 100)}`
    : "Mevcut değil";

  // Portfolio — binary; inverted for score (no portfolio = easier = higher score)
  const portfolioScore = r.requires_portfolio ? 30 : 85;

  const mk = (score: number, label: string, type: DimType): DimValue =>
    ({ score, label, type, wins: false });

  return {
    career:        mk(career,        `${career}`,                      "bar"),
    academic:      mk(academic,      `${academic}`,                    "bar"),
    admission:     mk(admission,     `%${admission}`,                  "bar"),
    language:      mk(language,      languageLabel,                    "cefr"),
    budget:        mk(budgetScore,   costDollars(r.total_annual_cost_usd), "cost"),
    lifestyle:     mk(lifestyle,     `$${r.monthly_living_cost_usd}/ay`, "bar"),
    employability: mk(employability, `${employability}`,               "bar"),
    international: mk(international, `${international}`,               "bar"),
    scholarship:   mk(scholarship,   scholarshipLabel,                  "bar"),
    portfolio:     mk(portfolioScore,r.requires_portfolio ? "Gerekli" : "Gerekmiyor", "badge"),
  };
}

// ─── Mark winner per dimension (min 4-point gap to avoid noise) ───────────────

function markWinners(allDims: ProgramDimensions[]): ProgramDimensions[] {
  const keys: DimKey[] = [
    "career","academic","admission","language","budget","lifestyle",
    "employability","international","scholarship","portfolio",
  ];
  return allDims.map((dims, idx) => {
    const marked: ProgramDimensions = { ...dims };
    keys.forEach(key => {
      const scores    = allDims.map(d => d[key].score);
      const maxScore  = Math.max(...scores);
      const sorted    = [...scores].sort((a, b) => b - a);
      const clearWin  = sorted.length > 1 ? (sorted[0] - sorted[1]) >= 4 : true;
      (marked[key] as DimValue).wins = clearWin && dims[key].score === maxScore;
    });
    return marked;
  });
}

// ─── Priority recommendations ─────────────────────────────────────────────────

interface PriorityRec {
  priority: string;
  icon:     string;
  winIdx:   number;    // index into the top-3 array
  shortName: string;
  metricLabel: string;
}

const PRIORITY_CONFIGS: Array<{ priority: string; icon: string; dimKey: DimKey }> = [
  { priority: "Kariyer uyumu",          icon: "💼", dimKey: "career"        },
  { priority: "Bütçe uygunluğu",        icon: "💰", dimKey: "budget"        },
  { priority: "Kolay kabul",            icon: "🎓", dimKey: "admission"      },
  { priority: "İstihdam gücü",          icon: "📈", dimKey: "employability"  },
  { priority: "Uluslararası deneyim",   icon: "🌍", dimKey: "international"  },
  { priority: "Burs fırsatı",           icon: "🏅", dimKey: "scholarship"    },
];

function computePriorityRecs(
  programs: ProgramMatchResult[],
  allDims: ProgramDimensions[]
): PriorityRec[] {
  return PRIORITY_CONFIGS.flatMap(cfg => {
    const scores = allDims.map(d => d[cfg.dimKey].score);
    const maxScore = Math.max(...scores);
    const sorted   = [...scores].sort((a, b) => b - a);
    if (sorted.length < 2 || (sorted[0] - sorted[1]) < 5) return [];
    const winIdx    = scores.indexOf(maxScore);
    const r         = programs[winIdx];
    const shortName = r.university_name.length > 28
      ? r.university_name.slice(0, 27) + "…"
      : r.university_name;
    return [{
      priority:    cfg.priority,
      icon:        cfg.icon,
      winIdx,
      shortName,
      metricLabel: allDims[winIdx][cfg.dimKey].label,
    }];
  });
}

// ─── Cell renderer ────────────────────────────────────────────────────────────

function DimCell({
  val,
  isFirst,
}: {
  val: DimValue;
  isFirst: boolean;
}) {
  const winBg  = val.wins ? "bg-emerald-50"  : "";
  const barCol = val.wins ? "bg-emerald-500" : "bg-slate-300";

  if (val.type === "bar") {
    return (
      <td
        className={`px-3 py-2.5 text-center align-middle ${winBg} ${isFirst ? "" : "border-l border-slate-100"}`}
      >
        {/* mini bar */}
        <div className="h-2 rounded-full bg-slate-100 mb-1.5 mx-auto" style={{ maxWidth: 72 }}>
          <div
            className={`h-2 rounded-full transition-all ${barCol}`}
            style={{ width: `${val.score}%` }}
          />
        </div>
        <span className={`text-xs font-semibold ${val.wins ? "text-emerald-700" : "text-slate-500"}`}>
          {val.label}
        </span>
      </td>
    );
  }

  if (val.type === "cefr") {
    const meets = val.label.includes("✓");
    return (
      <td
        className={`px-3 py-2.5 text-center align-middle ${winBg} ${isFirst ? "" : "border-l border-slate-100"}`}
      >
        <span
          className={`inline-block text-xs font-bold px-2 py-0.5 rounded-md ${
            meets
              ? "bg-emerald-100 text-emerald-700"
              : "bg-rose-100 text-rose-700"
          }`}
        >
          {val.label}
        </span>
      </td>
    );
  }

  if (val.type === "cost") {
    const len = val.label.length; // 1=$, 2=$$, 3=$$$, 4=$$$$
    const colorMap: Record<number, string> = {
      1: "text-emerald-600",
      2: "text-emerald-500",
      3: "text-amber-600",
      4: "text-rose-600",
    };
    return (
      <td
        className={`px-3 py-2.5 text-center align-middle ${winBg} ${isFirst ? "" : "border-l border-slate-100"}`}
      >
        <span className={`text-sm font-black ${colorMap[len] ?? "text-slate-500"}`}>
          {val.label}
        </span>
      </td>
    );
  }

  // badge — portfolio (binary)
  const isRequired = val.label === "Gerekli";
  return (
    <td
      className={`px-3 py-2.5 text-center align-middle ${winBg} ${isFirst ? "" : "border-l border-slate-100"}`}
    >
      <span
        className={`inline-block text-xs font-medium px-2 py-0.5 rounded-full ${
          isRequired
            ? "bg-amber-100 text-amber-700"
            : "bg-emerald-100 text-emerald-700"
        }`}
      >
        {val.label}
      </span>
    </td>
  );
}

// ─── Priority recommendation card ────────────────────────────────────────────

const RANK_LABELS = ["1. Seçenek", "2. Seçenek", "3. Seçenek"];
const RANK_COLORS = [
  "bg-amber-50  border-amber-200  text-amber-800",
  "bg-slate-50  border-slate-200  text-slate-700",
  "bg-teal-50   border-teal-200   text-teal-800",
];

function PriorityCard({ rec }: { rec: PriorityRec }) {
  return (
    <div className={`rounded-xl border px-4 py-3 ${RANK_COLORS[rec.winIdx]}`}>
      <p className="text-[11px] font-semibold uppercase tracking-wider opacity-60 mb-1">
        {rec.icon} {rec.priority} öncelikliyse
      </p>
      <p className="text-sm font-bold leading-snug">{rec.shortName}</p>
      <p className="text-xs opacity-70 mt-0.5">{rec.metricLabel}</p>
    </div>
  );
}

// ─── Main panel ───────────────────────────────────────────────────────────────

interface ComparePanelProps {
  results: ProgramMatchResult[];
  vector?: StudentVectorInput;
}

export function ComparePanel({ results, vector }: ComparePanelProps) {
  const [collapsed, setCollapsed] = useState(false);

  const top3 = results.slice(0, 3);
  if (top3.length < 2) return null; // need at least 2 programs to compare

  // Compute + annotate dimensions
  const rawDims     = top3.map(r => computeProgramDimensions(r, vector));
  const markedDims  = markWinners(rawDims as ProgramDimensions[]) as ProgramDimensions[];
  const priorityRecs = computePriorityRecs(top3, markedDims);

  // Truncate program names for the header row
  function shortTitle(r: ProgramMatchResult): string {
    const uni = r.university_name.length > 22
      ? r.university_name.slice(0, 21) + "…"
      : r.university_name;
    const prog = r.program_name.length > 22
      ? r.program_name.slice(0, 21) + "…"
      : r.program_name;
    return `${uni}\n${prog}`;
  }

  return (
    <div className="rounded-2xl border border-slate-200 overflow-hidden bg-slate-50">
      {/* Panel header */}
      <button
        onClick={() => setCollapsed(c => !c)}
        className="w-full flex items-center justify-between px-5 py-4 bg-white border-b border-slate-100 hover:bg-slate-50 transition-colors"
        aria-expanded={!collapsed}
      >
        <div className="flex items-center gap-2.5 flex-wrap">
          <span className="text-base" aria-hidden="true">⚖️</span>
          <span className="font-semibold text-slate-900 text-sm">
            İlk 3 Öneri — Karşılaştırma
          </span>
          <span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 font-medium">
            {top3.length} program · 10 boyut
          </span>
        </div>
        <span
          className={`text-slate-400 transition-transform duration-150 ml-3 ${collapsed ? "rotate-180" : ""}`}
        >
          ▾
        </span>
      </button>

      {!collapsed && (
        <div className="p-3 space-y-3">
          {/* Comparison table */}
          <div className="rounded-xl border border-slate-200 bg-white overflow-x-auto">
            <table className="w-full min-w-[400px] border-collapse text-left">
              <thead>
                <tr className="border-b border-slate-100">
                  {/* dim label column */}
                  <th className="px-3 py-2.5 text-[11px] font-medium text-slate-400 uppercase tracking-wide w-[120px] min-w-[90px]">
                    Boyut
                  </th>
                  {top3.map((r, idx) => {
                    const [uniPart, progPart] = shortTitle(r).split("\n");
                    const rankLabel = RANK_LABELS[idx];
                    return (
                      <th
                        key={idx}
                        className={`px-3 py-2.5 text-center border-l border-slate-100 ${
                          idx === 0 ? "bg-amber-50/60" : ""
                        }`}
                      >
                        <span className={`text-[10px] font-bold uppercase tracking-widest block mb-0.5 ${
                          idx === 0 ? "text-amber-600" : "text-slate-400"
                        }`}>
                          {rankLabel}
                        </span>
                        <span className="block text-xs font-semibold text-slate-800 leading-snug">
                          {uniPart}
                        </span>
                        <span className="block text-[11px] text-slate-500 leading-snug">
                          {progPart}
                        </span>
                      </th>
                    );
                  })}
                </tr>
              </thead>
              <tbody>
                {DIMS.map((dim, rowIdx) => (
                  <tr
                    key={dim.key}
                    className={`${rowIdx % 2 === 0 ? "bg-white" : "bg-slate-50/50"} border-b border-slate-100 last:border-0`}
                  >
                    {/* Dimension label */}
                    <td className="px-3 py-2.5">
                      <span className="text-xs text-slate-500 flex items-center gap-1.5">
                        <span aria-hidden="true">{dim.icon}</span>
                        {dim.label}
                      </span>
                    </td>
                    {/* Program cells */}
                    {markedDims.map((dims, colIdx) => (
                      <DimCell
                        key={colIdx}
                        val={dims[dim.key]}
                        isFirst={colIdx === 0}
                      />
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>

            {/* Legend */}
            <div className="flex items-center gap-4 px-3 py-2 border-t border-slate-100">
              <span className="flex items-center gap-1.5 text-[11px] text-slate-400">
                <span className="w-3 h-1.5 rounded-full bg-emerald-500 inline-block" />
                Bu boyutta en yüksek skor
              </span>
              <span className="flex items-center gap-1.5 text-[11px] text-slate-400">
                <span className="w-3 h-1.5 rounded-full bg-slate-300 inline-block" />
                Diğer programlar
              </span>
            </div>
          </div>

          {/* Priority recommendations */}
          {priorityRecs.length > 0 && (
            <div>
              <p className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider px-1 mb-2">
                Önceliğine Göre Tavsiye
              </p>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                {priorityRecs.map(rec => (
                  <PriorityCard key={rec.priority} rec={rec} />
                ))}
              </div>
            </div>
          )}

          {/* Data note */}
          <p className="text-[11px] text-slate-400 text-center pt-0.5">
            * Karşılaştırma boyutları eşleşme motoru çıktısı ve profil verisinden
            türetilmiştir. Öznel yargı içermez.
          </p>
        </div>
      )}
    </div>
  );
}
