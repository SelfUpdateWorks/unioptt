// ─── Auth ─────────────────────────────────────────────────────────────────────

export interface TokenResponse {
  access_token: string;
  token_type: string;
  is_minor: boolean;
  consent_verified: boolean;
  student_profile_id?: string;
}

// ─── Student Profile ──────────────────────────────────────────────────────────

export type CurriculumType =
  | "ANADOLU_LISESI"
  | "MESLEK_LISESI"
  | "ABITUR_GERMAN"
  | "AP_AMERICAN"
  | "GIB_MIXED_IB"
  | "FRENCH_AEFE"
  | "IB_DIPLOMA"
  | "FRENCH_BAC_BILATERAL"   // LabelFrancÉducation school; Turkish diploma
  // Legacy names (deprecated — still accepted by backend)
  | "STANDARD_YKS"
  | "VOCATIONAL_YKS"
  | "ABITUR"
  | "AP5_TRACK"
  | "GIB"
  | "FRENCH_BAC_AEFE"
  | "DSD_TRACK"
  | "IB";

export type TalentCategory =
  | "SPORT"
  | "ART"
  | "SCIENCE_RESEARCH"
  | "ESPORTS"
  | "REWARD";

export type CompetencyLevel =
  | "NATIONAL_TEAM"
  | "VARSITY_RECRUIT"
  | "LICENSED_CLUB"
  | "HIGH_SCHOOL_VARSITY"
  | "HOBBYIST";

export interface LanguageProficiency {
  language_code: string;
  cefr_level: string;
  test_name?: string;
  test_score?: number;
}

export interface TalentProfile {
  category: TalentCategory;
  title: string;
  branch: string;
  level: CompetencyLevel;
  description?: string;
  in_game_rank?: string;
  primary_role?: string;
  portfolio_url?: string;
}

export interface StudentVectorInput {
  student_id?: string;
  city_of_residence: string;
  birth_year: number;
  primary_citizenship: string;
  dual_citizenship?: string;
  has_blue_card: boolean;
  high_school_name?: string;
  high_school_tier?: "ELITE" | "STANDARD";
  curriculum_type: CurriculumType;
  gpa_unweighted: number;
  diploma_score?: number;
  yks_numerical_score?: number;
  yks_equal_weight?: number;
  max_annual_budget_usd: number;
  scholarship_need_level: "ESSENTIAL" | "PREFERRED" | "NOT_NECESSARY";
  prior_applications?: Array<{
    university_name: string;
    program_name?: string;
    status: "REJECTED" | "ACCEPTED" | "PENDING";
  }>;
  secondary_interests?: string[]; // intellectual curiosity beyond declared major, up to 3
  motivations?: Record<string, unknown>;
  lifestyle?: Record<string, unknown>;
  future_vision?: Record<string, unknown>;
  subject_grades?: Record<string, number>;
  /** YKS track chosen on the form: sayisal | ea | sozel | dil. */
  high_school_track?: string | null;
  standardized_tests?: Record<string, number>;
  academic_rigor_tolerance?: "LOW" | "MEDIUM" | "HIGH";
  languages: LanguageProficiency[];
  talents: TalentProfile[];
  // Psychometric scores (set after assessment)
  realistic: number;
  investigative: number;
  artistic: number;
  social: number;
  enterprising: number;
  conventional: number;
  openness: number;               // OFFPP Big Five
  conscientiousness: number;
  extraversion: number;
  agreeableness: number;
  emotional_stability: number;    // OFFPP Big Five
  flexibility: number;
  cultural_empathy: number;
  social_initiative: number;
  open_mindedness: number;
  emotional_stability_mpq: number; // MPQ-40
  transition_safety: number;
  // Assessment completion flags — distinguish real scores from 50.0 placeholders.
  // Set by the profile match-vector endpoint; consumed by matching engine + confidence UI.
  riasec_completed?: boolean;
  offpp_completed?: boolean;
  mpq_completed?: boolean;
  ucaf_completed?: boolean;  // Always false — UCAF battery not yet authored
  verbal_logic_score?: number;
  quantitative_reasoning_score?: number;
}

// ─── Matching ─────────────────────────────────────────────────────────────────

/** Sprint D: Strategic primary action per programme recommendation. */
export interface PortfolioAction {
  action: string;
  category: "language" | "academic" | "financial" | "assessment" | "application" | "profile";
  priority: "high" | "medium" | "low";
  difficulty: "easy" | "medium" | "hard";
  estimated_duration: string;
  expected_impact: string;
  affected_dimensions: string[];
}

/** Sprint D: Populated when zero eligible programmes exist. */
export interface NoMatchesRationale {
  message: string;
  primary_factors: string[];
  top_improvements: Array<{
    action: string;
    expected_score_increase: number;
    expected_new_matches: number;
    difficulty: string;
    duration: string;
    affected_programmes?: string[];
  }>;
}

export interface ProgramMatchResult {
  university_name: string;
  program_name: string;
  country: string;
  city: string;
  match_score: number;
  language_of_instruction: string;
  language_exempt_by_school?: boolean;
  gross_tuition_usd: number;
  net_tuition_usd: number;
  monthly_living_cost_usd: number;
  total_annual_cost_usd: number;
  is_dual_degree: boolean;
  pathway_type: string;
  scholarships_awarded: string[];
  match_rationale: string;
  remediation_steps: string[];
  application_status: "NONE" | "ACCEPTED" | "PENDING" | "REJECTED";
  requires_portfolio: boolean;
  confidence: number;                  // 0.0–1.0 — proportion of profile signals present and verified

  // Sprint D: Explanation Layer — single source of truth for all UX components
  /** Raw stage values; never recalculated downstream. Keys: "S1", "S3", "S4", "S5". */
  stage_scores: Record<string, number>;
  /** Deterministic gap sentence vs #1. Empty string on the top-ranked result. */
  comparison_vs_top: string;
  /** One strategic primary action for this programme. */
  portfolio_action: PortfolioAction;
  /** Human-readable confidence tier. */
  confidence_label: "Çok Yüksek" | "Yüksek" | "Orta" | "Düşük" | "Çok Düşük" | string;
  /** Missing-evidence bullets consumed by cards, Decision Lab, PDF, comparison view. */
  confidence_reasons: string[];

  /** Points the assessment added to this programme. 0 when no battery is done. */
  assessment_delta: number;
  /** Places it moved up once the assessment was included. 0 when none is done. */
  assessment_climb: number;
}

export interface MatchResponse {
  student_id: string;
  results: ProgramMatchResult[];
  total_programs_evaluated: number;
  eligible_count: number;
  ineligible_count: number;
  hitl_review_available: boolean;

  // Sprint D: populated only when eligible_count === 0
  no_matches_rationale?: NoMatchesRationale;

  /** Spread between the 10th and 60th programme — how much room the ranking has. */
  score_band: number;
  /** False when no battery is done, or when the band is too narrow to rank on. */
  fit_list_available: boolean;
  /** Why the fit list is hidden despite a completed assessment. */
  fit_list_suppressed_reason: string;
}

// ─── Assessment ───────────────────────────────────────────────────────────────

export interface AssessmentItem {
  id: string;
  scale: string;
  keyed: "+" | "-";
  text: string;
}

export type BatteryType = "offpp" | "riasec" | "mpq40" | "ucaf";

// ─── Prepare — Verification Layer ────────────────────────────────────────────
//
// VerificationRecord is the ONLY source of truth for requirement provenance.
// Frontend must never derive status from other fields (is_inferred, source strings).
// Backend pre-computes status via verification.classify() — React reads it directly.
//
// Rendering contract:
//   Verified     → no badge (confirmed, safe to act on)
//   Inferred     → amber  ⚠  "Tahmini Gereksinim — üniversiteden doğrulayın"
//   Needs Review → orange 🕐 "Güncel olmayabilir — kontrol edin"
//   Unknown      → slate  ❓ "Bilinmiyor — üniversiteden öğrenin"

export type VerificationStatus = "Verified" | "Inferred" | "Needs Review" | "Unknown";
export type VerificationSource = "official" | "inferred" | "country_default" | "unknown";
export type VerificationConfidence = "high" | "medium" | "low" | "none";

export interface VerificationRecord {
  /** The four-state signal. Frontend renders badges based on this field only. */
  status:        VerificationStatus;
  /** Where the raw data came from (audit trail). */
  source:        VerificationSource;
  /** URL to the official source. Null for non-official records. */
  source_url:    string | null;
  /** ISO date "YYYY-MM-DD" when a human last confirmed this data. Null for inferred/unknown. */
  last_verified: string | null;
  /** How likely the data is accurate, independent of status. */
  confidence:    VerificationConfidence;
  /**
   * Internal curation notes — NEVER display to students.
   * This field exists for audit purposes and will be null in API responses.
   */
  notes:         string | null;
}

// ─── Prepare ──────────────────────────────────────────────────────────────────

export interface NextActionSummary {
  task_id: string;
  title: string;
  category: string;
  priority: string;
  estimated_duration_months: number;
  cta_label: string | null;
  cta_url: string | null;
}

export interface ReadinessSummary {
  overall_readiness: number;            // 0–100, FROZEN from readiness.py
  label: string;                        // Turkish band label
  color: "green" | "teal" | "amber" | "orange" | "red";
  completed_percentage: number;         // 0–100, binary per category
  estimated_ready_in_months: number | null;
  recommended_next_action: NextActionSummary | null;
}

export interface CompletedRequirement {
  category: string;
  label: string;
  detail: string | null;
  icon: string;
  /**
   * Provenance of the underlying requirement.
   * Even for completed requirements, status may be Inferred — meaning the
   * student should confirm this requirement exists before assuming they are clear.
   * Backend always populates this field; default is UNKNOWN_VERIFICATION.
   */
  req_verification: VerificationRecord;
}

export interface MissingRequirement {
  category: string;
  label: string;
  severity: "critical" | "high" | "medium" | "low";
  is_blocking: boolean;
  detail: string;
  task_ids: string[];
  icon: string;
  /**
   * Provenance of this requirement gap.
   * If status !== "Verified", display a caveat alongside the gap:
   *   Inferred  → "Bu gereksinim tahminidir — üniversiteden teyit edin."
   *   Unknown   → "Bu gereksinim bilinmiyor — üniversiteden öğrenin."
   * Never show Inferred requirements as definitive blockers without this caveat.
   */
  req_verification: VerificationRecord;
}

export interface PrepareTask {
  task_id: string;
  category: string;
  priority: "critical" | "high" | "medium" | "low";
  is_blocking: boolean;
  title: string;
  reason: string;
  estimated_impact: string;
  completion_rule: string;
  estimated_duration_months: number;
  effort_level: string;
  effort_label: string;
  depends_on: string[];
  cta_label: string | null;
  cta_url: string | null;
  timeline_start_month: number;
  timeline_end_month: number;
  is_on_critical_path: boolean;
  /**
   * Provenance of the requirement that generated this task.
   * Used to render a badge on the task card:
   *   Inferred  → amber  ⚠  "Tahmini Gereksinim"
   *   Unknown   → slate  ❓ "Gereksinim bilinmiyor"
   *   Verified  → no badge (task is definitively required)
   * Frontend must never mark an Inferred task as a hard blocker without this caveat.
   */
  req_verification: VerificationRecord;
}

export interface PrepareWarning {
  code: string;
  message: string;
  severity: "error" | "warning" | "info";
  category: string | null;
  action_label: string | null;
  action_url: string | null;
}

export interface AutoScholarship {
  name: string;
  amount_label: string | null;
  notes: string | null;
}

export interface ApplyScholarship {
  name: string;
  amount_label: string | null;
  notes: string | null;
  task_id: string | null;
}

export interface ScholarshipSummary {
  auto_awarded: AutoScholarship[];
  apply_required: ApplyScholarship[];
}

export interface ApplicationPlatform {
  name: string | null;
  primary_url: string | null;
  direct_application_url: string | null;
  /** @deprecated Use verification.status instead. */
  is_inferred: boolean;
  /**
   * Provenance of the platform information.
   * Most platforms come from country defaults → Inferred.
   * Frontend must show a caveat when status !== "Verified".
   */
  verification: VerificationRecord;
}

export interface ApplicationDeadline {
  round: string;
  intake: string;
  date: string | null;
  label: string;
  is_past: boolean;
  days_until: number | null;
}

export interface RequiredDocument {
  doc_id: string;
  label: string;
  /** @deprecated Use verification.status instead. */
  is_inferred: boolean;
  /**
   * Provenance of this document requirement.
   * Country-default documents are always Inferred — student should confirm
   * whether this specific document is actually required.
   */
  verification: VerificationRecord;
}

export interface ApplicationInfo {
  platform: ApplicationPlatform;
  deadlines: ApplicationDeadline[];
  rolling_admissions: boolean | null;
  required_documents: RequiredDocument[];
}

export interface TimelinePhase {
  label: string;
  month_range: [number, number];
  task_ids: string[];
}

export interface PreparationTimeline {
  total_months: number | null;
  phases: TimelinePhase[];
  critical_path_task_ids: string[];
}

export interface SectionDataQuality {
  source: "official" | "inferred" | "country_default" | "unknown";
  source_url: string | null;
  last_verified: string | null;
  confidence: "high" | "medium" | "low" | "none";
  /**
   * Pre-computed four-state verification status.
   * Frontend must read this field directly — never derive status from source + last_verified.
   * Backend (verification.classify()) is the single place that runs the classification logic.
   */
  verification_status: VerificationStatus;
}

export interface DataQuality {
  confidence: "high" | "medium" | "low";
  confidence_reasons: string[];
  sections: Record<string, SectionDataQuality>;
  generated_by: string | null;
}

export interface PrepareProgramSummary {
  university_name: string;
  program_name: string;
  country: string;
  city: string;
  flag_emoji: string;
  degree_level: string;
  duration_years: number | null;
  language_of_instruction: string;
  match_score: number;
  pathway_type: string;
  is_dual_degree: boolean;
  gross_tuition_usd: number;
  net_tuition_usd: number;
  total_annual_cost_usd: number;
  monthly_living_cost_usd: number;
}

export interface PrepareResponse {
  meta: { schema_version: number; generated_at: string; student_id: string; program_slug: string };
  program: PrepareProgramSummary;
  readiness: ReadinessSummary;
  completed_requirements: CompletedRequirement[];
  missing_requirements: MissingRequirement[];
  tasks: PrepareTask[];
  warnings: PrepareWarning[];
  scholarships: ScholarshipSummary;
  application: ApplicationInfo;
  timeline: PreparationTimeline;
  data_quality: DataQuality;
}

// ─── Shortlist ────────────────────────────────────────────────────────────────

export type ShortlistStatus = "exploring" | "evaluating" | "first-choice";

export interface ShortlistEntry {
  /** Slug derived from toSlug(universityName, programmeName) — stable URL key. */
  id: string;
  universityName: string;
  programmeName: string;
  country: string;
  city: string;
  matchScore: number;
  confidenceLabel: string;
  languageOfInstruction: string;
  totalAnnualCostUsd: number;
  netTuitionUsd: number;
  status: ShortlistStatus;
  addedAt: string;    // ISO string
  lastViewedAt?: string;
}
