/**
 * match-utils.ts
 * Pure helper functions for programme match results.
 * No React dependencies — safe to import from any file.
 */
import type { ProgramMatchResult, StudentVectorInput } from "./types";

// ─── Category types ───────────────────────────────────────────────────────────

export type CategoryKey = "best" | "dream" | "safe" | "gem";

export interface Category {
  key:          CategoryKey;
  icon:         string;
  title:        string;
  subtitle:     string;
  headerBg:     string;
  headerBorder: string;
  countBg:      string;
  countText:    string;
}

export const CATEGORIES: Category[] = [
  {
    key: "best", icon: "🏆", title: "En İyi Uyum",
    subtitle: "Kabul olasılığı, profil uyumu ve gelecek başarı arasında en yüksek denge.",
    headerBg: "bg-amber-50",   headerBorder: "border-amber-200",
    countBg: "bg-amber-100",  countText: "text-amber-700",
  },
  {
    key: "dream", icon: "⭐", title: "Hedef Üniversiteler",
    subtitle: "Mükemmel profil uyumu — ancak rekabetçi kabul süreci.",
    headerBg: "bg-violet-50",  headerBorder: "border-violet-200",
    countBg: "bg-violet-100", countText: "text-violet-700",
  },
  {
    key: "safe", icon: "🛡", title: "Güvenli Seçenekler",
    subtitle: "Yüksek kabul olasılığı ve güçlü profil uyumu.",
    headerBg: "bg-emerald-50", headerBorder: "border-emerald-200",
    countBg: "bg-emerald-100", countText: "text-emerald-700",
  },
  {
    key: "gem", icon: "💎", title: "Gizli Fırsatlar",
    subtitle: "Olağanüstü değer sunan, daha az bilinen mükemmel üniversiteler.",
    headerBg: "bg-teal-50",    headerBorder: "border-teal-200",
    countBg: "bg-teal-100",   countText: "text-teal-700",
  },
];

// ─── Language labels ──────────────────────────────────────────────────────────

/** Look a category up by key. The results page groups by shortlist rather than
 *  by category now, but each card still shows its own badge, so it needs the
 *  category object for a single programme rather than the whole array. */
export const CATEGORY_BY_KEY: Record<CategoryKey, Category> =
  Object.fromEntries(CATEGORIES.map(c => [c.key, c])) as Record<CategoryKey, Category>;

export const LANG_LABEL: Record<string, string> = {
  EN: "İngilizce", DE: "Almanca", FR: "Fransızca",
  IT: "İtalyanca", NL: "Hollandaca", ES: "İspanyolca",
};

export const CEFR_ARR = ["A1", "A2", "B1", "B2", "C1", "C2"];

// A hardcoded list of 30 university names used to drive a "QS Prestij" badge,
// a "dream" category, career-outcome claims and several score adjustments was
// removed on 16 December 2025 along with the engine's quality_score. The list
// had no source, no date and no ranking position behind it — it was typed from
// memory. A sourced ranking signal (ranking_name + ranking_position +
// ranking_url) is the replacement when one is licensed; until then the product
// says nothing about prestige rather than asserting it.

// ─── Categorization ───────────────────────────────────────────────────────────

export function categorize(r: ProgramMatchResult): CategoryKey {
  const s          = r.match_score;
  const highReq    = r.remediation_steps.length >= 2;
  const affordable = r.net_tuition_usd < 6000;
  const expensive  = r.gross_tuition_usd > 18000;

  if (s >= 68 && ((highReq && s >= 70) || (r.requires_portfolio && s >= 70) || (expensive && s >= 72)))
    return "dream";
  if (s >= 73 && r.remediation_steps.length <= 1)
    return "best";
  if (s >= 63 && affordable)
    return "gem";
  if (s >= 58 && r.remediation_steps.length <= 1)
    return "safe";
  if (s >= 68) return "best";
  return "safe";
}

// ─── Slug utility ─────────────────────────────────────────────────────────────

/**
 * Derives a stable, URL-safe identifier from university + programme names.
 * Must produce the same slug on every call for the same inputs.
 */
export function toSlug(universityName: string, programmeName: string): string {
  return `${universityName}--${programmeName}`
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")     // strip diacritics
    .replace(/[^a-z0-9-]+/g, "-")        // non-alphanum → dash
    .replace(/-{2,}/g, "--")             // preserve intentional double-dash separator
    .replace(/^-+|-+$/g, "");            // trim leading/trailing dashes
}

// ─── Card helpers ─────────────────────────────────────────────────────────────

/** First non-trivial sentence from the match rationale. */
export function deriveReasonSentence(r: ProgramMatchResult): string {
  const sentences = (r.match_rationale ?? "")
    .replace(/([.!?])\s+/g, "$1|||")
    .split("|||")
    .map(s => s.replace(/[.!?]+$/, "").trim())
    .filter(s => s.length >= 30 && s.length <= 180);
  return sentences[0] ?? "";
}

/** Single standout chip — what makes this programme special. */
export function deriveUniversityDifferentiator(r: ProgramMatchResult): string | null {
  if (r.net_tuition_usd === 0) return "Ücretsiz Eğitim";
  const autoSchol = r.scholarships_awarded.filter(s => !s.startsWith("🏅")).length;
  if (autoSchol >= 2) return `${autoSchol} Burs Uygulandı`;
  if (r.is_dual_degree) return "Çift Diploma";
  if (r.monthly_living_cost_usd < 700) return "Düşük Maliyet Şehri";
  if (autoSchol === 1) return "Burs Uygulandı";
  return null;
}

export function deriveAdvantages(r: ProgramMatchResult): string[] {
  const adv: string[] = [];
  if (r.match_score >= 80)        adv.push("Profille olağanüstü genel uyum");
  else if (r.match_score >= 70)   adv.push("Profille güçlü genel uyum");
  if (r.net_tuition_usd === 0)    adv.push("Ücretsiz eğitim");
  else if (r.net_tuition_usd < 8000) adv.push(`Uygun öğrenim ücreti ($${r.net_tuition_usd.toLocaleString()}/yıl)`);
  if (r.scholarships_awarded.filter(s => !s.startsWith("🏅")).length > 0)
    adv.push(`${r.scholarships_awarded.filter(s => !s.startsWith("🏅")).length} otomatik burs uygulandı`);
  if (r.is_dual_degree)           adv.push("Uluslararası çift diploma");
  if (r.monthly_living_cost_usd < 900)  adv.push("Düşük yaşam maliyeti şehri");
  if (r.remediation_steps.length === 0) adv.push("Başvuru süreci doğrudan ve basit");
  if (r.language_of_instruction === "EN") adv.push("İngilizce eğitim — geniş kariyer ağı");
  return adv.slice(0, 5);
}

/** True when the student is known to meet the teaching language: a school
 *  diploma that exempts them, or a recorded level of B2 or above (the same
 *  test the cards' "Dil Uyumu" uses). */
function languageMet(r: ProgramMatchResult, v?: StudentVectorInput): boolean {
  if (r.language_exempt_by_school) return true;
  const lang = (r.language_of_instruction ?? "").toUpperCase();
  const own  = v?.languages?.find(l => l.language_code.toUpperCase() === lang);
  return own ? CEFR_ARR.indexOf(own.cefr_level) >= CEFR_ARR.indexOf("B2") : false;
}

export function deriveChallenges(r: ProgramMatchResult, v?: StudentVectorInput): string[] {
  const ch: string[] = [];
  if (r.requires_portfolio)      ch.push("Portfolyo sunumu gerekli");
  if (r.remediation_steps.length > 0) {
    // Use the first concrete remediation step instead of a generic label
    const firstStep = r.remediation_steps[0];
    const label = firstStep.length <= 80 ? firstStep : firstStep.slice(0, 77) + "…";
    ch.push(label);
  }
  if (r.monthly_living_cost_usd >= 1500)
    ch.push(`Yüksek yaşam maliyeti ($${r.monthly_living_cost_usd.toLocaleString()}/ay)`);
  else if (r.monthly_living_cost_usd >= 1100)
    ch.push("Orta-yüksek yaşam maliyeti");
  if (r.gross_tuition_usd > r.net_tuition_usd + 5000)
    ch.push("Burs olmadan öğrenim ücreti yüksek");
  // These two lines used to fire for every German- or French-taught
  // programme, so a student with a C1 German diploma read "Almanca B2+
  // seviyesi gerekebilir" beside "Dil Uyumu: Karşılandı ✓" (19 Dec 2026).
  if (!languageMet(r, v)) {
    if (r.language_of_instruction === "DE") ch.push("Almanca B2+ seviyesi gerekebilir");
    if (r.language_of_instruction === "FR") ch.push("Fransızca yeterliliği gerekebilir");
  }
  if (r.match_score < 65)        ch.push("Profil uyumu orta düzeyde");
  return ch.slice(0, 4);
}

export function deriveCareerOutcomes(r: ProgramMatchResult): string[] {
  const out: string[] = [];
  const co = (r.country ?? "").toUpperCase();
  if (co === "DE")
    out.push("Almanya mezuniyet sonrası arama yılı vizesi (STEM için güçlü piyasa)");
  if (co === "NL")
    out.push("Hollanda yönlendirme yılı — mezuniyet sonrası 1 yıl iş arama hakkı");
  if (co === "GB")
    out.push("Graduate Route: mezuniyet sonrası 2 yıl çalışma izni");
  if (co === "CH")
    out.push("İsviçre çalışma izni — STEM için Avrupa'nın en yüksek maaş ortalaması");
  if (r.is_dual_degree)
    out.push("İki ülkede akredite derece — uluslararası işveren çekiciliği");
  if (r.language_of_instruction === "EN" && !["GB", "US", "AU", "CA"].includes(co))
    out.push("İngilizce eğitim + Avrupa çalışma hakkı kombinasyonu");
  return out.slice(0, 3);
}

export function deriveNextStep(r: ProgramMatchResult): { label: string; type: "action" | "ready" } {
  if (r.remediation_steps.length === 0)
    return { label: "Belgelerini hazırlamaya başla — direkt başvuruya hazırsın", type: "ready" };
  const first = r.remediation_steps[0];
  if (/dil|language|ielts|toefl|ingilizce|english|b2|almanca|german|testdaf/i.test(first))
    return { label: "Dil sınavı hazırlığına başla (IELTS / TOEFL / TestDaF)", type: "action" };
  if (/gpa|grade|not|puan|ortalama|akademik/i.test(first))
    return { label: "Akademik not ortalaması planı yap", type: "action" };
  if (/portfolio|portfolyo/i.test(first))
    return { label: "Portfolyo çalışmalarını derlemeye başla", type: "action" };
  return { label: first, type: "action" };
}

export function studentLangInfo(
  r: ProgramMatchResult,
  v?: StudentVectorInput,
): { met: boolean | null; stuLevel: string | null } {
  if (!v) return { met: null, stuLevel: null };
  const lang = (r.language_of_instruction ?? "").toUpperCase();
  const LANG_TO_CODE: Record<string, string> = { EN: "EN", DE: "DE", FR: "FR", IT: "IT", NL: "NL" };
  const code = LANG_TO_CODE[lang] ?? null;
  if (!code) return { met: null, stuLevel: null };
  const stuLang = v.languages.find(l => l.language_code.toUpperCase() === code);
  if (!stuLang) return { met: false, stuLevel: null };
  return {
    met: CEFR_ARR.indexOf(stuLang.cefr_level) >= CEFR_ARR.indexOf("B2"),
    stuLevel: stuLang.cefr_level,
  };
}

function clamp(n: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, Math.round(n)));
}

export interface DimScore { label: string; score: number }

export function computeBreakdown(r: ProgramMatchResult, v?: StudentVectorInput): DimScore[] {
  const b = r.match_score;

  // Prefer actual backend stage scores when available (Keys: "S1", "S3", "S4", "S5").
  // stage_scores are the ground-truth values computed by the 5-stage engine.
  // Heuristics below only fire when a stage score is missing (forward-compat).
  const s1 = r.stage_scores?.["S1"] ?? null;
  const s3 = r.stage_scores?.["S3"] ?? null;
  const s4 = r.stage_scores?.["S4"] ?? null;
  const s5 = r.stage_scores?.["S5"] ?? null;

  // ── Career (S1) ──────────────────────────────────────────────────────────────
  let career: number;
  if (s1 !== null) {
    career = s1;
  } else {
    career = b;
    if (r.remediation_steps.some(s => /dil|language|ielts|toefl/i.test(s))) career -= 6;
    if (b >= 75) career += 5;
    career = clamp(career, 30, 100);
  }

  // ── Academic (derived from remediation + GPA — no direct stage) ──────────────
  const academicGaps = r.remediation_steps.filter(s =>
    /gpa|grade|puan|test|sat|ib|abitur|matematik|physics|score/i.test(s)
  ).length;
  const academic = clamp(92 - academicGaps * 16, 35, 95);

  // ── Curriculum (S3 component — use S3 with qualitative adjustments) ──────────
  let curriculum: number;
  if (s3 !== null) {
    curriculum = s3;
    if (r.language_of_instruction === "EN") curriculum = clamp(curriculum + 3, 30, 100);
    if (r.is_dual_degree)    curriculum = clamp(curriculum + 3, 30, 100);
    if (r.requires_portfolio) curriculum = clamp(curriculum - 4, 30, 100);
  } else {
    curriculum = b;
    if (r.language_of_instruction === "EN") curriculum += 5;
    if (r.is_dual_degree)    curriculum += 5;
    if (r.requires_portfolio) curriculum -= 5;
    curriculum = clamp(curriculum, 30, 100);
  }

  // ── University (S3 — core admissibility + quality) ──────────────────────────
  const university = s3 !== null ? clamp(s3, 30, 100) : clamp(b * 1.05, 30, 100);

  // ── City (S4) ───────────────────────────────────────────────────────────────
  let city: number;
  if (s4 !== null) {
    city = s4;
  } else {
    city = b;
    if (r.monthly_living_cost_usd < 800)  city += 8;
    if (r.monthly_living_cost_usd > 1500) city -= 8;
    city = clamp(city, 30, 100);
  }

  // ── Country (S5) ─────────────────────────────────────────────────────────────
  let country: number;
  if (s5 !== null) {
    country = s5;
  } else {
    country = b;
    if (v) {
      const mpq = (v.cultural_empathy + v.open_mindedness + v.transition_safety) / 3;
      country = clamp(b * 0.6 + mpq * 0.4, 30, 100);
    }
    country = clamp(country, 30, 100);
  }

  // ── Lifestyle (blend of S4 + S5 + qualitative) ───────────────────────────────
  let lifestyle: number;
  if (s4 !== null && s5 !== null) {
    // Weighted blend of actual stage scores
    lifestyle = s4 * 0.6 + s5 * 0.4;
    if (r.is_dual_degree) lifestyle += 4;
    if (r.monthly_living_cost_usd > 1600) lifestyle -= 5;
    lifestyle = clamp(lifestyle, 30, 95);
  } else {
    lifestyle = b;
    if (r.is_dual_degree) lifestyle += 5;
    if (r.language_of_instruction === "EN") lifestyle += 3;
    if (r.monthly_living_cost_usd < 900)  lifestyle += 5;
    if (r.monthly_living_cost_usd > 1600) lifestyle -= 8;
    lifestyle = clamp(lifestyle, 30, 100);
  }

  // ── Financial (budget vs cost — no direct stage, derived from S3 sub-component) ─
  let financial: number;
  if (r.net_tuition_usd === 0) {
    financial = 95;
  } else if (v && v.max_annual_budget_usd > 0) {
    const ratio = r.total_annual_cost_usd / v.max_annual_budget_usd;
    financial = ratio <= 0.70 ? 92 : ratio <= 0.90 ? 82 : ratio <= 1.00 ? 72
              : ratio <= 1.15 ? 57 : clamp(50 / ratio, 25, 100);
  } else {
    financial = r.net_tuition_usd < 3000 ? 90 : r.net_tuition_usd < 8000 ? 78
              : r.net_tuition_usd < 15000 ? 65 : r.net_tuition_usd < 25000 ? 52 : 40;
  }
  financial = clamp(financial + r.scholarships_awarded.filter(s => !s.startsWith("🏅")).length * 5, 25, 100);

  return [
    { label: "Kariyer Uyumu",     score: clamp(career,     30, 100) },
    { label: "Akademik Hazırlık", score: academic                   },
    { label: "Müfredat Uyumu",    score: clamp(curriculum,  30, 100) },
    { label: "Üniversite Uyumu",  score: clamp(university,  30, 100) },
    { label: "Şehir Uyumu",       score: clamp(city,        30, 100) },
    { label: "Ülke Uyumu",        score: clamp(country,     30, 100) },
    { label: "Yaşam Stili",       score: clamp(lifestyle,   30, 100) },
    { label: "Finansal Uyum",     score: clamp(financial,   25, 100) },
  ];
}
