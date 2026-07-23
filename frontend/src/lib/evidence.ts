/**
 * evidence.ts — Reusable Evidence Object
 *
 * Single source of truth for all recommendation data.
 *
 * ARCHITECTURE CONTRACT
 * ─────────────────────
 * Every UI component, report, comparison tool, decision dashboard, and AI
 * explanation must consume this object rather than re-running its own
 * business logic.  Derivation happens once, here.  Presentation is separate.
 *
 * GUARANTEES
 * ──────────
 * • Pure: buildEvidence() is a pure function — same inputs → same output.
 * • Immutable: inputs are never mutated; returned object is plain JSON.
 * • Serializable: no functions, class instances, Dates, or circular refs.
 * • No React: this file has no "use client", no hooks, no JSX.
 * • No network: all data comes from already-fetched ProgramMatchResult + StudentVectorInput.
 * • Versioned: schema_version bumped on breaking changes so consumers can guard.
 *
 * MIGRATION PATH FOR EXISTING COMPONENTS
 * ───────────────────────────────────────
 * GapAdvisoryPanel  → consume limiting_factors instead of re-deriving gaps
 * ConfidenceEngine  → consume confidence_score / confidence_level
 * ComparePanel      → consume matching_dimensions[n].score
 * DecisionDashboard → consume matching_dimensions + improvement_opportunities
 * OpportunityEngine → consume estimated_improvement_opportunities
 * page.tsx breakdown→ consume matching_dimensions
 *
 * These migrations are PLANNED but not yet executed.  Current components
 * continue working independently while this object matures.
 */

import type { ProgramMatchResult, StudentVectorInput } from "@/lib/types";

// ─── Schema version ───────────────────────────────────────────────────────────

/** Bump this when adding/renaming/removing fields so consumers can guard. */
export const EVIDENCE_SCHEMA_VERSION = "1.0.0" as const;

// ─── Enumerations ─────────────────────────────────────────────────────────────

/** Categories a signal or limiting factor can belong to. */
export type SignalCategory =
  | "assessment"   // RIASEC / Big Five / MPQ-40 psychometric data
  | "language"     // CEFR level vs. program language requirement
  | "academic"     // GPA, curriculum type, standardised test scores
  | "financial"    // Budget, tuition, living cost, scholarships
  | "cultural"     // MPQ cultural-empathy scores + city/country traits
  | "career"       // RIASEC → program career alignment
  | "portfolio"    // Portfolio requirement (architecture, design, fine arts)
  | "program"      // Program-specific features (dual-degree, portfolio, prestige)
  | "profile";     // Profile completeness meta-signals

/** The eight canonical matching dimensions — stable IDs used across all consumers. */
export type DimensionId =
  | "career"        // How well the program aligns with RIASEC career interests
  | "academic"      // How well the student's academic record fits entry requirements
  | "language"      // CEFR compatibility with the program's language of instruction
  | "financial"     // Budget vs. total annual cost (tuition + living)
  | "lifestyle"     // City cost of living + MPQ cultural adaptability score
  | "employability" // Post-graduation employment prospects (country + prestige)
  | "international" // International exposure potential (dual-degree, country, language)
  | "admission";    // Probability of acceptance (remediation burden + prestige)

/** Signal polarity — does this evidence support or oppose the recommendation? */
export type SignalPolarity = "positive" | "negative" | "neutral";

/** Severity of a limiting factor. */
export type LimitingFactorSeverity = "blocking" | "significant" | "minor";

/** Data quality of an evidence source field. */
export type DataQuality = "complete" | "partial" | "missing" | "inferred";

/** Pre-defined explanation contexts consumed by UI and LLM layers. */
export type ExplanationContext =
  | "why_matched"          // Why this program was recommended at all
  | "why_ranked_here"      // Why this specific rank position (not higher, not lower)
  | "what_to_improve"      // Primary actionable step for this specific program
  | "confidence_reason"    // Why confidence is high/medium/low
  | "comparison_vs_top";   // One-liner comparing this program to the #1 result

export type ConfidenceLevel = "high" | "medium" | "low";
export type Priority        = "high" | "medium" | "low";
export type Difficulty      = "low"  | "medium" | "high";

// ─── Sub-object interfaces ────────────────────────────────────────────────────

/**
 * A single piece of evidence that supports or limits the recommendation.
 *
 * Signals are pre-scored and pre-labelled.  UI components should never
 * re-derive signal presence — just filter by polarity/category as needed.
 */
export interface MatchingSignal {
  /** Stable machine-readable key, e.g. "language_b2_met" */
  id: string;
  /** Human-readable Turkish label for display */
  label: string;
  category: SignalCategory;
  polarity: SignalPolarity;
  /**
   * How strongly this signal supports (or opposes) the match.
   * 0–100.  Positive signals: higher = stronger support.
   *         Negative signals: higher magnitude = more harmful.
   */
  strength: number;
  /** Specific data backing this signal, e.g. "CEFR: B2 · Gereksinim: B2" */
  evidence: string;
  /** Dot-path to the source field(s), for traceability and LLM grounding */
  source_fields: string[];
}

/**
 * Score for one of the eight canonical matching dimensions.
 *
 * All future comparison and decision components must read from here
 * rather than computing their own dimension scores.
 */
export interface DimensionScore {
  id: DimensionId;
  /** 0–100 computed score */
  score: number;
  /**
   * Relative weight this dimension carries in a composite "overall quality"
   * calculation.  Weights sum to 1.0 across all eight dimensions.
   */
  weight: number;
  /**
   * Data quality for this dimension.
   * "inferred" means the dimension was computed from the match_score base
   * because a direct signal was unavailable.
   */
  data_quality: DataQuality;
  /** IDs of MatchingSignal entries that contributed to this score. */
  contributing_signal_ids: string[];
  /**
   * Human-readable explanation for this dimension score.
   * Deterministic — no LLM needed.  Safe to render directly.
   */
  explanation: string;
  /** Raw values that drove this score, for audit / LLM context. */
  data_points: string[];
}

/**
 * A factor that currently limits the student's fit with this program.
 *
 * These are the actionable gaps — each one should ideally map to a
 * RecommendedAction that resolves it.
 */
export interface LimitingFactor {
  id: string;
  label: string;
  severity: LimitingFactorSeverity;
  category: SignalCategory;
  /** What the student currently has, in human-readable form */
  current_value: string;
  /** What the program requires, in human-readable form */
  required_value: string;
  /** Plain-language description of the gap */
  gap_description: string;
  /**
   * How many programs in the full result set share this same gap type.
   * Lets UI show "Bu eksiklik X programı etkiliyor."
   */
  programs_affected_count: number;
  /** ID of the RecommendedAction that resolves this factor, if one exists. */
  resolved_by_action_id: string | null;
}

/**
 * A concrete next step the student can take to improve this recommendation.
 *
 * These are specific to THIS program, derived from its limiting_factors.
 * Cross-program aggregated actions live in GapAdvisoryPanel / OpportunityEngine.
 */
export interface RecommendedAction {
  id: string;
  label: string;
  priority: Priority;
  /** Human-readable effort estimate: "6–12 ay", "2–3 saat" */
  effort_estimate: string;
  /** What the student gains by taking this action, specific to this program */
  expected_benefit: string;
  action_type: SignalCategory;
  /** ID(s) of the LimitingFactor(s) this action resolves */
  resolves_factor_ids: string[];
}

/**
 * How this specific recommendation would change under a simulated profile improvement.
 *
 * Derived from the same logic as OpportunityEngine but scoped to one program.
 * OpportunityEngine aggregates these across all programs.
 */
export interface ImprovementOpportunity {
  id: string;
  scenario_type:
    | "english_b2"
    | "gpa_boost"
    | "budget_increase"
    | "complete_assessments"
    | "portfolio_prep"
    | "german_start";
  change_description: string;
  /**
   * True if this improvement would remove ALL remaining limiting factors for
   * this program, enabling direct application.
   */
  would_fully_unlock: boolean;
  /** Number of limiting factors that would be resolved */
  factors_resolved: number;
  /** Estimated score impact for this specific program (not an average) */
  estimated_score_delta: number;
  difficulty: Difficulty;
  effort_estimate: string;
}

/**
 * Documents every input field consumed during evidence computation.
 *
 * Used by the AI explanation layer to understand what data is available and
 * how reliable it is, enabling calibrated language ("profil verisi eksiksiz"
 * vs. "dil verisi eksik olduğundan bu tahmindir").
 */
export interface EvidenceSource {
  /** Dot-path to the input field, e.g. "vector.languages[0].cefr_level" */
  field: string;
  /** The actual value read from that field, as a string */
  value: string;
  data_quality: DataQuality;
  /** IDs of dimensions or signals that consumed this source */
  consumed_by: string[];
}

/**
 * Pre-resolved explanation strings for each context.
 *
 * The "resolved" field is deterministic and safe to render immediately.
 * The "template" + "variables" fields are for LLM augmentation:
 * pass them as grounding context so the LLM elaborates without hallucinating.
 *
 * HALLUCINATION PREVENTION RULE: LLMs must only use values from "variables"
 * when generating elaborations.  They must not introduce facts not present here.
 */
export interface ExplanationTemplate {
  context: ExplanationContext;
  /**
   * Fill-in-blank string with {{placeholder}} markers.
   * Safe to pass to an LLM as a grounding constraint.
   */
  template: string;
  /**
   * Fully resolved string — usable immediately without LLM.
   * Render this when LLM is unavailable or too slow.
   */
  resolved: string;
  /** Key-value pairs that filled the template placeholders */
  variables: Record<string, string>;
}

/**
 * Snapshot of the student profile state at the moment of evidence computation.
 *
 * Stored here so a cached EvidenceObject can be invalidated when the profile
 * changes, and so audit logs / PDF reports capture what was true at the time.
 * No PII — stores only booleans, counts, and anonymised summaries.
 */
export interface ProfileSnapshot {
  gpa_provided:        boolean;
  gpa_value:           number | null;
  budget_provided:     boolean;
  budget_usd:          number | null;
  language_count:      number;
  primary_language:    { code: string; cefr: string } | null;
  assessments:         { riasec: boolean; big5: boolean; mpq: boolean };
  top_riasec_codes:    string[];
  curriculum_type:     string | null;
  has_prior_apps:      boolean;
  scholarship_need:    string | null;
}

/**
 * Snapshot of the program at the moment of evidence computation.
 * Mirrors the fields of ProgramMatchResult we actually used.
 */
export interface ProgramSnapshot {
  university_name:          string;
  program_name:             string;
  country:                  string;
  city:                     string;
  language_of_instruction:  string;
  gross_tuition_usd:        number;
  net_tuition_usd:          number;
  monthly_living_cost_usd:  number;
  total_annual_cost_usd:    number;
  is_dual_degree:           boolean;
  requires_portfolio:       boolean;
  scholarships_awarded:     string[];
  remediation_step_count:   number;
  application_status:       string;
}

// ─── Root Evidence Object ─────────────────────────────────────────────────────

/**
 * EvidenceObject — the canonical recommendation evidence container.
 *
 * One instance per (program × student) pair.  Build with buildEvidence().
 * Consume by destructuring or passing to sub-components as a single prop.
 *
 * @example
 *   const ev = buildEvidence(result, vector, rank);
 *   // UI
 *   <ConfidenceBadge level={ev.confidence_level} score={ev.confidence_score} signals={ev.confidence_signals} />
 *   // LLM grounding
 *   const prompt = buildLLMPrompt(ev.explanation_templates, ev.evidence_sources);
 */
export interface EvidenceObject {
  /** Unique, URL-safe identifier: "{university-slug}_{program-slug}" */
  recommendation_id: string;
  schema_version: typeof EVIDENCE_SCHEMA_VERSION;
  /** ISO 8601 timestamp — lets consumers detect staleness */
  generated_at: string;
  /** 1-based rank within the result set this evidence was built from */
  rank: number;

  // ── Core scores ────────────────────────────────────────────────────────
  /** Backend-computed match score: 0–100. Not derived here — read directly. */
  overall_match_score: number;
  /**
   * Frontend-computed confidence score: 0–80.
   * Measures certainty of the recommendation, NOT match strength.
   * These are independent concepts — see confidence_level for UX label.
   */
  confidence_score: number;
  confidence_level: ConfidenceLevel;

  // ── Signal analysis ────────────────────────────────────────────────────
  /** All signals, sorted: positive first (desc strength), then negative. */
  all_signals: MatchingSignal[];
  /** Top positive signals supporting this recommendation (max 5) */
  strongest_matching_signals: MatchingSignal[];
  /** Signals with low strength or negative polarity (max 5) */
  weakest_matching_signals: MatchingSignal[];
  /** Signals consumed specifically by the confidence calculation */
  confidence_signals: MatchingSignal[];

  // ── Canonical dimension scores ─────────────────────────────────────────
  /** All 8 canonical dimensions, keyed by DimensionId for O(1) lookup */
  matching_dimensions: Record<DimensionId, DimensionScore>;

  // ── Limiting factors ───────────────────────────────────────────────────
  /** Factors that reduce fit — sorted: blocking → significant → minor */
  limiting_factors: LimitingFactor[];

  // ── Actions ────────────────────────────────────────────────────────────
  /** Concrete next steps, sorted by priority */
  recommended_actions: RecommendedAction[];

  // ── Improvement opportunities ──────────────────────────────────────────
  /** How this program's recommendation changes under simulated improvements */
  estimated_improvement_opportunities: ImprovementOpportunity[];

  // ── Evidence sources ───────────────────────────────────────────────────
  /** Every input field consumed, with data quality rating */
  evidence_sources: EvidenceSource[];

  // ── Explanation templates ──────────────────────────────────────────────
  /**
   * Pre-resolved explanation strings for each context.
   * Keyed by ExplanationContext for O(1) lookup.
   */
  explanation_templates: Partial<Record<ExplanationContext, ExplanationTemplate>>;

  // ── Snapshots ──────────────────────────────────────────────────────────
  /** Frozen profile state at computation time */
  profile_snapshot: ProfileSnapshot;
  /** Frozen program state at computation time */
  program_snapshot: ProgramSnapshot;
}

// ─── Constants ────────────────────────────────────────────────────────────────

const CEFR_ORDER = ["A1", "A2", "B1", "B2", "C1", "C2"] as const;
type CEFRLevel = (typeof CEFR_ORDER)[number];

const CEFR_LABELS: Record<string, string> = {
  A1: "Başlangıç (A1)", A2: "Temel (A2)", B1: "Orta-Alt (B1)",
  B2: "Orta-Üst (B2)", C1: "İleri (C1)", C2: "Ustalık (C2)",
};

/** Countries with strong graduate employment markets for international students */
const STRONG_MARKET_COUNTRIES = new Set(["DE", "NL", "CH", "GB", "SE", "DK", "AT", "BE"]);

/** University name fragments (lowercase) that indicate high-prestige institutions */
const PRESTIGE_FRAGMENTS = [
  "tu munich", "technical university of munich", "eth zurich", "eth zürich",
  "imperial college", "ucl", "university college london", "king's college",
  "london school of economics", "lse", "politecnico di milano", "tu delft",
  "ku leuven", "bocconi", "sciences po", "university of warwick",
  "university of bristol", "university of edinburgh", "university of manchester",
  "rwth aachen", "lmu munich", "ludwig-maximilian", "heidelberg university",
  "freie universität berlin", "humboldt-universität", "trinity college dublin",
  "university of amsterdam", "leiden university", "erasmus university",
  "university of zurich", "epfl",
];

/** Canonical dimension weights — must sum to 1.0 */
const DIMENSION_WEIGHTS: Record<DimensionId, number> = {
  career:        0.22,
  academic:      0.18,
  admission:     0.18,
  financial:     0.15,
  language:      0.12,
  lifestyle:     0.08,
  employability: 0.04,
  international: 0.03,
};

// ─── Private helpers ──────────────────────────────────────────────────────────

function slugify(s: string): string {
  return s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

function clamp(n: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, Math.round(n)));
}

function cefrRank(level: string): number {
  return CEFR_ORDER.indexOf(level.toUpperCase() as CEFRLevel);
}

function studentCEFR(vector: StudentVectorInput, langCode: string): string | null {
  return vector.languages.find(
    l => l.language_code.toUpperCase() === langCode.toUpperCase()
  )?.cefr_level ?? null;
}

function isPrestige(universityName: string): boolean {
  const lower = universityName.toLowerCase();
  return PRESTIGE_FRAGMENTS.some(f => lower.includes(f));
}

function allEqual(vals: number[], target: number): boolean {
  return vals.every(v => v === target);
}

function isRIASECAssessed(v: StudentVectorInput): boolean {
  return !allEqual([v.realistic, v.investigative, v.artistic, v.social, v.enterprising, v.conventional], 50);
}
function isBig5Assessed(v: StudentVectorInput): boolean {
  return !allEqual([v.openness, v.conscientiousness, v.extraversion, v.agreeableness, v.emotional_stability], 50);
}
function isMPQAssessed(v: StudentVectorInput): boolean {
  return !allEqual([v.flexibility, v.cultural_empathy, v.social_initiative, v.open_mindedness, v.emotional_stability_mpq, v.transition_safety], 50);
}

function topRIASEC(v: StudentVectorInput, n = 2): string[] {
  return (["R","I","A","S","E","C"] as const)
    .map(c => ({ c, val: (v as unknown as Record<string, number>)[
      { R:"realistic", I:"investigative", A:"artistic", S:"social", E:"enterprising", C:"conventional" }[c]
    ] }))
    .sort((a, b) => b.val - a.val)
    .slice(0, n)
    .map(x => x.c);
}

function autoScholarships(r: ProgramMatchResult): string[] {
  return r.scholarships_awarded.filter(s => !s.startsWith("🏅"));
}

const GPA_RE       = /\b(gpa|grade|not ortalaması|akademik not|transcript|puan|akademik ortalama)\b/i;
const LANG_RE      = /\b(dil|language|english|ielts|toefl|ingilizce|dil yeterliliği)\b/i;
const PORTFOLIO_RE = /\b(portfolio|portfolyo|creative|design work|sanatsal)\b/i;
const MATH_RE      = /\b(math|calculus|matematik|algebra|quantitative)\b/i;

// ─── Signal builders ──────────────────────────────────────────────────────────

function buildSignals(
  r: ProgramMatchResult,
  v: StudentVectorInput | undefined
): MatchingSignal[] {
  const signals: MatchingSignal[] = [];

  // ── Language signals ─────────────────────────────────────────────────────
  const instrLang = r.language_of_instruction?.toUpperCase() ?? "";
  const isEN = /^EN(GLISH)?$/.test(instrLang);
  const isDE = /^DE(UTSCH)?$/.test(instrLang);
  const isFR = /^FR(ANÇAIS)?$/.test(instrLang);

  if (v) {
    const enLevel = studentCEFR(v, "en");
    const enRank  = enLevel ? cefrRank(enLevel) : -1;
    const b2Rank  = cefrRank("B2");

    if (isEN) {
      if (enRank >= b2Rank) {
        signals.push({
          id: "language_en_b2_met",
          label: `İngilizce yeterliliği karşılandı (${enLevel})`,
          category: "language",
          polarity: "positive",
          strength: 70 + (enRank - b2Rank) * 10,
          evidence: `Öğrenci: ${enLevel ?? "—"} · Program: B2 gereksinimi`,
          source_fields: ["vector.languages[].cefr_level", "result.language_of_instruction"],
        });
      } else {
        signals.push({
          id: "language_en_b2_not_met",
          label: `İngilizce B2 gereksinimi karşılanmıyor${enLevel ? ` (mevcut: ${enLevel})` : ""}`,
          category: "language",
          polarity: "negative",
          strength: enLevel ? 60 + (b2Rank - enRank) * 10 : 80,
          evidence: `Öğrenci: ${enLevel ?? "Belirtilmemiş"} · Program: B2 gereksinimi`,
          source_fields: ["vector.languages[].cefr_level", "result.language_of_instruction"],
        });
      }
    }

    if (isDE) {
      const deLevel = studentCEFR(v, "de");
      const deRank  = deLevel ? cefrRank(deLevel) : -1;
      if (deRank >= b2Rank) {
        signals.push({
          id: "language_de_met",
          label: `Almanca yeterliliği karşılandı (${deLevel})`,
          category: "language", polarity: "positive",
          strength: 75,
          evidence: `Öğrenci: ${deLevel} · Program dili: Almanca`,
          source_fields: ["vector.languages[].cefr_level"],
        });
      } else {
        signals.push({
          id: "language_de_not_met",
          label: `Almanca yeterliliği eksik${deLevel ? ` (mevcut: ${deLevel})` : ""}`,
          category: "language", polarity: "negative",
          strength: deLevel ? 55 : 75,
          evidence: `Öğrenci: ${deLevel ?? "Yok"} · Program dili: Almanca`,
          source_fields: ["vector.languages[].cefr_level"],
        });
      }
    }
  } else {
    if (isEN || isDE || isFR) {
      signals.push({
        id: "language_unknown",
        label: "Dil yeterliliği bilinmiyor — profil eksik",
        category: "language", polarity: "neutral", strength: 30,
        evidence: `Program dili: ${instrLang} · Öğrenci verisi yok`,
        source_fields: [],
      });
    }
  }

  // ── Financial signals ─────────────────────────────────────────────────────
  if (v && v.max_annual_budget_usd > 0) {
    const ratio = r.total_annual_cost_usd / v.max_annual_budget_usd;
    if (r.net_tuition_usd === 0) {
      signals.push({
        id: "financial_free_tuition",
        label: "Ücretsiz eğitim",
        category: "financial", polarity: "positive", strength: 95,
        evidence: "net_tuition_usd = $0",
        source_fields: ["result.net_tuition_usd"],
      });
    } else if (ratio <= 0.75) {
      signals.push({
        id: "financial_well_within_budget",
        label: `Bütçe içinde — toplam maliyet bütçenin %${Math.round(ratio * 100)}'i`,
        category: "financial", polarity: "positive", strength: 80,
        evidence: `Toplam: $${r.total_annual_cost_usd.toLocaleString()} / Bütçe: $${v.max_annual_budget_usd.toLocaleString()}`,
        source_fields: ["result.total_annual_cost_usd", "vector.max_annual_budget_usd"],
      });
    } else if (ratio <= 1.0) {
      signals.push({
        id: "financial_tight_budget",
        label: `Bütçe sınırında — toplam maliyet bütçenin %${Math.round(ratio * 100)}'i`,
        category: "financial", polarity: "neutral", strength: 50,
        evidence: `Toplam: $${r.total_annual_cost_usd.toLocaleString()} / Bütçe: $${v.max_annual_budget_usd.toLocaleString()}`,
        source_fields: ["result.total_annual_cost_usd", "vector.max_annual_budget_usd"],
      });
    } else {
      const excess = r.total_annual_cost_usd - v.max_annual_budget_usd;
      signals.push({
        id: "financial_over_budget",
        label: `Bütçe aşıldı — $${excess.toLocaleString()} fazla`,
        category: "financial", polarity: "negative",
        strength: clamp(40 + (ratio - 1) * 60, 40, 90),
        evidence: `Toplam: $${r.total_annual_cost_usd.toLocaleString()} / Bütçe: $${v.max_annual_budget_usd.toLocaleString()}`,
        source_fields: ["result.total_annual_cost_usd", "vector.max_annual_budget_usd"],
      });
    }
  }

  // ── Scholarship signals ───────────────────────────────────────────────────
  const schol = autoScholarships(r);
  if (schol.length > 0) {
    signals.push({
      id: "scholarship_awarded",
      label: `${schol.length} otomatik burs uygulandı`,
      category: "financial", polarity: "positive", strength: 70,
      evidence: schol.join(", "),
      source_fields: ["result.scholarships_awarded"],
    });
  }
  if (v?.scholarship_need_level === "ESSENTIAL" && schol.length === 0) {
    signals.push({
      id: "scholarship_need_unmet",
      label: "Burs ihtiyacı 'zorunlu' — bu program için burs tespit edilmedi",
      category: "financial", polarity: "negative", strength: 65,
      evidence: `scholarship_need_level = ESSENTIAL, scholarships_awarded = []`,
      source_fields: ["vector.scholarship_need_level", "result.scholarships_awarded"],
    });
  }

  // ── Academic / remediation signals ───────────────────────────────────────
  if (r.remediation_steps.length === 0) {
    signals.push({
      id: "no_remediation",
      label: "Doğrudan başvurulabilir — ek hazırlık gerekmiyor",
      category: "academic", polarity: "positive", strength: 85,
      evidence: "remediation_steps = []",
      source_fields: ["result.remediation_steps"],
    });
  } else {
    const gpaSteps  = r.remediation_steps.filter(s => GPA_RE.test(s));
    const langSteps = r.remediation_steps.filter(s => LANG_RE.test(s));
    const portSteps = r.remediation_steps.filter(s => PORTFOLIO_RE.test(s));
    const mathSteps = r.remediation_steps.filter(s => MATH_RE.test(s));
    const otherSteps = r.remediation_steps.filter(
      s => !GPA_RE.test(s) && !LANG_RE.test(s) && !PORTFOLIO_RE.test(s) && !MATH_RE.test(s)
    );

    if (gpaSteps.length > 0) {
      signals.push({
        id: "gpa_gap",
        label: "GPA / not ortalaması gereksinimi karşılanmıyor",
        category: "academic", polarity: "negative", strength: 60,
        evidence: gpaSteps.join(" | "),
        source_fields: ["result.remediation_steps", "vector.gpa_unweighted"],
      });
    }
    if (langSteps.length > 0 && !isEN && !isDE) {
      signals.push({
        id: "language_remediation",
        label: "Dil gereksinimi: ek belge veya sınav gerekebilir",
        category: "language", polarity: "negative", strength: 55,
        evidence: langSteps.join(" | "),
        source_fields: ["result.remediation_steps"],
      });
    }
    if (mathSteps.length > 0) {
      signals.push({
        id: "math_gap",
        label: "Matematik / sayısal ön koşul eksikliği",
        category: "academic", polarity: "negative", strength: 50,
        evidence: mathSteps.join(" | "),
        source_fields: ["result.remediation_steps"],
      });
    }
    if (otherSteps.length > 0) {
      signals.push({
        id: "other_remediation",
        label: `${otherSteps.length} ek gereksinim mevcut`,
        category: "academic", polarity: "negative",
        strength: clamp(30 + otherSteps.length * 10, 30, 70),
        evidence: otherSteps.join(" | "),
        source_fields: ["result.remediation_steps"],
      });
    }
    if (portSteps.length > 0 || r.requires_portfolio) {
      signals.push({
        id: "portfolio_required",
        label: "Portfolyo sunumu gerekiyor",
        category: "program", polarity: "negative", strength: 55,
        evidence: portSteps.join(" | ") || "requires_portfolio = true",
        source_fields: ["result.requires_portfolio", "result.remediation_steps"],
      });
    }
  }

  // ── Assessment signals ────────────────────────────────────────────────────
  if (v) {
    if (isRIASECAssessed(v)) {
      signals.push({
        id: "riasec_assessed",
        label: "RIASEC mesleki ilgi profili değerlendirildi",
        category: "assessment", polarity: "positive", strength: 75,
        evidence: `R:${v.realistic} I:${v.investigative} A:${v.artistic} S:${v.social} E:${v.enterprising} C:${v.conventional}`,
        source_fields: ["vector.realistic","vector.investigative","vector.artistic","vector.social","vector.enterprising","vector.conventional"],
      });
    } else {
      signals.push({
        id: "riasec_unassessed",
        label: "RIASEC değerlendirmesi tamamlanmamış",
        category: "assessment", polarity: "negative", strength: 50,
        evidence: "Tüm RIASEC değerleri varsayılan 50'de",
        source_fields: ["vector.realistic","vector.investigative","vector.artistic","vector.social","vector.enterprising","vector.conventional"],
      });
    }
    if (isBig5Assessed(v)) {
      signals.push({
        id: "big5_assessed",
        label: "Big Five kişilik profili değerlendirildi",
        category: "assessment", polarity: "positive", strength: 70,
        evidence: `O:${v.openness} C:${v.conscientiousness} E:${v.extraversion} A:${v.agreeableness} N:${v.emotional_stability}`,
        source_fields: ["vector.openness","vector.conscientiousness","vector.extraversion","vector.agreeableness","vector.emotional_stability"],
      });
    } else {
      signals.push({
        id: "big5_unassessed",
        label: "Big Five kişilik değerlendirmesi eksik",
        category: "assessment", polarity: "negative", strength: 45,
        evidence: "Tüm Big Five değerleri varsayılan 50'de",
        source_fields: ["vector.openness","vector.conscientiousness","vector.extraversion","vector.agreeableness","vector.emotional_stability"],
      });
    }
    if (isMPQAssessed(v)) {
      signals.push({
        id: "mpq_assessed",
        label: "MPQ-40 kültürel uyum profili değerlendirildi",
        category: "assessment", polarity: "positive", strength: 68,
        evidence: `FlexB:${v.flexibility} CultEmp:${v.cultural_empathy} SocInit:${v.social_initiative}`,
        source_fields: ["vector.flexibility","vector.cultural_empathy","vector.social_initiative","vector.open_mindedness","vector.emotional_stability_mpq","vector.transition_safety"],
      });
    } else {
      signals.push({
        id: "mpq_unassessed",
        label: "MPQ-40 kültürel uyum değerlendirmesi eksik",
        category: "assessment", polarity: "negative", strength: 42,
        evidence: "Tüm MPQ değerleri varsayılan 50'de",
        source_fields: ["vector.flexibility","vector.cultural_empathy","vector.social_initiative","vector.open_mindedness","vector.emotional_stability_mpq","vector.transition_safety"],
      });
    }
  }

  // ── Program-specific signals ──────────────────────────────────────────────
  if (r.is_dual_degree) {
    signals.push({
      id: "dual_degree",
      label: "Çift diploma — iki ülkede geçerli uluslararası derece",
      category: "program", polarity: "positive", strength: 72,
      evidence: "is_dual_degree = true",
      source_fields: ["result.is_dual_degree"],
    });
  }
  if (isPrestige(r.university_name)) {
    signals.push({
      id: "prestige_institution",
      label: "Prestijli üniversite — güçlü mezun ağı ve işveren tanınırlığı",
      category: "program", polarity: "positive", strength: 65,
      evidence: `university_name = "${r.university_name}"`,
      source_fields: ["result.university_name"],
    });
  }
  if (STRONG_MARKET_COUNTRIES.has(r.country?.toUpperCase())) {
    signals.push({
      id: "strong_employment_market",
      label: `${r.country} — uluslararası mezunlar için güçlü istihdam piyasası`,
      category: "program", polarity: "positive", strength: 60,
      evidence: `country = "${r.country}"`,
      source_fields: ["result.country"],
    });
  }
  if (r.monthly_living_cost_usd > 1500) {
    signals.push({
      id: "high_living_cost",
      label: `Yüksek yaşam maliyeti — $${r.monthly_living_cost_usd.toLocaleString()}/ay`,
      category: "financial", polarity: "negative", strength: 45,
      evidence: `monthly_living_cost_usd = ${r.monthly_living_cost_usd}`,
      source_fields: ["result.monthly_living_cost_usd"],
    });
  }

  return signals;
}

// ─── Dimension score builders ─────────────────────────────────────────────────

function buildDimensions(
  r:       ProgramMatchResult,
  v:       StudentVectorInput | undefined,
  signals: MatchingSignal[],
): Record<DimensionId, DimensionScore> {
  const base = r.match_score;
  const remCount  = r.remediation_steps.length;
  const pres      = isPrestige(r.university_name);
  const schol     = autoScholarships(r);
  const instrLang = r.language_of_instruction?.toUpperCase() ?? "";
  const isEN      = /^EN(GLISH)?$/.test(instrLang);
  const isDE      = /^DE(UTSCH)?$/.test(instrLang);

  // ── career ────────────────────────────────────────────────────────────────
  let careerScore = base;
  const langMetForCareer = v
    ? (isEN ? (cefrRank(studentCEFR(v, "en") ?? "A1") >= cefrRank("B2")) : true)
    : true;
  if (!langMetForCareer) careerScore -= 8;
  if (remCount >= 2)     careerScore -= remCount * 4;
  if (base >= 75)        careerScore += 5;
  const riasecAssessed = v ? isRIASECAssessed(v) : false;
  const careerDQ: DataQuality = riasecAssessed ? "complete" : "inferred";
  const career: DimensionScore = {
    id: "career", score: clamp(careerScore, 30, 98), weight: DIMENSION_WEIGHTS.career,
    data_quality: careerDQ,
    contributing_signal_ids: signals.filter(s => s.category === "career" || s.id.startsWith("riasec")).map(s => s.id),
    explanation: (() => {
      // Prefer S1 from backend stage_scores for traceable career explanation
      const s1Score = (r.stage_scores as Record<string, number> | undefined)?.["S1"] ?? null;
      if (riasecAssessed) {
        const riasecCode = topRIASEC(v!).join("");
        return s1Score !== null
          ? `RIASEC kodu ${riasecCode} — kariyer uyumu S1: ${s1Score.toFixed(0)}/100`
          : `RIASEC profili değerlendirildi (${riasecCode}) — kariyer uyumu hesaplandı`;
      }
      return "RIASEC değerlendirmesi eksik — kariyer uyumu eşleşme skoru baz alınarak tahmin edildi";
    })(),
    data_points: (() => {
      const s1Score = (r.stage_scores as Record<string, number> | undefined)?.["S1"] ?? null;
      return [`S1=${s1Score ?? base}`, `riasec=${v && isRIASECAssessed(v) ? topRIASEC(v).join("") : "none"}`, `lang_met=${langMetForCareer}`, `rem_count=${remCount}`];
    })(),
  };

  // ── academic ──────────────────────────────────────────────────────────────
  const gpaSteps     = r.remediation_steps.filter(s => GPA_RE.test(s)).length;
  const mathSteps    = r.remediation_steps.filter(s => MATH_RE.test(s)).length;
  const acScore      = clamp(92 - gpaSteps * 20 - mathSteps * 12 - (remCount - gpaSteps - mathSteps) * 4, 35, 95);
  const gpaProvided  = v ? v.gpa_unweighted > 0 : false;
  const academic: DimensionScore = {
    id: "academic", score: acScore, weight: DIMENSION_WEIGHTS.academic,
    data_quality: gpaProvided ? "complete" : "partial",
    contributing_signal_ids: signals.filter(s => s.id === "gpa_gap" || s.id === "math_gap" || s.id === "no_remediation" || s.id === "other_remediation").map(s => s.id),
    explanation: gpaSteps > 0
      ? `GPA gereksinimi karşılanmıyor — hazırlık gerekli`
      : mathSteps > 0
      ? "Matematik ön koşul eksikliği tespit edildi"
      : "Akademik gereksinimler karşılandı",
    data_points: [`gpa_unweighted=${v?.gpa_unweighted ?? "—"}`, `gpa_steps=${gpaSteps}`, `math_steps=${mathSteps}`],
  };

  // ── language ──────────────────────────────────────────────────────────────
  const CEFR_SCORES: Record<number, number> = {0: 15, 1: 30, 2: 52, 3: 78, 4: 90, 5: 100};
  let langScore = 52; // default B1 baseline when unknown
  let langDQ: DataQuality = "missing";
  let langExpl = "Dil verisi belirtilmemiş";
  const langDataPoints: string[] = [];

  if (v) {
    const code    = isEN ? "en" : isDE ? "de" : null;
    const stuLvl  = code ? studentCEFR(v, code) : null;
    const stuRank = stuLvl ? cefrRank(stuLvl) : -1;
    if (stuLvl && stuRank >= 0) {
      langScore = CEFR_SCORES[stuRank] ?? 52;
      langDQ    = "complete";
      langExpl  = stuRank >= cefrRank("B2")
        ? `${CEFR_LABELS[stuLvl] ?? stuLvl} — program gereksinimine uygun`
        : `${CEFR_LABELS[stuLvl] ?? stuLvl} — gereksinim altında`;
      langDataPoints.push(`student_${(code ?? "").toUpperCase()}=${stuLvl}`, `program_lang=${instrLang}`);
    } else if (code) {
      langScore = 20; langDQ = "missing";
      langExpl  = `${code.toUpperCase()} verisi belirtilmemiş`;
      langDataPoints.push(`student_${code.toUpperCase()}=null`, `program_lang=${instrLang}`);
    } else {
      langScore = 60; langDQ = "inferred";
      langExpl  = `Program dili ${instrLang} — öğrenci veri eşleşmesi yok`;
    }
  }
  const language: DimensionScore = {
    id: "language", score: clamp(langScore, 10, 100), weight: DIMENSION_WEIGHTS.language,
    data_quality: langDQ,
    contributing_signal_ids: signals.filter(s => s.category === "language").map(s => s.id),
    explanation: langExpl,
    data_points: langDataPoints,
  };

  // ── financial ─────────────────────────────────────────────────────────────
  let finScore = 72;
  let finDQ: DataQuality = "inferred";
  let finExpl = "Bütçe verisi yok — finansal uyum tahmin ediliyor";
  const finDataPoints: string[] = [];

  if (r.net_tuition_usd === 0) {
    finScore = 95; finDQ = "complete"; finExpl = "Ücretsiz eğitim";
  } else if (v && v.max_annual_budget_usd > 0) {
    const ratio = r.total_annual_cost_usd / v.max_annual_budget_usd;
    finScore = ratio <= 0.70 ? 92
             : ratio <= 0.90 ? 82
             : ratio <= 1.00 ? 72
             : ratio <= 1.15 ? 57
             : clamp(Math.round(50 / ratio), 25, 55);
    finScore += schol.length * 5;
    finScore  = clamp(finScore, 25, 100);
    finDQ     = "complete";
    finExpl   = ratio <= 1.0
      ? `Toplam maliyet bütçenin %${Math.round(ratio*100)}'i`
      : `Bütçe $${(r.total_annual_cost_usd - v.max_annual_budget_usd).toLocaleString()} aşıldı`;
    finDataPoints.push(`total_annual_cost=${r.total_annual_cost_usd}`, `budget=${v.max_annual_budget_usd}`, `scholarships=${schol.length}`);
  } else {
    finScore = r.net_tuition_usd < 3000 ? 90
             : r.net_tuition_usd < 8000 ? 78
             : r.net_tuition_usd < 15000 ? 65
             : r.net_tuition_usd < 25000 ? 52 : 40;
    finDQ    = "partial";
    finExpl  = `Net öğrenim ücreti $${r.net_tuition_usd.toLocaleString()} — bütçe karşılaştırması yapılamıyor`;
    finDataPoints.push(`net_tuition=${r.net_tuition_usd}`);
  }
  const financial: DimensionScore = {
    id: "financial", score: finScore, weight: DIMENSION_WEIGHTS.financial,
    data_quality: finDQ,
    contributing_signal_ids: signals.filter(s => s.category === "financial").map(s => s.id),
    explanation: finExpl,
    data_points: finDataPoints,
  };

  // ── lifestyle ─────────────────────────────────────────────────────────────
  let lifeScore = base * 0.88;
  if (r.monthly_living_cost_usd < 900)  lifeScore += 8;
  if (r.monthly_living_cost_usd > 1600) lifeScore -= 10;
  if (r.is_dual_degree)  lifeScore += 6;
  const mpqAssessed = v ? isMPQAssessed(v) : false;
  let lifeDQ: DataQuality = "inferred";
  if (mpqAssessed && v) {
    const mpqAvg = (v.cultural_empathy + v.open_mindedness + v.transition_safety) / 3;
    lifeScore = base * 0.55 + mpqAvg * 0.45;
    if (r.monthly_living_cost_usd < 900)  lifeScore += 8;
    if (r.monthly_living_cost_usd > 1600) lifeScore -= 10;
    lifeDQ = "complete";
  }
  const lifestyle: DimensionScore = {
    id: "lifestyle", score: clamp(lifeScore, 30, 95), weight: DIMENSION_WEIGHTS.lifestyle,
    data_quality: lifeDQ,
    contributing_signal_ids: signals.filter(s => s.id === "high_living_cost" || s.id === "dual_degree" || s.id === "mpq_assessed").map(s => s.id),
    explanation: mpqAssessed
      ? `MPQ-40 kültürel uyum + yaşam maliyeti baz alındı ($${r.monthly_living_cost_usd.toLocaleString()}/ay)`
      : `Yaşam maliyeti baz alındı ($${r.monthly_living_cost_usd.toLocaleString()}/ay) — MPQ verisi eksik`,
    data_points: [`monthly_living=${r.monthly_living_cost_usd}`, `dual_degree=${r.is_dual_degree}`, `mpq_assessed=${mpqAssessed}`],
  };

  // ── employability ─────────────────────────────────────────────────────────
  let empScore = base * 0.82;
  if (pres)                                         empScore += 12;
  if (STRONG_MARKET_COUNTRIES.has(r.country?.toUpperCase())) empScore += 8;
  if (isEN)                                         empScore += 5;
  const employability: DimensionScore = {
    id: "employability", score: clamp(empScore, 30, 98), weight: DIMENSION_WEIGHTS.employability,
    data_quality: "inferred",
    contributing_signal_ids: signals.filter(s => s.id === "prestige_institution" || s.id === "strong_employment_market").map(s => s.id),
    explanation: `${pres ? "Prestijli üniversite" : "Standart üniversite"} · ${r.country} iş piyasası${STRONG_MARKET_COUNTRIES.has(r.country?.toUpperCase()) ? " (güçlü)" : ""}`,
    data_points: [`prestige=${pres}`, `country=${r.country}`, `en_medium=${isEN}`],
  };

  // ── international ─────────────────────────────────────────────────────────
  let intlScore = 5;
  if (r.country !== "TR")    intlScore += 45;
  if (isEN)                  intlScore += 20;
  if (r.is_dual_degree)      intlScore += 18;
  if (pres)                  intlScore += 10;
  const international: DimensionScore = {
    id: "international", score: clamp(intlScore, 5, 100), weight: DIMENSION_WEIGHTS.international,
    data_quality: "complete",
    contributing_signal_ids: signals.filter(s => s.id === "dual_degree" || s.id === "prestige_institution").map(s => s.id),
    explanation: r.is_dual_degree
      ? "Çift diploma + uluslararası kampüs ortamı"
      : r.country !== "TR"
      ? `${r.country}'de uluslararası eğitim ortamı`
      : "Yerel program — uluslararası deneyim sınırlı",
    data_points: [`country=${r.country}`, `dual_degree=${r.is_dual_degree}`, `en_medium=${isEN}`, `prestige=${pres}`],
  };

  // ── admission ─────────────────────────────────────────────────────────────
  let admScore = base * 0.90;
  admScore -= remCount * 12;
  if (r.requires_portfolio) admScore -= 10;
  if (pres)                 admScore -= 12;
  const enMetForAdm = v && isEN
    ? (cefrRank(studentCEFR(v, "en") ?? "A1") >= cefrRank("B2"))
    : true;
  if (enMetForAdm) admScore += 8;
  const admission: DimensionScore = {
    id: "admission", score: clamp(admScore, 25, 92), weight: DIMENSION_WEIGHTS.admission,
    data_quality: remCount === 0 ? "complete" : "partial",
    contributing_signal_ids: signals.filter(s => ["no_remediation","gpa_gap","portfolio_required","language_en_b2_not_met","prestige_institution"].includes(s.id)).map(s => s.id),
    explanation: remCount === 0
      ? "Doğrudan başvuru — tüm giriş koşulları karşılandı"
      : `${remCount} hazırlık adımı gerekiyor — kabul olasılığı düşüyor`,
    data_points: [`rem_count=${remCount}`, `requires_portfolio=${r.requires_portfolio}`, `prestige=${pres}`, `lang_met=${enMetForAdm}`],
  };

  return { career, academic, language, financial, lifestyle, employability, international, admission };
}

// ─── Limiting factor builder ──────────────────────────────────────────────────

function buildLimitingFactors(
  r:           ProgramMatchResult,
  v:           StudentVectorInput | undefined,
  allResults:  ProgramMatchResult[],
): LimitingFactor[] {
  const factors: LimitingFactor[] = [];
  const instrLang = r.language_of_instruction?.toUpperCase() ?? "";
  const isEN = /^EN(GLISH)?$/.test(instrLang);

  // Language gap
  if (v && isEN) {
    const enLevel = studentCEFR(v, "en");
    if (!enLevel || cefrRank(enLevel) < cefrRank("B2")) {
      const affected = allResults.filter(x => /^EN(GLISH)?$/i.test(x.language_of_instruction) && x.remediation_steps.some(s => LANG_RE.test(s))).length;
      factors.push({
        id: "lang_en_gap",
        label: "İngilizce B2 gereksinimi karşılanmıyor",
        severity: "blocking",
        category: "language",
        current_value: enLevel ? `${CEFR_LABELS[enLevel] ?? enLevel}` : "Belirtilmemiş",
        required_value: "B2 veya üzeri",
        gap_description: enLevel
          ? `${cefrRank("B2") - cefrRank(enLevel)} CEFR seviyesi eksik`
          : "İngilizce dil yeterliliği profilde tanımlanmamış",
        programs_affected_count: affected,
        resolved_by_action_id: "action_english_b2",
      });
    }
  }

  // GPA gap
  if (r.remediation_steps.some(s => GPA_RE.test(s))) {
    const affected = allResults.filter(x => x.remediation_steps.some(s => GPA_RE.test(s))).length;
    factors.push({
      id: "gpa_gap",
      label: "GPA / not ortalaması gereksinimi",
      severity: r.remediation_steps.length === 1 ? "blocking" : "significant",
      category: "academic",
      current_value: v?.gpa_unweighted ? `${v.gpa_unweighted.toFixed(1)} / 100` : "Belirtilmemiş",
      required_value: "Program minimum eşiği",
      gap_description: "Akademik not gereksinimi karşılanmıyor — remediation adımı gerekli",
      programs_affected_count: affected,
      resolved_by_action_id: "action_gpa_boost",
    });
  }

  // Portfolio gap
  if (r.requires_portfolio) {
    const affected = allResults.filter(x => x.requires_portfolio).length;
    factors.push({
      id: "portfolio_gap",
      label: "Portfolyo gereksinimi",
      severity: r.remediation_steps.length <= 1 ? "blocking" : "significant",
      category: "program",
      current_value: "Portfolyo belirtilmemiş",
      required_value: "Yaratıcı çalışma portfolyosu",
      gap_description: "Program başvurusu için portfolyo sunumu zorunlu",
      programs_affected_count: affected,
      resolved_by_action_id: "action_portfolio_prep",
    });
  }

  // Budget gap
  if (v && v.max_annual_budget_usd > 0 && r.total_annual_cost_usd > v.max_annual_budget_usd) {
    const excess   = r.total_annual_cost_usd - v.max_annual_budget_usd;
    const affected = allResults.filter(x => v && x.total_annual_cost_usd > v.max_annual_budget_usd).length;
    factors.push({
      id: "budget_gap",
      label: `Bütçe $${excess.toLocaleString()} aşıldı`,
      severity: excess > 10000 ? "blocking" : "significant",
      category: "financial",
      current_value: `$${v.max_annual_budget_usd.toLocaleString()} / yıl`,
      required_value: `$${r.total_annual_cost_usd.toLocaleString()} / yıl`,
      gap_description: `Yıllık toplam maliyet bütçeyi $${excess.toLocaleString()} aşıyor`,
      programs_affected_count: affected,
      resolved_by_action_id: "action_budget_increase",
    });
  }

  // Missing assessments
  if (v) {
    const missing = [
      !isRIASECAssessed(v) && "RIASEC",
      !isBig5Assessed(v)   && "Big Five (OFFPP-37)",
      !isMPQAssessed(v)    && "MPQ-40",
    ].filter(Boolean) as string[];
    if (missing.length > 0) {
      factors.push({
        id: "assessment_gap",
        label: `${missing.length} psikometrik değerlendirme eksik`,
        severity: missing.length === 3 ? "significant" : "minor",
        category: "assessment",
        current_value: `${3 - missing.length}/3 batarya tamamlandı`,
        required_value: "3/3 batarya (tavsiye)",
        gap_description: `Eksik: ${missing.join(", ")} — Güven seviyesi düşük kalıyor`,
        programs_affected_count: allResults.length,
        resolved_by_action_id: "action_complete_assessments",
      });
    }
  }

  // Math gap
  if (r.remediation_steps.some(s => MATH_RE.test(s))) {
    const affected = allResults.filter(x => x.remediation_steps.some(s => MATH_RE.test(s))).length;
    factors.push({
      id: "math_gap",
      label: "Matematik / sayısal ön koşul eksikliği",
      severity: "significant",
      category: "academic",
      current_value: "Eksik",
      required_value: "Matematik / sayısal yeterlilik",
      gap_description: r.remediation_steps.find(s => MATH_RE.test(s)) ?? "Matematik ön koşul tamamlanmalı",
      programs_affected_count: affected,
      resolved_by_action_id: null,
    });
  }

  // Sort: blocking → significant → minor
  const sOrder = { blocking: 0, significant: 1, minor: 2 };
  return factors.sort((a, b) => sOrder[a.severity] - sOrder[b.severity]);
}

// ─── Recommended action builder ───────────────────────────────────────────────

function buildActions(factors: LimitingFactor[]): RecommendedAction[] {
  const actions: RecommendedAction[] = [];
  for (const f of factors) {
    if (f.id === "lang_en_gap") {
      actions.push({
        id: "action_english_b2",
        label: "İngilizce B2 düzeyine ulaş",
        priority: "high",
        effort_estimate: "6–18 ay",
        expected_benefit: `${f.programs_affected_count} İngilizce program daha erişilebilir hale gelir`,
        action_type: "language",
        resolves_factor_ids: ["lang_en_gap"],
      });
    }
    if (f.id === "gpa_gap") {
      actions.push({
        id: "action_gpa_boost",
        label: "Not ortalamasını artır",
        priority: f.severity === "blocking" ? "high" : "medium",
        effort_estimate: "1–2 dönem",
        expected_benefit: `${f.programs_affected_count} programın akademik gereksinimi karşılanır`,
        action_type: "academic",
        resolves_factor_ids: ["gpa_gap"],
      });
    }
    if (f.id === "portfolio_gap") {
      actions.push({
        id: "action_portfolio_prep",
        label: "Portfolyo hazırla",
        priority: f.severity === "blocking" ? "high" : "medium",
        effort_estimate: "2–6 ay",
        expected_benefit: `${f.programs_affected_count} portfolyo gerektiren programa başvuru mümkün olur`,
        action_type: "portfolio",
        resolves_factor_ids: ["portfolio_gap"],
      });
    }
    if (f.id === "budget_gap") {
      actions.push({
        id: "action_budget_increase",
        label: "Bütçeyi artır veya burs başvurusu yap",
        priority: f.severity === "blocking" ? "high" : "medium",
        effort_estimate: "3–12 ay",
        expected_benefit: `${f.programs_affected_count} bütçe-dışı program erişilebilir hale gelir`,
        action_type: "financial",
        resolves_factor_ids: ["budget_gap"],
      });
    }
    if (f.id === "assessment_gap") {
      actions.push({
        id: "action_complete_assessments",
        label: "Tüm psikometrik değerlendirmeleri tamamla",
        priority: "medium",
        effort_estimate: "90–120 dakika",
        expected_benefit: "Tüm önerilerin güven seviyesi yükselir; kariyer uyumu daha hassas hesaplanır",
        action_type: "assessment",
        resolves_factor_ids: ["assessment_gap"],
      });
    }
  }
  const pOrder = { high: 0, medium: 1, low: 2 };
  return actions.sort((a, b) => pOrder[a.priority] - pOrder[b.priority]);
}

// ─── Improvement opportunity builder ─────────────────────────────────────────

function buildOpportunities(
  r:       ProgramMatchResult,
  v:       StudentVectorInput | undefined,
  factors: LimitingFactor[],
): ImprovementOpportunity[] {
  const opps: ImprovementOpportunity[] = [];
  const factorIds = new Set(factors.map(f => f.id));

  if (factorIds.has("lang_en_gap") && v) {
    const enLevel   = studentCEFR(v, "en");
    const delta     = cefrRank("B2") - Math.max(0, enLevel ? cefrRank(enLevel) : -1);
    const timeEst   = delta <= 1 ? "3–6 ay" : delta === 2 ? "6–12 ay" : "10–18 ay";
    const onlyLang  = r.remediation_steps.filter(s => !LANG_RE.test(s)).length === 0;
    opps.push({
      id: "opp_english_b2",
      scenario_type: "english_b2",
      change_description: `${enLevel ?? "—"} → B2`,
      would_fully_unlock: onlyLang,
      factors_resolved: 1,
      estimated_score_delta: onlyLang ? 8 : 4,
      difficulty: delta <= 1 ? "low" : delta <= 2 ? "medium" : "high",
      effort_estimate: timeEst,
    });
  }

  if (factorIds.has("gpa_gap")) {
    const onlyGPA = r.remediation_steps.filter(s => !GPA_RE.test(s)).length === 0;
    opps.push({
      id: "opp_gpa_boost",
      scenario_type: "gpa_boost",
      change_description: v ? `${v.gpa_unweighted.toFixed(0)} → ${Math.min(90, Math.ceil(v.gpa_unweighted / 5) * 5 + 5)}` : "GPA artışı",
      would_fully_unlock: onlyGPA,
      factors_resolved: 1,
      estimated_score_delta: onlyGPA ? 10 : 5,
      difficulty: "medium",
      effort_estimate: "1–2 dönem",
    });
  }

  if (factorIds.has("portfolio_gap")) {
    const onlyPort = r.remediation_steps.filter(s => !PORTFOLIO_RE.test(s)).length === 0;
    opps.push({
      id: "opp_portfolio",
      scenario_type: "portfolio_prep",
      change_description: "Portfolyo hazırla",
      would_fully_unlock: onlyPort,
      factors_resolved: 1,
      estimated_score_delta: onlyPort ? 7 : 3,
      difficulty: "high",
      effort_estimate: "2–6 ay",
    });
  }

  if (factorIds.has("budget_gap") && v) {
    const delta8k = r.total_annual_cost_usd <= v.max_annual_budget_usd + 8000;
    opps.push({
      id: "opp_budget",
      scenario_type: "budget_increase",
      change_description: `$${(v.max_annual_budget_usd / 1000).toFixed(0)}k → $${((v.max_annual_budget_usd + 8000) / 1000).toFixed(0)}k/yıl`,
      would_fully_unlock: delta8k && r.remediation_steps.length === 0,
      factors_resolved: delta8k ? 1 : 0,
      estimated_score_delta: delta8k ? 12 : 0,
      difficulty: "high",
      effort_estimate: "3–12 ay",
    });
  }

  if (factorIds.has("assessment_gap")) {
    opps.push({
      id: "opp_assessments",
      scenario_type: "complete_assessments",
      change_description: "3/3 değerlendirmeyi tamamla",
      would_fully_unlock: false, // assessments don't unlock programs
      factors_resolved: 1,
      estimated_score_delta: 2,
      difficulty: "low",
      effort_estimate: "90–120 dakika",
    });
  }

  return opps;
}

// ─── Evidence source auditor ──────────────────────────────────────────────────

function buildEvidenceSources(
  r: ProgramMatchResult,
  v: StudentVectorInput | undefined,
): EvidenceSource[] {
  const sources: EvidenceSource[] = [];
  const add = (
    field: string,
    value: unknown,
    quality: DataQuality,
    consumedBy: string[],
  ) => {
    sources.push({ field, value: String(value ?? "null"), data_quality: quality, consumed_by: consumedBy });
  };

  // Program fields
  add("result.match_score",             r.match_score,                "complete", ["overall_match_score"]);
  add("result.language_of_instruction", r.language_of_instruction,    "complete", ["language", "career", "international"]);
  add("result.total_annual_cost_usd",   r.total_annual_cost_usd,      "complete", ["financial"]);
  add("result.net_tuition_usd",         r.net_tuition_usd,            "complete", ["financial"]);
  add("result.monthly_living_cost_usd", r.monthly_living_cost_usd,    "complete", ["lifestyle", "financial"]);
  add("result.requires_portfolio",      r.requires_portfolio,         "complete", ["admission", "career"]);
  add("result.is_dual_degree",          r.is_dual_degree,             "complete", ["international", "lifestyle"]);
  add("result.remediation_steps",       r.remediation_steps.length,   "complete", ["admission", "academic"]);
  add("result.scholarships_awarded",    r.scholarships_awarded.length,"complete", ["financial"]);
  add("result.country",                 r.country,                    "complete", ["employability", "international", "lifestyle"]);

  // Profile fields
  if (v) {
    add("vector.gpa_unweighted",        v.gpa_unweighted,             v.gpa_unweighted > 0 ? "complete" : "missing", ["academic"]);
    add("vector.max_annual_budget_usd", v.max_annual_budget_usd,      v.max_annual_budget_usd > 0 ? "complete" : "missing", ["financial"]);
    add("vector.languages",             v.languages.length,           v.languages.length > 0 ? "complete" : "missing", ["language"]);

    const enLang = v.languages.find(l => l.language_code.toUpperCase() === "EN");
    add("vector.languages[EN].cefr_level", enLang?.cefr_level ?? null, enLang ? "complete" : "missing", ["language", "admission"]);

    add("vector.riasec",                `R${v.realistic}I${v.investigative}A${v.artistic}S${v.social}E${v.enterprising}C${v.conventional}`,
      isRIASECAssessed(v) ? "complete" : "missing", ["career"]);
    add("vector.big5",                  `O${v.openness}C${v.conscientiousness}E${v.extraversion}A${v.agreeableness}N${v.emotional_stability}`,
      isBig5Assessed(v) ? "complete" : "missing", ["lifestyle", "career"]);
    add("vector.mpq40",                 `flex${v.flexibility}cult${v.cultural_empathy}trans${v.transition_safety}`,
      isMPQAssessed(v) ? "complete" : "missing", ["lifestyle", "cultural"]);
    add("vector.scholarship_need_level", v.scholarship_need_level,    "complete", ["financial"]);
    add("vector.curriculum_type",       v.curriculum_type,            "complete", ["academic"]);
  }

  return sources;
}

// ─── Confidence score (mirrors ConfidenceEngine.tsx logic) ───────────────────

function computeConfidenceFromSignals(
  signals: MatchingSignal[],
  r:       ProgramMatchResult,
  v:       StudentVectorInput | undefined,
): { score: number; level: ConfidenceLevel; confidenceSignals: MatchingSignal[] } {
  // This replicates the exact scoring from ConfidenceEngine.tsx
  // so results are guaranteed consistent.  When ConfidenceEngine.tsx is
  // migrated to consume EvidenceObject, this becomes the single source.
  let score = 0;
  const confSignals: MatchingSignal[] = [];

  const add = (met: boolean, pts: number, sig: MatchingSignal) => {
    if (met) score += pts;
    confSignals.push(sig);
  };

  if (!v) {
    if (r.gross_tuition_usd > 0) score += 8;
    if (r.monthly_living_cost_usd > 0) score += 6;
    if (r.language_of_instruction) score += 6;
  } else {
    add(isRIASECAssessed(v), 10, signals.find(s => s.id === "riasec_assessed" || s.id === "riasec_unassessed")!);
    add(isBig5Assessed(v),   10, signals.find(s => s.id === "big5_assessed"   || s.id === "big5_unassessed")!);
    add(isMPQAssessed(v),    10, signals.find(s => s.id === "mpq_assessed"    || s.id === "mpq_unassessed")!);
    add(v.gpa_unweighted > 0,       8, { id:"conf_gpa",      label:"GPA mevcut",         category:"academic",  polarity: v.gpa_unweighted>0 ? "positive" : "negative",       strength:8,  evidence:`gpa=${v.gpa_unweighted}`,                 source_fields:["vector.gpa_unweighted"] });
    add(v.max_annual_budget_usd > 0,7, { id:"conf_budget",   label:"Bütçe girildi",       category:"financial", polarity: v.max_annual_budget_usd>0 ? "positive" : "negative",strength:7,  evidence:`budget=${v.max_annual_budget_usd}`,        source_fields:["vector.max_annual_budget_usd"] });
    const hasLang = v.languages.length > 0 && !!v.languages[0]?.cefr_level;
    add(hasLang, 8, { id:"conf_lang",      label:"Dil CEFR girildi",    category:"language",  polarity: hasLang ? "positive" : "negative",                  strength:8,  evidence:`langs=${v.languages.length}`,              source_fields:["vector.languages"] });
    add(!!v.curriculum_type, 4, { id:"conf_curriculum",label:"Müfredat türü kayıtlı",category:"academic",  polarity: !!v.curriculum_type ? "positive" : "negative",        strength:4,  evidence:`curriculum=${v.curriculum_type}`,          source_fields:["vector.curriculum_type"] });
    add((v.prior_applications?.length ?? 0) > 0, 3, { id:"conf_prior_apps", label:"Başvuru geçmişi mevcut", category:"profile", polarity: (v.prior_applications?.length ?? 0) > 0 ? "positive" : "neutral", strength:3, evidence:`prior_apps=${v.prior_applications?.length ?? 0}`, source_fields:["vector.prior_applications"] });
  }
  if (r.gross_tuition_usd > 0)       score += 8;
  if (r.monthly_living_cost_usd > 0) score += 6;
  if (r.language_of_instruction)     score += 6;

  // Conflict penalties
  if (v?.scholarship_need_level === "ESSENTIAL" && r.scholarships_awarded.length === 0) score -= 5;
  if (/^EN(GLISH)?$/i.test(r.language_of_instruction ?? "") && v && !v.languages.some(l => l.language_code.toUpperCase() === "EN" && l.cefr_level)) score -= 8;
  if (r.requires_portfolio && !v?.talents?.some(t => t.portfolio_url)) score -= 3;

  score = Math.max(0, score);
  const level: ConfidenceLevel = score >= 62 ? "high" : score >= 32 ? "medium" : "low";
  return { score, level, confidenceSignals: confSignals.filter(Boolean) };
}

// ─── Explanation template builder ─────────────────────────────────────────────

function buildExplanationTemplates(
  r:       ProgramMatchResult,
  v:       StudentVectorInput | undefined,
  dims:    Record<DimensionId, DimensionScore>,
  factors: LimitingFactor[],
  rank:    number,
): Partial<Record<ExplanationContext, ExplanationTemplate>> {
  const score      = r.match_score;
  const matchQual  = score >= 80 ? "güçlü" : score >= 65 ? "iyi" : "orta";
  const topDim     = (Object.values(dims) as DimensionScore[]).sort((a, b) => b.score - a.score)[0];
  const primReason = topDim?.explanation ?? "profil uyumu hesaplandı";
  const fin        = dims.financial;
  const secReason  = fin.score >= 75
    ? `finansal uyum güçlü (%${fin.data_points[0]?.match(/\d+/)?.[0] ?? "—"} bütçe kullanımı)`
    : factors[0]?.gap_description ?? "bazı gereksinimler eksik";

  const templates: Partial<Record<ExplanationContext, ExplanationTemplate>> = {};

  templates.why_matched = {
    context: "why_matched",
    template: "Bu program {{match_quality}} profil uyumu gösteriyor çünkü {{primary_reason}} ve {{secondary_reason}}.",
    resolved: `Bu program ${matchQual} profil uyumu gösteriyor çünkü ${primReason} ve ${secReason}.`,
    variables: { match_quality: matchQual, primary_reason: primReason, secondary_reason: secReason },
  };

  templates.why_ranked_here = {
    context: "why_ranked_here",
    template: "#{{rank}} sıralamasının nedeni: {{rank_reason}}.",
    resolved: `#${rank} sıralamasının nedeni: ${
      rank === 1
        ? "tüm boyutlarda en yüksek bileşik uyum"
        : factors.length > 0
        ? `${factors[0].gap_description} bu programın daha üst sıraya yerleşmesini engelliyor`
        : "genel uyum puanı göre sıralandı"
    }.`,
    variables: {
      rank: String(rank),
      rank_reason: rank === 1
        ? "tüm boyutlarda en yüksek bileşik uyum"
        : factors[0]?.gap_description ?? "genel uyum puanına göre",
    },
  };

  const topAction = factors[0];
  templates.what_to_improve = {
    context: "what_to_improve",
    template: "Bu program için öncelikli adım: {{action}}.",
    resolved: topAction
      ? `Bu program için öncelikli adım: ${topAction.gap_description}.`
      : "Bu program için ek hazırlık gerekmiyor — doğrudan başvurabilirsin.",
    variables: { action: topAction?.gap_description ?? "hazırlık gerekmez" },
  };

  templates.confidence_reason = {
    context: "confidence_reason",
    template: "Güven seviyesi {{conf_level}} çünkü {{conf_reason}}.",
    resolved: "", // filled below after confidence computed
    variables: {},
  };

  templates.comparison_vs_top = {
    context: "comparison_vs_top",
    template: "#1 programa kıyasla bu program {{comparison}}.",
    resolved: "", // requires two EvidenceObjects; left unresolved — consumer fills
    variables: { rank: String(rank) },
  };

  return templates;
}

// ─── Profile & program snapshots ──────────────────────────────────────────────

function buildProfileSnapshot(v: StudentVectorInput | undefined): ProfileSnapshot {
  if (!v) {
    return {
      gpa_provided: false, gpa_value: null,
      budget_provided: false, budget_usd: null,
      language_count: 0, primary_language: null,
      assessments: { riasec: false, big5: false, mpq: false },
      top_riasec_codes: [], curriculum_type: null,
      has_prior_apps: false, scholarship_need: null,
    };
  }
  const pLang = v.languages[0] ?? null;
  return {
    gpa_provided:     v.gpa_unweighted > 0,
    gpa_value:        v.gpa_unweighted > 0 ? v.gpa_unweighted : null,
    budget_provided:  v.max_annual_budget_usd > 0,
    budget_usd:       v.max_annual_budget_usd > 0 ? v.max_annual_budget_usd : null,
    language_count:   v.languages.length,
    primary_language: pLang ? { code: pLang.language_code, cefr: pLang.cefr_level } : null,
    assessments: {
      riasec: isRIASECAssessed(v),
      big5:   isBig5Assessed(v),
      mpq:    isMPQAssessed(v),
    },
    top_riasec_codes: topRIASEC(v, 3),
    curriculum_type:  v.curriculum_type ?? null,
    has_prior_apps:   (v.prior_applications?.length ?? 0) > 0,
    scholarship_need: v.scholarship_need_level ?? null,
  };
}

function buildProgramSnapshot(r: ProgramMatchResult): ProgramSnapshot {
  return {
    university_name:          r.university_name,
    program_name:             r.program_name,
    country:                  r.country,
    city:                     r.city,
    language_of_instruction:  r.language_of_instruction,
    gross_tuition_usd:        r.gross_tuition_usd,
    net_tuition_usd:          r.net_tuition_usd,
    monthly_living_cost_usd:  r.monthly_living_cost_usd,
    total_annual_cost_usd:    r.total_annual_cost_usd,
    is_dual_degree:           r.is_dual_degree,
    requires_portfolio:       r.requires_portfolio,
    scholarships_awarded:     [...r.scholarships_awarded],
    remediation_step_count:   r.remediation_steps.length,
    application_status:       r.application_status,
  };
}

// ─── Public API ───────────────────────────────────────────────────────────────

/**
 * Build the full EvidenceObject for one program recommendation.
 *
 * @param result      - The ProgramMatchResult from the matching API
 * @param vector      - The StudentVectorInput (may be undefined for anonymous views)
 * @param rank        - 1-based rank within the result set (default 0 = unknown)
 * @param allResults  - Full result set, needed for "programs_affected_count" on limiting factors
 */
export function buildEvidence(
  result:     ProgramMatchResult,
  vector:     StudentVectorInput | undefined,
  rank        = 0,
  allResults: ProgramMatchResult[] = [],
): EvidenceObject {
  const id = `${slugify(result.university_name)}_${slugify(result.program_name)}`;

  // Build in dependency order
  const signals   = buildSignals(result, vector);
  const dims      = buildDimensions(result, vector, signals);
  const factors   = buildLimitingFactors(result, vector, allResults);
  const actions   = buildActions(factors);
  const opps      = buildOpportunities(result, vector, factors);
  const sources   = buildEvidenceSources(result, vector);
  const { score: confScore, level: confLevel, confidenceSignals } =
    computeConfidenceFromSignals(signals, result, vector);
  const templates = buildExplanationTemplates(result, vector, dims, factors, rank);

  // Fill in confidence_reason template now that we have the level
  const confReason =
    confLevel === "high"   ? "profil ve program verisi eksiksiz" :
    confLevel === "medium" ? "bazı değerlendirmeler veya profil alanları eksik" :
                             "kritik profil verisi eksik — sonuçlar varsayıma dayanıyor";
  if (templates.confidence_reason) {
    const lvlLabel = confLevel === "high" ? "Yüksek" : confLevel === "medium" ? "Orta" : "Düşük";
    templates.confidence_reason.resolved = `Güven seviyesi ${lvlLabel} çünkü ${confReason}.`;
    templates.confidence_reason.variables = { conf_level: lvlLabel, conf_reason: confReason };
  }

  // Sort and slice signals
  const positives = signals.filter(s => s.polarity === "positive").sort((a, b) => b.strength - a.strength);
  const negatives = signals.filter(s => s.polarity === "negative").sort((a, b) => b.strength - a.strength);
  const allSorted = [...positives, ...signals.filter(s => s.polarity === "neutral"), ...negatives];

  return {
    recommendation_id:   id,
    schema_version:      EVIDENCE_SCHEMA_VERSION,
    generated_at:        new Date().toISOString(),
    rank,
    overall_match_score: result.match_score,
    confidence_score:    confScore,
    confidence_level:    confLevel,
    all_signals:         allSorted,
    strongest_matching_signals: positives.slice(0, 5),
    weakest_matching_signals:   negatives.slice(0, 5),
    confidence_signals:         confidenceSignals,
    matching_dimensions:        dims,
    limiting_factors:           factors,
    recommended_actions:        actions,
    estimated_improvement_opportunities: opps,
    evidence_sources:           sources,
    explanation_templates:      templates,
    profile_snapshot:           buildProfileSnapshot(vector),
    program_snapshot:           buildProgramSnapshot(result),
  };
}

/**
 * Build EvidenceObjects for an entire result set in one pass.
 *
 * Passes the full allResults array to each buildEvidence() call so that
 * "programs_affected_count" on limiting factors is computed correctly.
 *
 * @returns Map keyed by recommendation_id for O(1) lookup by consumers
 */
export function buildEvidenceSet(
  results: ProgramMatchResult[],
  vector:  StudentVectorInput | undefined,
): Map<string, EvidenceObject> {
  const map = new Map<string, EvidenceObject>();
  results.forEach((r, i) => {
    const ev = buildEvidence(r, vector, i + 1, results);
    map.set(ev.recommendation_id, ev);
  });
  return map;
}

/**
 * Retrieve an EvidenceObject from a pre-built set by university + program name.
 * Returns undefined when not found (unknown program or stale set).
 */
export function getEvidence(
  set:            Map<string, EvidenceObject>,
  universityName: string,
  programName:    string,
): EvidenceObject | undefined {
  const id = `${slugify(universityName)}_${slugify(programName)}`;
  return set.get(id);
}
