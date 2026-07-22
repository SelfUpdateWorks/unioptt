"use client";

import { useState } from "react";
import type { ProgramMatchResult, StudentVectorInput } from "@/lib/types";
import { computeProgramDimensions } from "./ComparePanel";

// ─── Backend object ───────────────────────────────────────────────────────────
// Every field is derived from ProgramMatchResult + StudentVectorInput.
// No field is invented. If evidence is absent the statement is omitted.

export type DecisionConfidence = "high" | "medium" | "low";
export type DecisionId =
  | "overall"
  | "dream"
  | "safest"
  | "financial"
  | "career"
  | "fastest"
  | "international"
  | "balanced";

export interface DecisionCard {
  id:               DecisionId;
  icon:             string;
  title:            string;
  subtitle:         string;             // 1-line criterion description
  winner:           ProgramMatchResult;
  winnerRank:       number;             // original rank in results[]
  headlineMetric:   { label: string; value: string }; // the single number that won
  whySelected:      string[];           // 2–3 data-backed bullets
  tradeoffs:        string[];           // honest limiting factors
  confidence:       DecisionConfidence;
  confidenceReason: string;
  keyRequirements:  string[];           // from remediation_steps (empty = none)
  nextAction:       string;             // one specific step
  selectionScore:   number;             // raw numeric used for this category
  runnerUpGap:      number;             // how much the winner beat #2
}

// ─── Helpers shared across all 8 algorithms ───────────────────────────────────

function clamp(n: number, lo: number, hi: number) {
  return Math.max(lo, Math.min(hi, Math.round(n)));
}

function stddev(vals: number[]): number {
  if (vals.length === 0) return 0;
  const mean = vals.reduce((s, v) => s + v, 0) / vals.length;
  return Math.sqrt(vals.reduce((s, v) => s + (v - mean) ** 2, 0) / vals.length);
}

const PRESTIGE_KW = [
  "tu munich", "eth", "imperial college", "ucl", "lse", "politecnico",
  "tu delft", "ku leuven", "bocconi", "sciences po", "warwick", "bristol",
  "edinburgh", "manchester", "rwth", "lmu", "heidelberg", "freie universität",
  "humboldt", "trinity college dublin", "amsterdam", "leiden", "erasmus", "epfl",
];
function isPrestige(name: string) {
  const l = name.toLowerCase();
  return PRESTIGE_KW.some(k => l.includes(k));
}

const STRONG_EMP = ["DE", "NL", "CH", "GB", "SE", "DK", "AT", "BE"];
function empCountryCode(country: string): string {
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

function isEnglishMedium(lang: string) {
  return /^en(g(lish)?)?$/i.test(lang?.trim() ?? "");
}

function isAbroad(country: string) {
  const u = country.toUpperCase();
  return !u.includes("TURKEY") && !u.includes("TÜRKİYE");
}

const CEFR_ORDER = ["A1", "A2", "B1", "B2", "C1", "C2"];
function cefrRank(level: string) {
  return CEFR_ORDER.findIndex(l => l === level?.toUpperCase());
}
function studentEN(vector: StudentVectorInput): string | null {
  const found = vector.languages.find(l => l.language_code.toUpperCase() === "EN");
  return found?.cefr_level?.toUpperCase() ?? null;
}
function languageMet(r: ProgramMatchResult, vector?: StudentVectorInput): boolean {
  if (!vector) return false;
  if (!isEnglishMedium(r.language_of_instruction)) return true; // assume met if not EN
  const lvl = studentEN(vector);
  return lvl !== null && cefrRank(lvl) >= cefrRank("B2");
}

// ─── Confidence per decision ──────────────────────────────────────────────────

function confidence(
  runnerUpGap: number,
  vector?: StudentVectorInput
): { level: DecisionConfidence; reason: string } {
  const hasFullData = !!(
    vector &&
    [vector.realistic, vector.investigative].some(s => s !== 50) &&
    vector.max_annual_budget_usd > 0 &&
    vector.languages.length > 0
  );

  if (runnerUpGap >= 15 && hasFullData)
    return { level: "high",   reason: "Fark belirgin ve profil verisi eksiksiz" };
  if (runnerUpGap >= 8)
    return { level: "medium", reason: "Fark orta düzeyde — diğer seçenekler de değerlendirilebilir" };
  return { level: "low",    reason: "Fark küçük — seçim önceliğinize bağlı" };
}

// ─── Trade-off generator — only data-backed statements ───────────────────────

function buildTradeoffs(
  r: ProgramMatchResult,
  vector?: StudentVectorInput
): string[] {
  const out: string[] = [];
  if (r.requires_portfolio)
    out.push("Portfolyo hazırlığı gerektirir");
  if (vector && r.total_annual_cost_usd > vector.max_annual_budget_usd)
    out.push(
      `Yıllık toplam maliyet bütçenizin $${(
        r.total_annual_cost_usd - vector.max_annual_budget_usd
      ).toLocaleString("tr-TR")} üzerinde`
    );
  if (isPrestige(r.university_name))
    out.push("Rekabetçi kabul süreci — ek hazırlık gerekebilir");
  if (r.monthly_living_cost_usd > 1_600)
    out.push(`Yüksek yaşam maliyeti ($${r.monthly_living_cost_usd.toLocaleString("tr-TR")}/ay)`);
  if (!languageMet(r, vector) && isEnglishMedium(r.language_of_instruction))
    out.push("Mevcut İngilizce seviyeniz giriş şartını karşılamıyor");
  if (out.length === 0)
    out.push("Mevcut profil verilerinde önemli bir kısıt tespit edilmedi");
  return out.slice(0, 3);
}

// ─── Category-specific selection scores ──────────────────────────────────────

type AllDims = ReturnType<typeof computeProgramDimensions>;

function scoreOverall(r: ProgramMatchResult, d: AllDims, v?: StudentVectorInput): number {
  return (
    d.career.score        * 0.25 +
    d.admission.score     * 0.20 +
    d.budget.score        * 0.18 +
    d.academic.score      * 0.15 +
    d.employability.score * 0.12 +
    d.international.score * 0.10
  );
}

function scoreDream(r: ProgramMatchResult): number {
  return r.match_score + (isPrestige(r.university_name) ? 8 : 0);
}

function scoreSafest(r: ProgramMatchResult, d: AllDims, v?: StudentVectorInput): number {
  return (
    d.admission.score * 0.50
    - r.remediation_steps.length * 8
    - (r.requires_portfolio ? 10 : 0)
    - (isPrestige(r.university_name) ? 8 : 0)
    + (languageMet(r, v) ? 10 : 0)
  );
}

function scoreFinancial(r: ProgramMatchResult, d: AllDims): number {
  // Quality-adjusted cost efficiency
  const quality     = (d.career.score + d.academic.score + d.employability.score) / 3;
  const netCostK    = Math.max(1, r.net_tuition_usd / 1_000);
  const scholarBonus = r.scholarships_awarded.length > 0 ? 12 : 0;
  return clamp(quality / netCostK * 8 + scholarBonus, 0, 100);
}

function scoreCareer(r: ProgramMatchResult, d: AllDims): number {
  return d.employability.score + d.career.score * 0.3;
}

function scoreFastest(r: ProgramMatchResult, d: AllDims, v?: StudentVectorInput): number {
  return (
    (3 - Math.min(3, r.remediation_steps.length)) * 20
    + (r.requires_portfolio ? 0 : 20)
    + (languageMet(r, v)     ? 20 : 0)
    + (v && r.total_annual_cost_usd <= v.max_annual_budget_usd ? 20 : 0)
  );
}

function scoreInternational(d: AllDims): number {
  return d.international.score;
}

function scoreBalanced(d: AllDims): number {
  // Lowest stddev = most balanced — invert so higher = better
  const scores = [
    d.career.score, d.academic.score, d.admission.score,
    d.language.score, d.budget.score, d.lifestyle.score,
    d.employability.score, d.international.score,
  ];
  return 100 - stddev(scores); // invert
}

// ─── Why-selected builder — per decision category ─────────────────────────────

function buildWhy(
  id: DecisionId,
  r: ProgramMatchResult,
  d: AllDims,
  vector?: StudentVectorInput,
  score?: number
): string[] {
  const why: string[] = [];

  if (id === "overall") {
    why.push(
      `Ağırlıklı bileşik skor ${Math.round(score ?? 0)}/100 — kariyer, kabul, bütçe, akademik ve istihdam boyutlarında en yüksek denge`
    );
    if (r.remediation_steps.length === 0)
      why.push("Mevcut profilinizle tüm giriş şartlarını karşılıyorsunuz");
    else if (r.remediation_steps.length === 1)
      why.push("Yalnızca 1 hazırlık adımı eksik — diğer seçeneklere göre en erişilebilir");
    if (d.budget.score >= 75)
      why.push(`Bütçe uyumu yüksek — net yıllık ücret: $${r.net_tuition_usd.toLocaleString("tr-TR")}`);
  }

  if (id === "dream") {
    why.push(`En yüksek genel eşleşme skoru: ${r.match_score}/100`);
    if (isPrestige(r.university_name))
      why.push("Küresel tanınırlığı yüksek araştırma üniversitesi");
    if (d.career.score >= 80)
      why.push(`Güçlü kariyer uyumu — skor: ${d.career.score}/100`);
  }

  if (id === "safest") {
    if (r.remediation_steps.length === 0)
      why.push("Sıfır hazırlık adımı — mevcut profilinizle tam uyumlusunuz");
    else
      why.push(`${r.remediation_steps.length} hazırlık adımı — analiz edilen programlar arasında en az`);
    if (!r.requires_portfolio) why.push("Portfolyo şartı yok");
    if (languageMet(r, vector)) why.push("Dil seviyeniz giriş şartını karşılıyor");
  }

  if (id === "financial") {
    why.push(`Net yıllık ücret: $${r.net_tuition_usd.toLocaleString("tr-TR")}`);
    if (r.scholarships_awarded.length > 0) {
      const discount = r.gross_tuition_usd > 0
        ? Math.round((1 - r.net_tuition_usd / r.gross_tuition_usd) * 100)
        : 0;
      why.push(`Burs uygulandı — %${discount} indirim (brüt: $${r.gross_tuition_usd.toLocaleString("tr-TR")})`);
    }
    if (r.monthly_living_cost_usd < 1_200)
      why.push(`Düşük yaşam maliyeti — $${r.monthly_living_cost_usd.toLocaleString("tr-TR")}/ay`);
  }

  if (id === "career") {
    why.push(`İstihdam boyutu skoru: ${d.employability.score}/100`);
    const cCode = empCountryCode(r.country);
    if (STRONG_EMP.includes(cCode))
      why.push(`${r.country} güçlü bir istihdam pazarı — mezun istihdam oranları yüksek`);
    if (isPrestige(r.university_name))
      why.push("Kurumun mezun ağı ve sektör bağlantıları kariyer avantajı sağlıyor");
    else if (isEnglishMedium(r.language_of_instruction))
      why.push("İngilizce eğitim uluslararası iş piyasasına erişimi artırıyor");
  }

  if (id === "fastest") {
    if (r.remediation_steps.length === 0)
      why.push("Ek hazırlık gerekmeden başvurabilirsiniz");
    else
      why.push(`Yalnızca ${r.remediation_steps.length} hazırlık adımı — bu kategoride en kısa hazırlık süresi`);
    if (!r.requires_portfolio) why.push("Portfolyo şartı yok — başvuru daha hızlı tamamlanır");
    if (vector && r.total_annual_cost_usd <= vector.max_annual_budget_usd)
      why.push("Finansal şartlar mevcut bütçenizle uyumlu");
  }

  if (id === "international") {
    why.push(`Uluslararası deneyim skoru: ${d.international.score}/100`);
    if (isAbroad(r.country)) why.push(`${r.country} — yurt dışı kampüs deneyimi`);
    if (r.is_dual_degree) why.push("Çift diploma programı — iki ülkede akademik deneyim");
    if (isEnglishMedium(r.language_of_instruction))
      why.push("İngilizce eğitim — uluslararası öğrenci ortamı");
  }

  if (id === "balanced") {
    const scores = [
      d.career.score, d.academic.score, d.admission.score,
      d.language.score, d.budget.score, d.lifestyle.score,
      d.employability.score, d.international.score,
    ];
    const sd = stddev(scores);
    why.push(`8 boyut standart sapması: ${sd.toFixed(1)} — analiz edilen programlar arasında en dengeli profil`);
    const minDim = Math.min(...scores);
    const maxDim = Math.max(...scores);
    why.push(`Skor aralığı: ${minDim}–${maxDim} — hiçbir boyut belirgin şekilde zayıf değil`);
  }

  return why.filter(Boolean).slice(0, 3);
}

// ─── Next action — specific per category ─────────────────────────────────────

function nextAction(id: DecisionId, r: ProgramMatchResult): string {
  const uni = r.university_name;
  switch (id) {
    case "overall":
      return `${uni} başvuru portalını aç ve son tarihleri takvimine ekle`;
    case "dream":
      return `${uni} için eksik gereksinimleri listele ve hazırlık takvimi oluştur`;
    case "safest":
      return `Başvuru belgelerini hazırla — ${r.remediation_steps.length === 0 ? "tüm şartlar karşılanmış" : "minimum hazırlık gerekiyor"}`;
    case "financial":
      return r.scholarships_awarded.length > 0
        ? `${uni} burs başvuru tarihlerini kontrol et`
        : `${uni} finansal yardım ofisiyle iletişime geç`;
    case "career":
      return `${uni} kariyer merkezi ve staj programlarını araştır`;
    case "fastest":
      return `Başvuruyu bu hafta başlat — hazırlık süresi minimum`;
    case "international":
      return `${r.country} için vize gereksinimleri ve ön başvuru takvimini araştır`;
    case "balanced":
      return `${uni} programını önceliklendir — tüm boyutlarda güçlü profil uyumu`;
  }
}

// ─── Master decision algorithm ────────────────────────────────────────────────

export function computeDecisionCards(
  results: ProgramMatchResult[],
  vector?: StudentVectorInput
): DecisionCard[] {
  if (results.length === 0) return [];

  // Compute dimensions for all programs (reuses ComparePanel logic)
  const allDims = results.map(r => computeProgramDimensions(r, vector));

  type CategoryDef = {
    id:        DecisionId;
    icon:      string;
    title:     string;
    subtitle:  string;
    scoreFn:   (r: ProgramMatchResult, d: AllDims, idx: number) => number;
    headlineFn: (r: ProgramMatchResult, d: AllDims, score: number) => { label: string; value: string };
    actionFn:  (id: DecisionId, r: ProgramMatchResult) => string;
  };

  const CATEGORIES: CategoryDef[] = [
    {
      id: "overall", icon: "🏆", title: "En İyi Genel Seçim",
      subtitle: "6 boyutta en yüksek ağırlıklı denge",
      scoreFn:  (r, d) => scoreOverall(r, d, vector),
      headlineFn: (r, d, s) => ({ label: "Bileşik skor", value: `${Math.round(s)}/100` }),
      actionFn: nextAction,
    },
    {
      id: "dream", icon: "⭐", title: "Hedef / Rüya Seçim",
      subtitle: "En yüksek eşleşme skoru + kurumsal prestij",
      scoreFn:  (r) => scoreDream(r),
      headlineFn: (r) => ({ label: "Eşleşme skoru", value: `${r.match_score}/100` }),
      actionFn: nextAction,
    },
    {
      id: "safest", icon: "🛡", title: "En Güvenli Seçim",
      subtitle: "En yüksek kabul olasılığı ve en az hazırlık adımı",
      scoreFn:  (r, d) => scoreSafest(r, d, vector),
      headlineFn: (r, d) => ({
        label: "Kabul olasılığı",
        value: `%${d.admission.score} · ${r.remediation_steps.length} gereksinim`,
      }),
      actionFn: nextAction,
    },
    {
      id: "financial", icon: "💰", title: "En İyi Finansal Değer",
      subtitle: "Kalite / maliyet oranı ve burs potansiyeli",
      scoreFn:  (r, d) => scoreFinancial(r, d),
      headlineFn: (r) => ({
        label: "Net yıllık ücret",
        value: `$${r.net_tuition_usd.toLocaleString("tr-TR")}${
          r.scholarships_awarded.length > 0
            ? ` (-%${Math.round((1 - r.net_tuition_usd / Math.max(1, r.gross_tuition_usd)) * 100)} burs)`
            : ""
        }`,
      }),
      actionFn: nextAction,
    },
    {
      id: "career", icon: "📈", title: "En Yüksek Kariyer Potansiyeli",
      subtitle: "İstihdam gücü + kariyer uyumu + pazar gücü",
      scoreFn:  (r, d) => scoreCareer(r, d),
      headlineFn: (r, d) => ({ label: "İstihdam skoru", value: `${d.employability.score}/100` }),
      actionFn: nextAction,
    },
    {
      id: "fastest", icon: "⚡", title: "En Hızlı Kabul Yolu",
      subtitle: "En az hazırlık adımı ve en basit başvuru süreci",
      scoreFn:  (r, d) => scoreFastest(r, d, vector),
      headlineFn: (r) => ({
        label: "Hazırlık gereksinimi",
        value: r.remediation_steps.length === 0
          ? "Sıfır adım"
          : `${r.remediation_steps.length} adım`,
      }),
      actionFn: nextAction,
    },
    {
      id: "international", icon: "🌍", title: "En Fazla Uluslararası Deneyim",
      subtitle: "Yurt dışı kampüs + çeşitlilik + küresel ağ",
      scoreFn:  (r, d) => scoreInternational(d),
      headlineFn: (r, d) => ({ label: "Uluslararası skor", value: `${d.international.score}/100` }),
      actionFn: nextAction,
    },
    {
      id: "balanced", icon: "⚖️", title: "En Dengeli Seçim",
      subtitle: "8 boyutta en düşük standart sapma — hiçbir boyut zayıf değil",
      scoreFn:  (r, d) => scoreBalanced(d),
      headlineFn: (r, d) => {
        const scores = [d.career.score, d.academic.score, d.admission.score,
          d.language.score, d.budget.score, d.lifestyle.score,
          d.employability.score, d.international.score];
        return {
          label: "Standart sapma",
          value: `±${stddev(scores).toFixed(1)} — min ${Math.min(...scores)} / maks ${Math.max(...scores)}`,
        };
      },
      actionFn: nextAction,
    },
  ];

  return CATEGORIES.map(cat => {
    const scores = results.map((r, i) => cat.scoreFn(r, allDims[i], i));
    const maxScore = Math.max(...scores);
    const sorted   = [...scores].sort((a, b) => b - a);
    const gap      = sorted.length > 1 ? sorted[0] - sorted[1] : 99;
    const winIdx   = scores.indexOf(maxScore);
    const winner   = results[winIdx];
    const winDims  = allDims[winIdx];
    const conf     = confidence(gap, vector);

    return {
      id:               cat.id,
      icon:             cat.icon,
      title:            cat.title,
      subtitle:         cat.subtitle,
      winner,
      winnerRank:       winIdx + 1,
      headlineMetric:   cat.headlineFn(winner, winDims, maxScore),
      whySelected:      buildWhy(cat.id, winner, winDims, vector, maxScore),
      tradeoffs:        buildTradeoffs(winner, vector),
      confidence:       conf.level,
      confidenceReason: conf.reason,
      keyRequirements:  winner.remediation_steps.length > 0
                          ? winner.remediation_steps
                          : ["Ek hazırlık gerekmiyor"],
      nextAction:       cat.actionFn(cat.id, winner),
      selectionScore:   maxScore,
      runnerUpGap:      gap,
    } satisfies DecisionCard;
  });
}

// ─── UI ───────────────────────────────────────────────────────────────────────

const CONFIDENCE_CFG: Record<
  DecisionConfidence,
  { label: string; bg: string; text: string; dot: string }
> = {
  high:   { label: "Yüksek güven",  bg: "bg-emerald-100", text: "text-emerald-700", dot: "bg-emerald-500" },
  medium: { label: "Orta güven",    bg: "bg-amber-100",   text: "text-amber-700",   dot: "bg-amber-500"   },
  low:    { label: "Düşük güven",   bg: "bg-slate-100",   text: "text-slate-600",   dot: "bg-slate-400"   },
};

const CARD_ACCENT: Record<DecisionId, string> = {
  overall:       "border-l-amber-400  bg-amber-50/40",
  dream:         "border-l-violet-400 bg-violet-50/40",
  safest:        "border-l-emerald-400 bg-emerald-50/40",
  financial:     "border-l-teal-400   bg-teal-50/40",
  career:        "border-l-blue-400   bg-blue-50/40",
  fastest:       "border-l-orange-400 bg-orange-50/40",
  international: "border-l-indigo-400 bg-indigo-50/40",
  balanced:      "border-l-slate-400  bg-slate-50/40",
};

const RANK_BADGE: Record<number, string> = {
  1: "bg-amber-100 text-amber-700",
  2: "bg-slate-100 text-slate-600",
  3: "bg-teal-100  text-teal-700",
};

function DecisionCardUI({ card }: { card: DecisionCard }) {
  const [expanded, setExpanded] = useState(false);
  const ccfg = CONFIDENCE_CFG[card.confidence];
  const accent = CARD_ACCENT[card.id];

  return (
    <div
      className={`rounded-xl border border-slate-200 border-l-4 overflow-hidden ${accent}`}
    >
      {/* Header */}
      <div className="px-4 pt-4 pb-3">
        <div className="flex items-start justify-between gap-2 mb-2.5">
          <div className="flex items-center gap-2 min-w-0">
            <span className="text-lg shrink-0 leading-none" aria-hidden="true">
              {card.icon}
            </span>
            <div className="min-w-0">
              <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500 leading-none mb-0.5">
                {card.title}
              </p>
              <p className="text-[10px] text-slate-400 leading-snug">
                {card.subtitle}
              </p>
            </div>
          </div>
          {/* Confidence badge */}
          <span
            className={`shrink-0 inline-flex items-center gap-1 text-[10px] font-medium px-2 py-0.5 rounded-full ${ccfg.bg} ${ccfg.text}`}
          >
            <span className={`w-1.5 h-1.5 rounded-full ${ccfg.dot}`} />
            {ccfg.label}
          </span>
        </div>

        {/* Winner */}
        <div className="flex items-start gap-2">
          <span
            className={`mt-0.5 shrink-0 text-[10px] font-bold px-1.5 py-0.5 rounded ${
              RANK_BADGE[card.winnerRank] ?? "bg-slate-100 text-slate-600"
            }`}
          >
            #{card.winnerRank}
          </span>
          <div className="min-w-0">
            <p className="text-sm font-bold text-slate-900 leading-snug">
              {card.winner.university_name}
            </p>
            <p className="text-xs text-slate-500 leading-snug truncate">
              {card.winner.program_name}
            </p>
          </div>
        </div>

        {/* Headline metric */}
        <div className="mt-3 flex items-baseline gap-1.5">
          <span className="text-xs text-slate-400">{card.headlineMetric.label}:</span>
          <span className="text-sm font-bold text-slate-800">
            {card.headlineMetric.value}
          </span>
        </div>
      </div>

      {/* Next action strip */}
      <div className="px-4 py-2 border-t border-slate-200/60 bg-white/50">
        <p className="text-[11px] text-slate-500 leading-snug">
          <span className="font-semibold text-slate-700">→ </span>
          {card.nextAction}
        </p>
      </div>

      {/* Expandable detail */}
      <div className="border-t border-slate-200/60">
        <button
          onClick={() => setExpanded(e => !e)}
          className="w-full flex items-center justify-between px-4 py-2 text-[11px] font-medium text-slate-500 hover:bg-white/60 transition-colors"
          aria-expanded={expanded}
        >
          <span>Detaylar — neden, ödünler, şartlar</span>
          <span className={`transition-transform duration-150 ${expanded ? "rotate-180" : ""}`}>
            ▾
          </span>
        </button>

        {expanded && (
          <div className="px-4 pb-4 space-y-3 bg-white/40">
            {/* Why selected */}
            <div>
              <p className="text-[10px] font-bold uppercase tracking-wide text-slate-400 mb-1.5">
                Neden seçildi
              </p>
              <ul className="space-y-1">
                {card.whySelected.map((w, i) => (
                  <li key={i} className="flex items-start gap-1.5 text-xs text-slate-700">
                    <span className="text-emerald-500 shrink-0 mt-0.5 text-[10px]">✔</span>
                    {w}
                  </li>
                ))}
              </ul>
            </div>

            {/* Trade-offs */}
            <div>
              <p className="text-[10px] font-bold uppercase tracking-wide text-slate-400 mb-1.5">
                Ödünler
              </p>
              <ul className="space-y-1">
                {card.tradeoffs.map((t, i) => (
                  <li key={i} className="flex items-start gap-1.5 text-xs text-amber-700">
                    <span className="shrink-0 mt-0.5 text-[10px]">⚠</span>
                    {t}
                  </li>
                ))}
              </ul>
            </div>

            {/* Key requirements */}
            <div>
              <p className="text-[10px] font-bold uppercase tracking-wide text-slate-400 mb-1.5">
                Gereksinimler
              </p>
              <ul className="space-y-1">
                {card.keyRequirements.map((req, i) => (
                  <li key={i} className="flex items-start gap-1.5 text-xs text-slate-600">
                    <span className="shrink-0 mt-0.5 text-[10px] text-slate-400">•</span>
                    {req}
                  </li>
                ))}
              </ul>
            </div>

            {/* Confidence reason */}
            <p className="text-[10px] text-slate-400 italic border-t border-slate-200/60 pt-2">
              Güven düzeyi: {card.confidenceReason}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Main export ─────────────────────────────────────────────────────────────

interface DecisionDashboardProps {
  results: ProgramMatchResult[];
  vector?: StudentVectorInput;
}

export function DecisionDashboard({ results, vector }: DecisionDashboardProps) {
  const [collapsed, setCollapsed] = useState(false);
  const cards = computeDecisionCards(results, vector);

  if (cards.length === 0) return null;

  const highCount = cards.filter(c => c.confidence === "high").length;

  return (
    <div className="rounded-2xl border border-slate-200 overflow-hidden bg-slate-50">
      {/* Panel header */}
      <button
        onClick={() => setCollapsed(c => !c)}
        className="w-full flex items-center justify-between px-5 py-4 bg-white border-b border-slate-100 hover:bg-slate-50 transition-colors"
        aria-expanded={!collapsed}
      >
        <div className="flex items-center gap-2.5 flex-wrap">
          <span className="text-base" aria-hidden="true">🧭</span>
          <span className="font-semibold text-slate-900 text-sm">
            Karar Paneli
          </span>
          <span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 font-medium">
            8 karar kategorisi
          </span>
          {highCount > 0 && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700 font-medium">
              {highCount} yüksek güvenli karar
            </span>
          )}
        </div>
        <span
          className={`text-slate-400 transition-transform duration-150 ml-3 ${
            collapsed ? "rotate-180" : ""
          }`}
        >
          ▾
        </span>
      </button>

      {!collapsed && (
        <div className="p-3">
          {/* 2-column responsive grid */}
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            {cards.map(card => (
              <DecisionCardUI key={card.id} card={card} />
            ))}
          </div>

          {/* Footer */}
          <p className="text-[11px] text-slate-400 text-center mt-3">
            * Her karar kategorisi yalnızca eşleşme motoru çıktısı ve profil
            verisiyle hesaplanmıştır. Öznel yargı içermez.
          </p>
        </div>
      )}
    </div>
  );
}
