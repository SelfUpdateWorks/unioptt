"use client";
import { useState } from "react";
import type { ProgramMatchResult, StudentVectorInput } from "@/lib/types";

// ─── Types ────────────────────────────────────────────────────────────────────

export type OpportunityType =
  | "english_b2"
  | "gpa_boost"
  | "budget_increase"
  | "complete_assessments"
  | "portfolio_prep"
  | "german_start";

export type Priority   = "high" | "medium" | "low";
export type Difficulty = "low"  | "medium" | "high";

export interface Opportunity {
  type: OpportunityType;
  icon: string;
  title: string;
  /** Human-readable description of the simulated change, e.g. "A2 → B2" */
  changeLabel: string;
  /**
   * Programs where this single improvement removes ALL remaining blockers.
   * Student could apply directly after making this change.
   */
  programsUnlocked: number;
  /**
   * Programs where this improvement reduces (but does not clear) blockers.
   * Admission barrier decreases but at least one other gap remains.
   */
  programsImproved: number;
  /**
   * Estimated average match-score gain across affected programs.
   * Clearly labeled as an estimate in the UI — not a backend recalculation.
   */
  estimatedScoreDelta: number;
  priority:      Priority;
  difficulty:    Difficulty;
  estimatedTime: string;
  difficultyNote: string;
  /** Top program names that benefit from this opportunity */
  affectedPrograms: string[];
  /**
   * True when the improvement does not directly unlock programs but
   * significantly upgrades recommendation confidence (assessments scenario).
   */
  isConfidenceOnly: boolean;
}

// ─── CEFR helpers ─────────────────────────────────────────────────────────────

const CEFR_ORDER = ["A1", "A2", "B1", "B2", "C1", "C2"] as const;
type CEFRLevel = (typeof CEFR_ORDER)[number];

function cefrRank(level: string): number {
  return CEFR_ORDER.indexOf(level.toUpperCase() as CEFRLevel);
}

function studentCEFRLevel(vector: StudentVectorInput, langCode: string): string | null {
  const entry = vector.languages.find(
    l => l.language_code.toUpperCase() === langCode.toUpperCase(),
  );
  return entry?.cefr_level ?? null;
}

// ─── Remediation step pattern matchers ───────────────────────────────────────

const LANG_RE      = /\b(dil|language|english|ielts|toefl|ingilizce|dil yeterliliği|english proficiency)\b/i;
const GPA_RE       = /\b(gpa|grade|not ortalaması|akademik not|transcript|puan|akademik ortalama|minimum gpa)\b/i;
const PORTFOLIO_RE = /\b(portfolio|portfolyo|creative|work sample|design work|sanatsal)\b/i;

// ─── Simulation sub-functions ─────────────────────────────────────────────────
//
//  Each returns how many programs are unlocked (all blockers removed)
//  vs. improved (fewer blockers, but at least one remains), plus top program names.
//  These operate only on the already-returned results[] — no backend call.

type SimResult = { unlocked: number; improved: number; programs: string[] };

/** English → B2: resolves language steps on EN-medium programs */
function simEnglishB2(results: ProgramMatchResult[]): SimResult {
  let unlocked = 0, improved = 0;
  const programs: string[] = [];
  for (const r of results) {
    if (!/^en(glish)?$/i.test(r.language_of_instruction)) continue;
    const langSteps  = r.remediation_steps.filter(s => LANG_RE.test(s));
    if (langSteps.length === 0) continue;                    // no language gap
    programs.push(r.university_name);
    const otherSteps = r.remediation_steps.filter(s => !LANG_RE.test(s));
    if (otherSteps.length === 0) unlocked++; else improved++;
  }
  return { unlocked, improved, programs: [...new Set(programs)].slice(0, 6) };
}

/** GPA boost: resolves GPA/grade steps */
function simGPABoost(results: ProgramMatchResult[]): SimResult {
  let unlocked = 0, improved = 0;
  const programs: string[] = [];
  for (const r of results) {
    const gpaSteps  = r.remediation_steps.filter(s => GPA_RE.test(s));
    if (gpaSteps.length === 0) continue;
    programs.push(r.university_name);
    const otherSteps = r.remediation_steps.filter(s => !GPA_RE.test(s));
    if (otherSteps.length === 0) unlocked++; else improved++;
  }
  return { unlocked, improved, programs: [...new Set(programs)].slice(0, 6) };
}

/**
 * Budget increase by deltaUSD/year.
 * Programs currently over budget that fall within the new budget are "unlocked".
 * Programs within +$5k of the new budget are "improved" (getting closer).
 */
function simBudgetIncrease(
  results: ProgramMatchResult[],
  vector:  StudentVectorInput,
  deltaUSD: number,
): SimResult {
  if (vector.max_annual_budget_usd <= 0) return { unlocked: 0, improved: 0, programs: [] };
  const newBudget  = vector.max_annual_budget_usd + deltaUSD;
  const nearBudget = newBudget + 5000;
  let unlocked = 0, improved = 0;
  const programs: string[] = [];
  for (const r of results) {
    if (r.total_annual_cost_usd <= vector.max_annual_budget_usd) continue; // already in budget
    if (r.total_annual_cost_usd <= newBudget) {
      unlocked++;
      programs.push(r.university_name);
    } else if (r.total_annual_cost_usd <= nearBudget) {
      improved++;
      programs.push(r.university_name);
    }
  }
  return { unlocked, improved, programs: [...new Set(programs)].slice(0, 6) };
}

/** Portfolio prep: resolves portfolio steps on programs that require_portfolio */
function simPortfolio(results: ProgramMatchResult[]): SimResult {
  let unlocked = 0, improved = 0;
  const programs: string[] = [];
  for (const r of results) {
    if (!r.requires_portfolio) continue;
    programs.push(r.university_name);
    // Any portfolio-related remediation step is resolved
    const portSteps  = r.remediation_steps.filter(s => PORTFOLIO_RE.test(s));
    const otherSteps = r.remediation_steps.filter(s => !PORTFOLIO_RE.test(s));
    // Even if no explicit portfolio step, requires_portfolio itself is the barrier
    if (portSteps.length > 0 || r.requires_portfolio) {
      if (otherSteps.length === 0) unlocked++; else improved++;
    }
  }
  return { unlocked, improved, programs: [...new Set(programs)].slice(0, 6) };
}

/**
 * Which psychometric batteries are still at default sentinel value (all 50s).
 * Returns flags for each battery that has NOT been taken.
 */
function detectUnassessedBatteries(v: StudentVectorInput): {
  riasec: boolean;
  big5:   boolean;
  mpq:    boolean;
} {
  const allFifty = (vals: number[]) => vals.every(x => x === 50);
  return {
    riasec: allFifty([v.realistic, v.investigative, v.artistic, v.social, v.enterprising, v.conventional]),
    big5:   allFifty([v.openness, v.conscientiousness, v.extraversion, v.agreeableness, v.emotional_stability]),
    mpq:    allFifty([v.flexibility, v.cultural_empathy, v.social_initiative, v.open_mindedness, v.emotional_stability_mpq, v.transition_safety]),
  };
}

/** German start: resolves language steps on DE-medium programs */
function simGermanStart(results: ProgramMatchResult[], vector: StudentVectorInput): SimResult {
  const hasDE = vector.languages.some(l => l.language_code.toUpperCase() === "DE");
  if (hasDE) return { unlocked: 0, improved: 0, programs: [] };
  let improved = 0;
  const programs: string[] = [];
  for (const r of results) {
    if (!/^de(utsch)?$/i.test(r.language_of_instruction)) continue;
    if (r.remediation_steps.some(s => LANG_RE.test(s))) {
      improved++;
      programs.push(r.university_name);
    }
  }
  // Starting German never fully unlocks a program immediately (takes 12-24 months to B1)
  return { unlocked: 0, improved, programs: [...new Set(programs)].slice(0, 6) };
}

// ─── Priority derivation ──────────────────────────────────────────────────────

function derivePriority(unlocked: number, improved: number, difficulty: Difficulty): Priority {
  const impact = unlocked * 2 + improved;
  if (unlocked >= 5 || (unlocked >= 3 && difficulty !== "high")) return "high";
  if (impact >= 5 || unlocked >= 2)                              return "medium";
  if (impact >= 1)                                               return "low";
  return "low";
}

// ─── Master opportunity computation ──────────────────────────────────────────

export function computeOpportunities(
  results: ProgramMatchResult[],
  vector:  StudentVectorInput,
): Opportunity[] {
  const opps: Opportunity[] = [];

  // ── Scenario 1: English → B2 ───────────────────────────────────────────
  const enLevel = studentCEFRLevel(vector, "en");
  const enRank  = enLevel ? cefrRank(enLevel) : -1;
  const b2Rank  = cefrRank("B2");
  const hasENPrograms = results.some(r => /^en(glish)?$/i.test(r.language_of_instruction));

  if (hasENPrograms && enRank < b2Rank) {
    const sim = simEnglishB2(results);
    if (sim.unlocked + sim.improved > 0) {
      const delta   = b2Rank - Math.max(0, enRank);   // CEFR levels to climb
      const timeStr = delta === 1 ? "3–6 ay" : delta === 2 ? "6–12 ay" : "10–18 ay";
      const diff: Difficulty = delta === 1 ? "low" : delta === 2 ? "medium" : "high";
      opps.push({
        type:                "english_b2",
        icon:                "🗣️",
        title:               "İngilizce B2 Düzeyine Ulaş",
        changeLabel:         `${enLevel ?? "Belirtilmemiş"} → B2`,
        programsUnlocked:    sim.unlocked,
        programsImproved:    sim.improved,
        estimatedScoreDelta: sim.unlocked * 7 + sim.improved * 3,
        priority:            derivePriority(sim.unlocked, sim.improved, diff),
        difficulty:          diff,
        estimatedTime:       timeStr,
        difficultyNote:      "IELTS / TOEFL hazırlık kursu ve sınav başvurusu",
        affectedPrograms:    sim.programs,
        isConfidenceOnly:    false,
      });
    }
  }

  // ── Scenario 2: GPA boost ──────────────────────────────────────────────
  const gpa = vector.gpa_unweighted;
  const hasGPAPrograms = results.some(r => r.remediation_steps.some(s => GPA_RE.test(s)));

  if (gpa > 0 && gpa < 88 && hasGPAPrograms) {
    const sim       = simGPABoost(results);
    const targetGPA = Math.min(90, Math.ceil(gpa / 5) * 5 + 5); // next meaningful threshold
    if (sim.unlocked + sim.improved > 0) {
      const diff: Difficulty = gpa >= 80 ? "medium" : "high";
      opps.push({
        type:                "gpa_boost",
        icon:                "📚",
        title:               "Not Ortalamasını Artır",
        changeLabel:         `${gpa.toFixed(1)} → ${targetGPA} (100 üzerinden)`,
        programsUnlocked:    sim.unlocked,
        programsImproved:    sim.improved,
        estimatedScoreDelta: sim.unlocked * 9 + sim.improved * 4,
        priority:            derivePriority(sim.unlocked, sim.improved, diff),
        difficulty:          diff,
        estimatedTime:       "1–2 dönem",
        difficultyNote:      "Final ve ödev performansına odaklan; öğretmenle bireysel çalış",
        affectedPrograms:    sim.programs,
        isConfidenceOnly:    false,
      });
    }
  }

  // ── Scenario 3: Budget increase ────────────────────────────────────────
  if (vector.max_annual_budget_usd > 0) {
    const delta = 8000;
    const sim   = simBudgetIncrease(results, vector, delta);
    if (sim.unlocked + sim.improved > 0) {
      const newBudget = vector.max_annual_budget_usd + delta;
      opps.push({
        type:                "budget_increase",
        icon:                "💰",
        title:               "Yıllık Bütçeyi Artır",
        changeLabel:         `$${(vector.max_annual_budget_usd / 1000).toFixed(0)}k → $${(newBudget / 1000).toFixed(0)}k / yıl`,
        programsUnlocked:    sim.unlocked,
        programsImproved:    sim.improved,
        estimatedScoreDelta: sim.unlocked * 12 + sim.improved * 5,
        priority:            derivePriority(sim.unlocked, sim.improved, "high"),
        difficulty:          "high",
        estimatedTime:       "3–12 ay",
        difficultyNote:      "Burs başvurusu, part-time çalışma veya aile desteği",
        affectedPrograms:    sim.programs,
        isConfidenceOnly:    false,
      });
    }
  }

  // ── Scenario 4: Complete assessments ──────────────────────────────────
  // Two live batteries, not three — the MPQ-40 was retired. Minutes come
  // from the item counts (RIASEC 30, OFFPP-37 46) rather than a flat
  // 45-minutes-per-battery guess that overstated the task roughly tenfold.
  const missing = detectUnassessedBatteries(vector);
  const TOTAL_BATTERIES = 2;
  const missingPairs = [
    missing.riasec ? { label: "RIASEC", minutes: 3 } : null,
    missing.big5   ? { label: "Big Five (OFFPP-37)", minutes: 4 } : null,
  ].filter(Boolean) as { label: string; minutes: number }[];
  const missingList = missingPairs.map(m => m.label);
  const missingMinutes = missingPairs.reduce((s, m) => s + m.minutes, 0);

  if (missingList.length > 0) {
    const prio: Priority = missingList.length === TOTAL_BATTERIES ? "high" : "medium";
    opps.push({
      type:                "complete_assessments",
      icon:                "🧪",
      title:               "Psikometrik Değerlendirmeleri Tamamla",
      changeLabel:         `${TOTAL_BATTERIES - missingList.length}/${TOTAL_BATTERIES} → ${TOTAL_BATTERIES}/${TOTAL_BATTERIES} batarya`,
      programsUnlocked:    0,
      programsImproved:    results.length,      // all programs benefit from better confidence
      estimatedScoreDelta: 2,                    // marginal score shift; confidence is the real gain
      priority:            prio,
      difficulty:          "low",
      estimatedTime:       `${missingMinutes}–${missingMinutes + 3} dakika`,
      difficultyNote:      `Eksik: ${missingList.join(", ")} · Çevrimiçi ve ücretsiz`,
      affectedPrograms:    [],
      isConfidenceOnly:    true,
    });
  }

  // ── Scenario 5: Portfolio preparation ─────────────────────────────────
  const portfolioCount = results.filter(r => r.requires_portfolio).length;
  if (portfolioCount > 0) {
    const sim = simPortfolio(results);
    if (sim.unlocked + sim.improved > 0) {
      opps.push({
        type:                "portfolio_prep",
        icon:                "🎨",
        title:               "Portfolyo Hazırla",
        changeLabel:         `${portfolioCount} program portfolyo gerektiriyor`,
        programsUnlocked:    sim.unlocked,
        programsImproved:    sim.improved,
        estimatedScoreDelta: sim.unlocked * 6 + sim.improved * 2,
        priority:            derivePriority(sim.unlocked, sim.improved, "high"),
        difficulty:          "high",
        estimatedTime:       "2–6 ay",
        difficultyNote:      "Tasarım / yaratıcı çalışmaları derle; çevrimiçi yayınla",
        affectedPrograms:    sim.programs,
        isConfidenceOnly:    false,
      });
    }
  }

  // ── Scenario 6: Start German ───────────────────────────────────────────
  const deCount  = results.filter(r => /^de(utsch)?$/i.test(r.language_of_instruction)).length;
  const hasDE    = vector.languages.some(l => l.language_code.toUpperCase() === "DE");
  if (deCount > 0 && !hasDE) {
    const sim = simGermanStart(results, vector);
    if (sim.improved > 0) {
      opps.push({
        type:                "german_start",
        icon:                "🇩🇪",
        title:               "Almanca Öğrenmeye Başla",
        changeLabel:         `Sıfır → A2 / B1`,
        programsUnlocked:    0,
        programsImproved:    sim.improved,
        estimatedScoreDelta: sim.improved * 4,
        priority:            sim.improved >= 4 ? "medium" : "low",
        difficulty:          "high",
        estimatedTime:       "12–24 ay (A2 için)",
        difficultyNote:      "Almanya devlet üniversiteleri çoğunlukla Almanca B2 ister",
        affectedPrograms:    sim.programs,
        isConfidenceOnly:    false,
      });
    }
  }

  // Sort: priority order, then by unlocked count (desc)
  const ORDER: Record<Priority, number> = { high: 0, medium: 1, low: 2 };
  return opps.sort((a, b) => {
    const p = ORDER[a.priority] - ORDER[b.priority];
    if (p !== 0) return p;
    return (b.programsUnlocked * 2 + b.programsImproved) -
           (a.programsUnlocked * 2 + a.programsImproved);
  });
}

// ─── Appearance config ────────────────────────────────────────────────────────

const PRIORITY_CFG = {
  high:   { badge: "bg-rose-50 text-rose-700 border-rose-200",   dot: "bg-rose-500",   label: "Yüksek Öncelik" },
  medium: { badge: "bg-amber-50 text-amber-700 border-amber-200", dot: "bg-amber-400", label: "Orta Öncelik" },
  low:    { badge: "bg-slate-50 text-slate-500 border-slate-200", dot: "bg-slate-400", label: "Düşük Öncelik" },
} as const;

const DIFFICULTY_CFG = {
  low:    { label: "Kolay",  color: "text-emerald-600" },
  medium: { label: "Orta",   color: "text-amber-600" },
  high:   { label: "Zorlu",  color: "text-rose-600" },
} as const;

// ─── OpportunityCard component ────────────────────────────────────────────────

function OpportunityCard({ opp, currentDirectCount, totalPrograms }: {
  opp: Opportunity;
  currentDirectCount: number;
  totalPrograms: number;
}) {
  const [expanded, setExpanded] = useState(false);
  const prioC = PRIORITY_CFG[opp.priority];
  const diffC = DIFFICULTY_CFG[opp.difficulty];

  const afterDirect = currentDirectCount + opp.programsUnlocked;

  return (
    <div className="bg-white border border-slate-100 rounded-2xl overflow-hidden shadow-sm">
      {/* ── Card header ──────────────────────────────────────────────── */}
      <div className="p-4 pb-3">
        <div className="flex items-start gap-3">
          {/* Icon */}
          <span className="text-xl shrink-0 leading-none mt-0.5">{opp.icon}</span>

          <div className="flex-1 min-w-0">
            {/* Title row */}
            <div className="flex items-start justify-between gap-2 mb-1">
              <div>
                <p className="font-bold text-slate-900 text-sm leading-snug">{opp.title}</p>
                <p className="text-xs text-slate-400 mt-0.5 font-mono">{opp.changeLabel}</p>
              </div>
              <span className={`shrink-0 text-[10px] font-bold px-2 py-0.5 rounded-full border ${prioC.badge}`}>
                {prioC.label}
              </span>
            </div>

            {/* ── Before / After visualization ─────────────────────── */}
            {!opp.isConfidenceOnly && (opp.programsUnlocked > 0 || opp.programsImproved > 0) && (
              <div className="mt-3 rounded-xl bg-slate-50 border border-slate-100 px-3 py-2.5 space-y-2">
                {/* Row: programs unlocked */}
                {opp.programsUnlocked > 0 && (
                  <div>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-[10px] text-slate-500 font-medium">Doğrudan başvurulabilir</span>
                      <div className="flex items-center gap-1.5">
                        <span className="text-[10px] text-slate-400 tabular-nums">{currentDirectCount}</span>
                        <span className="text-[10px] text-slate-300">→</span>
                        <span className="text-xs font-bold text-emerald-600 tabular-nums">{afterDirect}</span>
                        <span className="text-[10px] text-emerald-600 font-semibold">
                          (+{opp.programsUnlocked})
                        </span>
                      </div>
                    </div>
                    {/* Progress bar — before */}
                    <div className="relative w-full h-2 bg-slate-200 rounded-full overflow-hidden">
                      <div
                        className="absolute inset-y-0 left-0 bg-slate-400 rounded-full"
                        style={{ width: `${Math.min(100, (currentDirectCount / totalPrograms) * 100)}%` }}
                      />
                      {/* After overlay */}
                      <div
                        className="absolute inset-y-0 left-0 bg-emerald-500 rounded-full"
                        style={{ width: `${Math.min(100, (afterDirect / totalPrograms) * 100)}%` }}
                      />
                    </div>
                  </div>
                )}

                {/* Row: programs improved */}
                {opp.programsImproved > 0 && (
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-slate-500 font-medium">
                      {opp.programsUnlocked > 0 ? "Ek olarak daha kolay hale gelir" : "Başvuru süreci kolaylaşır"}
                    </span>
                    <span className="text-xs font-semibold text-amber-600 tabular-nums">
                      +{opp.programsImproved} program
                    </span>
                  </div>
                )}

                {/* Estimated score impact */}
                {opp.estimatedScoreDelta > 0 && (
                  <div className="flex items-center justify-between pt-1 border-t border-slate-100">
                    <span className="text-[10px] text-slate-400 italic">Tahmini skor etkisi (etkilenen programlarda)</span>
                    <span className="text-[10px] font-bold text-slate-500">+{opp.estimatedScoreDelta} puan (tahmini)</span>
                  </div>
                )}
              </div>
            )}

            {/* Assessment-only special display */}
            {opp.isConfidenceOnly && (
              <div className="mt-3 rounded-xl bg-indigo-50 border border-indigo-100 px-3 py-2.5 space-y-1">
                <div className="flex items-start gap-2">
                  <span className="text-indigo-500 text-xs font-bold shrink-0 mt-0.5">✓</span>
                  <span className="text-xs text-indigo-700">Tüm öneri güven seviyeleri <strong>Orta → Yüksek</strong> yükselir</span>
                </div>
                <div className="flex items-start gap-2">
                  <span className="text-indigo-500 text-xs font-bold shrink-0 mt-0.5">✓</span>
                  <span className="text-xs text-indigo-700">Kariyer ve kültürel uyum daha hassas hesaplanır</span>
                </div>
                <div className="flex items-start gap-2">
                  <span className="text-indigo-500 text-xs font-bold shrink-0 mt-0.5">✓</span>
                  <span className="text-xs text-indigo-700">{opp.programsImproved} programın kişiselleştirilmiş skoru iyileşir</span>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ── Meta row: difficulty + time ──────────────────────────────── */}
      <div className="px-4 pb-3 flex items-center gap-3 flex-wrap">
        <span className="flex items-center gap-1 text-xs">
          <span className="text-slate-400">Güçlük:</span>
          <span className={`font-semibold ${diffC.color}`}>{diffC.label}</span>
        </span>
        <span className="text-slate-200 text-xs">·</span>
        <span className="flex items-center gap-1 text-xs">
          <span className="text-slate-400">⏱</span>
          <span className="text-slate-600 font-medium">{opp.estimatedTime}</span>
        </span>
        <span className="text-slate-200 text-xs">·</span>
        <span className="text-xs text-slate-400 italic">{opp.difficultyNote}</span>
      </div>

      {/* ── Expandable: affected programs ────────────────────────────── */}
      {opp.affectedPrograms.length > 0 && (
        <>
          <button
            type="button"
            onClick={() => setExpanded(e => !e)}
            className="w-full flex items-center justify-between px-4 py-2.5 border-t border-slate-100 text-xs font-medium text-slate-500 hover:text-slate-700 hover:bg-slate-50 transition-colors"
          >
            <span>Etkilenen üniversiteler</span>
            <span className="text-slate-400">{expanded ? "▲" : "▼"}</span>
          </button>

          {expanded && (
            <div className="px-4 pb-3 border-t border-slate-100 pt-2.5 grid grid-cols-2 gap-x-3 gap-y-1.5">
              {opp.affectedPrograms.map((name, i) => (
                <div key={i} className="flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 shrink-0" />
                  <span className="text-xs text-slate-600 leading-snug truncate">{name}</span>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

// ─── OpportunityPanel component ───────────────────────────────────────────────

export function OpportunityPanel({
  results,
  vector,
}: {
  results: ProgramMatchResult[];
  vector:  StudentVectorInput;
}) {
  const [collapsed, setCollapsed] = useState(false);
  const [showAll,   setShowAll]   = useState(false);

  const opportunities = computeOpportunities(results, vector);
  if (opportunities.length === 0) return null;

  // Programs with zero remediation steps right now (directly applicable)
  const currentDirectCount = results.filter(r => r.remediation_steps.length === 0).length;
  const totalPrograms      = results.length;

  // Summary stats across all high+medium priority opportunities
  const highPriority  = opportunities.filter(o => o.priority === "high");
  const totalUnlocked = opportunities.reduce((sum, o) => sum + o.programsUnlocked, 0);

  // Respect the "show all" toggle — show 3 by default
  const VISIBLE_DEFAULT = 3;
  const visibleOpps = showAll ? opportunities : opportunities.slice(0, VISIBLE_DEFAULT);
  const hasMore     = opportunities.length > VISIBLE_DEFAULT;

  return (
    <div className="rounded-2xl border border-slate-200 overflow-hidden">
      {/* ── Panel header ──────────────────────────────────────────────── */}
      <button
        type="button"
        onClick={() => setCollapsed(c => !c)}
        className="w-full flex items-center justify-between gap-3 px-5 py-3.5 bg-slate-50 border-b border-slate-200 hover:bg-slate-100 transition-colors"
      >
        <div className="flex items-center gap-2.5 flex-wrap">
          <span className="text-base">🚀</span>
          <span className="text-sm font-semibold text-slate-800">Fırsat Simülasyonu</span>
          <span className="text-xs px-2 py-0.5 rounded-full bg-white border border-slate-200 text-slate-500 font-medium">
            {opportunities.length} iyileştirme senaryosu
          </span>
          {totalUnlocked > 0 && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-700 font-semibold">
              +{totalUnlocked} program potansiyeli
            </span>
          )}
          {highPriority.length > 0 && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-rose-50 border border-rose-200 text-rose-700 font-semibold">
              {highPriority.length} yüksek öncelikli
            </span>
          )}
        </div>
        <span className="text-slate-400 shrink-0">{collapsed ? "▼" : "▲"}</span>
      </button>

      {!collapsed && (
        <div className="bg-white">
          {/* ── Simulation disclaimer ──────────────────────────────────── */}
          <div className="px-5 pt-3 pb-2">
            <p className="text-[11px] text-slate-400 leading-relaxed">
              Aşağıdaki senaryolar, profil değişikliklerinin mevcut {totalPrograms} sonuç üzerindeki tahmini etkisini göstermektedir.
              Profiliniz değiştirilmez — bu simülasyondur. Gerçek eşleştirme motoru ile farklılıklar olabilir.
            </p>
          </div>

          {/* ── Opportunity cards ─────────────────────────────────────── */}
          <div className="px-4 pb-4 space-y-3">
            {visibleOpps.map(opp => (
              <OpportunityCard
                key={opp.type}
                opp={opp}
                currentDirectCount={currentDirectCount}
                totalPrograms={totalPrograms}
              />
            ))}

            {/* Show more / less toggle */}
            {hasMore && (
              <button
                type="button"
                onClick={() => setShowAll(s => !s)}
                className="w-full py-2 text-xs font-medium text-slate-500 hover:text-slate-700 border border-dashed border-slate-200 rounded-xl hover:border-slate-300 transition-colors"
              >
                {showAll
                  ? `▲ Daha az göster`
                  : `▼ ${opportunities.length - VISIBLE_DEFAULT} senaryo daha göster`}
              </button>
            )}
          </div>

          {/* ── Bottom note ─────────────────────────────────────────────── */}
          <div className="px-5 py-3 border-t border-slate-100 bg-slate-50">
            <p className="text-[10px] text-slate-400 text-center">
              * Tüm iyileştirmeler tamamlanırsa tahmini +{totalUnlocked} program doğrudan erişilebilir hale gelir
              · Bazı programlar birden fazla senaryodan etkilenebilir
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
