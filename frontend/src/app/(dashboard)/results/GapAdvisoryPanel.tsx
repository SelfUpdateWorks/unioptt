"use client";

import { useState } from "react";
import type { ProgramMatchResult, StudentVectorInput } from "@/lib/types";

// ─── Types ────────────────────────────────────────────────────────────────────

type GapType = "language" | "portfolio" | "gpa" | "math" | "budget" | "assessment";
type Priority = "high" | "medium" | "low";

interface ActionStep {
  step: number;
  text: string;
}

interface GapAdvisory {
  type: GapType;
  title: string;
  icon: string;
  current: string;
  target: string;
  priority: Priority;
  effortLabel: string;
  programsAffected: number;
  impactLabel: string;
  actions: ActionStep[];
}

// ─── CEFR helpers ────────────────────────────────────────────────────────────

const CEFR_ORDER = ["A1", "A2", "B1", "B2", "C1", "C2"] as const;

function cefrRank(level: string): number {
  const idx = CEFR_ORDER.findIndex(l => l === level?.toUpperCase());
  return idx === -1 ? 0 : idx;
}

function languageEffortLabel(from: string, to: string): string {
  const delta = cefrRank(to) - cefrRank(from);
  if (delta <= 0) return "";
  if (delta === 1) return "4–8 ay";
  if (delta === 2) return "8–14 ay";
  return "14–24 ay";
}

function isEnglishMedium(lang: string): boolean {
  return /^en(g(lish)?)?$/i.test(lang?.trim() ?? "");
}

// ─── Advisory computation — all evidence from live data only ─────────────────

export function computeAdvisories(
  results: ProgramMatchResult[],
  vector: StudentVectorInput
): GapAdvisory[] {
  const advisories: GapAdvisory[] = [];

  // ── 1. Language ─────────────────────────────────────────────────────────────
  const enLang = vector.languages.find(
    l => l.language_code?.toUpperCase() === "EN"
  );
  const enLevel = enLang?.cefr_level?.toUpperCase() ?? "A2";
  const TARGET_CEFR = "B2";

  if (cefrRank(enLevel) < cefrRank(TARGET_CEFR)) {
    const affected = results.filter(r =>
      isEnglishMedium(r.language_of_instruction)
    );
    if (affected.length > 0) {
      const effort = languageEffortLabel(enLevel, TARGET_CEFR);
      const priority: Priority =
        affected.length >= 8 ? "high" : affected.length >= 3 ? "medium" : "low";

      advisories.push({
        type: "language",
        title: "İngilizce Dil Seviyesi",
        icon: "🗣",
        current: enLevel,
        target: TARGET_CEFR,
        priority,
        effortLabel: effort,
        programsAffected: affected.length,
        impactLabel: `${affected.length} İngilizce program şu anda bu nedenle kısıtlanıyor`,
        actions: [
          {
            step: 1,
            text: `Cambridge B2 First veya IELTS 5.5 sınavına ${effort} içinde hazırlan`,
          },
          {
            step: 2,
            text: "Günlük 45–60 dakika aktif İngilizce pratiği yap (okuma, dinleme, yazma)",
          },
          {
            step: 3,
            text: "Dil kursuna kayıt ol veya çevrimiçi kaynaklarla takviye yap",
          },
        ],
      });
    }
  }

  // ── 2. Portfolio ────────────────────────────────────────────────────────────
  const portfolioPrograms = results.filter(r => r.requires_portfolio);
  if (portfolioPrograms.length > 0) {
    const priority: Priority =
      portfolioPrograms.length >= 5
        ? "high"
        : portfolioPrograms.length >= 2
        ? "medium"
        : "low";

    advisories.push({
      type: "portfolio",
      title: "Portfolyo Eksikliği",
      icon: "🎨",
      current: "Portfolyo belirtilmemiş",
      target: "3–5 örnek çalışma",
      priority,
      effortLabel: "2–3 ay",
      programsAffected: portfolioPrograms.length,
      impactLabel: `${portfolioPrograms.length} program başvurusunda portfolyo zorunlu`,
      actions: [
        {
          step: 1,
          text: "En az 3–5 kişisel proje veya tasarım çalışması hazırla",
        },
        {
          step: 2,
          text: "Çalışmaları Behance, GitHub veya kişisel bir site üzerinden yayınla",
        },
        {
          step: 3,
          text: "Her projeye süreç anlatımı ve karar gerekçesi ekle",
        },
      ],
    });
  }

  // ── 3. Budget ────────────────────────────────────────────────────────────────
  const overBudget = results.filter(
    r => r.total_annual_cost_usd > vector.max_annual_budget_usd
  );
  if (overBudget.length > 0) {
    const withScholarships = overBudget.filter(
      r => r.scholarships_awarded.length > 0
    );
    const avgExcess = Math.round(
      overBudget.reduce(
        (sum, r) =>
          sum + (r.total_annual_cost_usd - vector.max_annual_budget_usd),
        0
      ) / overBudget.length
    );
    const priority: Priority =
      overBudget.length >= 10
        ? "high"
        : overBudget.length >= 4
        ? "medium"
        : "low";

    advisories.push({
      type: "budget",
      title: "Bütçe Kısıtı",
      icon: "💰",
      current: `$${vector.max_annual_budget_usd.toLocaleString("tr-TR")} / yıl`,
      target: "Burs veya ek finansman",
      priority,
      effortLabel: "3–6 ay (başvuru süreci)",
      programsAffected: overBudget.length,
      impactLabel: `${overBudget.length} program yıllık bütçenin ortalama $${avgExcess.toLocaleString("tr-TR")} üzerinde`,
      actions: [
        {
          step: 1,
          text:
            withScholarships.length > 0
              ? `${withScholarships.length} kısıtlı programın burs imkânlarını araştır`
              : "Hedef üniversitelerin burs departmanlarına başvur",
        },
        {
          step: 2,
          text: "Hedef ülkelerin devlet burs programlarını incele (DAAD, Erasmus+, Türkiye Bursları)",
        },
        {
          step: 3,
          text: "Bütçe dahilindeki 💎 Gizli Fırsatlar kategorisini öncelikli değerlendir",
        },
      ],
    });
  }

  // ── 4. GPA ────────────────────────────────────────────────────────────────────
  const gpaGapPrograms = results.filter(r =>
    r.remediation_steps.some(s =>
      /gpa|grade|transcript|not ortalama|akademik ort/i.test(s)
    )
  );
  if (gpaGapPrograms.length > 0) {
    const priority: Priority =
      gpaGapPrograms.length >= 6
        ? "high"
        : gpaGapPrograms.length >= 2
        ? "medium"
        : "low";

    advisories.push({
      type: "gpa",
      title: "Akademik Ortalama (GPA)",
      icon: "📚",
      current: `${vector.gpa_unweighted.toFixed(2)} GPA`,
      target: "Yükseltilmeli",
      priority,
      effortLabel: "1–2 dönem",
      programsAffected: gpaGapPrograms.length,
      impactLabel: `${gpaGapPrograms.length} programda akademik ortalama ölçüt altında`,
      actions: [
        {
          step: 1,
          text: "Akademik danışmanla bireysel güçlendirme planı oluştur",
        },
        {
          step: 2,
          text: "Sonraki dönem tüm dersler için haftalık çalışma takvimi belirle",
        },
        {
          step: 3,
          text: "Başvuru mektubunda referans ve extrakuriküler aktivitelerle dengeyi telafi et",
        },
      ],
    });
  }

  // ── 5. Mathematics ────────────────────────────────────────────────────────────
  const mathGapPrograms = results.filter(r =>
    r.remediation_steps.some(s =>
      /math|calculus|matematik|sayısal|quantitative|algebra/i.test(s)
    )
  );
  if (mathGapPrograms.length > 0) {
    const priority: Priority =
      mathGapPrograms.length >= 5
        ? "high"
        : mathGapPrograms.length >= 2
        ? "medium"
        : "low";

    advisories.push({
      type: "math",
      title: "Sayısal Hazırlık",
      icon: "📐",
      current: "Geliştirme gerekiyor",
      target: "Üniversite giriş düzeyi",
      priority,
      effortLabel: "1 dönem",
      programsAffected: mathGapPrograms.length,
      impactLabel: `${mathGapPrograms.length} program için sayısal hazırlık eksik`,
      actions: [
        {
          step: 1,
          text: "Khan Academy veya Coursera üzerinden üniversite hazırlık matematik kursu tamamla",
        },
        {
          step: 2,
          text: "Özel ders veya akran grupları ile düzenli pratik yap",
        },
        {
          step: 3,
          text: "Programa kayıt öncesinde hazırlık kursunu tamamlamayı hedefle",
        },
      ],
    });
  }

  // ── 6. Missing assessments ───────────────────────────────────────────────────
  const riasecAssessed = [
    vector.realistic,
    vector.investigative,
    vector.artistic,
    vector.social,
    vector.enterprising,
    vector.conventional,
  ].some(s => s !== 50);

  const bigFiveAssessed = [
    vector.openness,
    vector.conscientiousness,
    vector.extraversion,
    vector.agreeableness,
    vector.emotional_stability,
  ].some(s => s !== 50);

  // The MPQ-40 was retired: it could not move any ranking, and its scores
  // were being reported against norms that do not exist. Two batteries are
  // live, so the denominator here is 2.
  //
  // Minutes are derived from the item counts the student actually answers —
  // RIASEC 30 items, OFFPP-37 46 items, at roughly five seconds an item.
  // The old figure multiplied a flat 15–20 minutes per battery and told
  // students a seven-minute task would take an hour.
  const BATTERIES: { assessed: boolean; name: string; minutes: number }[] = [
    { assessed: riasecAssessed,  name: "Kariyer İlgi Envanteri (RIASEC)", minutes: 3 },
    { assessed: bigFiveAssessed, name: "Kişilik Profili (OFFPP-37)",      minutes: 4 },
  ];
  const missingBatteries = BATTERIES.filter(b => !b.assessed);
  const missingNames = missingBatteries.map(b => b.name);
  const totalBatteries = BATTERIES.length;
  const missingMinutes = missingBatteries.reduce((s, b) => s + b.minutes, 0);

  if (missingNames.length > 0) {
    const priority: Priority = missingNames.length === totalBatteries ? "high" : "medium";

    advisories.push({
      type: "assessment",
      title: "Eksik Değerlendirmeler",
      icon: "🧠",
      current: `${totalBatteries - missingNames.length} / ${totalBatteries} tamamlandı`,
      target: `${totalBatteries} / ${totalBatteries} tamamlandı`,
      priority,
      effortLabel: `${missingMinutes}–${missingMinutes + 3} dakika`,
      programsAffected: results.length,
      impactLabel: `Tüm öneriler eksik verilerle üretildi — tamamlamak doğruluğu artırır`,
      actions: missingNames.map((name, i) => ({
        step: i + 1,
        text: `"${name}" değerlendirmesini profil sayfasından tamamla`,
      })),
    });
  }

  // Sort: high → medium → low
  const priorityOrder: Record<Priority, number> = { high: 0, medium: 1, low: 2 };
  return advisories.sort(
    (a, b) => priorityOrder[a.priority] - priorityOrder[b.priority]
  );
}

// ─── Priority badge ───────────────────────────────────────────────────────────

const PRIORITY_CONFIG: Record<
  Priority,
  { label: string; bg: string; text: string; dot: string }
> = {
  high:   { label: "Yüksek Öncelik",  bg: "bg-rose-100",   text: "text-rose-700",   dot: "bg-rose-500"   },
  medium: { label: "Orta Öncelik",    bg: "bg-amber-100",  text: "text-amber-700",  dot: "bg-amber-500"  },
  low:    { label: "Düşük Öncelik",   bg: "bg-slate-100",  text: "text-slate-600",  dot: "bg-slate-400"  },
};

// ─── Single advisory card ─────────────────────────────────────────────────────

function AdvisoryCard({ advisory }: { advisory: GapAdvisory }) {
  const [expanded, setExpanded] = useState(false);
  const pCfg = PRIORITY_CONFIG[advisory.priority];

  return (
    <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
      {/* Header row */}
      <div className="flex items-start gap-3 px-4 pt-4 pb-3">
        {/* Icon */}
        <span
          className="text-xl shrink-0 leading-none mt-0.5"
          aria-hidden="true"
        >
          {advisory.icon}
        </span>

        {/* Title + priority badge */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap mb-1">
            <span className="font-semibold text-slate-900 text-sm">
              {advisory.title}
            </span>
            <span
              className={`inline-flex items-center gap-1 text-xs font-medium px-2 py-0.5 rounded-full ${pCfg.bg} ${pCfg.text}`}
            >
              <span className={`w-1.5 h-1.5 rounded-full ${pCfg.dot}`} />
              {pCfg.label}
            </span>
          </div>

          {/* Impact statement */}
          <p className="text-xs text-slate-500 leading-snug">
            {advisory.impactLabel}
          </p>
        </div>
      </div>

      {/* Current → Target + metrics row */}
      <div className="flex items-stretch gap-0 border-t border-slate-100 divide-x divide-slate-100">
        {/* Current → Target */}
        <div className="flex-1 px-4 py-3 min-w-0">
          <p className="text-xs text-slate-400 mb-1.5 font-medium">
            Mevcut → Hedef
          </p>
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-sm font-semibold text-rose-600 bg-rose-50 px-2 py-0.5 rounded-md">
              {advisory.current}
            </span>
            <span className="text-slate-300 text-xs">→</span>
            <span className="text-sm font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-md">
              {advisory.target}
            </span>
          </div>
        </div>

        {/* Effort */}
        <div className="px-4 py-3 shrink-0 text-center min-w-[110px]">
          <p className="text-xs text-slate-400 mb-1 font-medium">
            Tahmini süre
          </p>
          <p className="text-sm font-semibold text-slate-700">
            {advisory.effortLabel}
          </p>
        </div>

        {/* Programs affected */}
        <div className="px-4 py-3 shrink-0 text-center min-w-[90px]">
          <p className="text-xs text-slate-400 mb-1 font-medium">
            Etkilen.
          </p>
          <p className="text-sm font-semibold text-slate-700">
            {advisory.programsAffected} program
          </p>
        </div>
      </div>

      {/* Actions toggle */}
      <div className="border-t border-slate-100">
        <button
          onClick={() => setExpanded(e => !e)}
          className="w-full flex items-center justify-between px-4 py-2.5 text-xs font-medium text-slate-500 hover:bg-slate-50 transition-colors"
          aria-expanded={expanded}
        >
          <span className="flex items-center gap-1.5">
            <span className="text-slate-400">→</span>
            Önerilen adımlar ({advisory.actions.length})
          </span>
          <span
            className={`text-slate-400 transition-transform duration-150 ${
              expanded ? "rotate-180" : ""
            }`}
          >
            ▾
          </span>
        </button>

        {expanded && (
          <div className="px-4 pb-4 pt-1 space-y-2.5">
            {advisory.actions.map(action => (
              <div key={action.step} className="flex items-start gap-3">
                <span className="shrink-0 w-5 h-5 rounded-full bg-slate-900 text-white text-[10px] font-bold flex items-center justify-center mt-0.5">
                  {action.step}
                </span>
                <p className="text-xs text-slate-600 leading-relaxed">
                  {action.text}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Main panel ───────────────────────────────────────────────────────────────

interface GapAdvisoryPanelProps {
  results: ProgramMatchResult[];
  vector: StudentVectorInput;
}

export function GapAdvisoryPanel({ results, vector }: GapAdvisoryPanelProps) {
  const [collapsed, setCollapsed] = useState(false);
  const advisories = computeAdvisories(results, vector);

  // Nothing to show → all gaps resolved
  if (advisories.length === 0) {
    return (
      <div className="flex items-center gap-3 px-4 py-3.5 rounded-2xl bg-emerald-50 border border-emerald-200">
        <span className="text-lg shrink-0">✅</span>
        <div className="min-w-0">
          <p className="text-sm font-semibold text-emerald-800">
            Profilin eksiksiz görünüyor
          </p>
          <p className="text-xs text-emerald-600 mt-0.5">
            Mevcut profil verilerine göre önemli bir kısıt tespit edilmedi.
          </p>
        </div>
      </div>
    );
  }

  const highCount = advisories.filter(a => a.priority === "high").length;

  return (
    <div className="rounded-2xl border border-slate-200 overflow-hidden bg-slate-50">
      {/* Panel header */}
      <button
        onClick={() => setCollapsed(c => !c)}
        className="w-full flex items-center justify-between px-5 py-4 bg-white border-b border-slate-100 hover:bg-slate-50 transition-colors"
        aria-expanded={!collapsed}
      >
        <div className="flex items-center gap-2.5 flex-wrap">
          <span className="text-base" aria-hidden="true">🎯</span>
          <span className="font-semibold text-slate-900 text-sm">
            Sıradaki Adımlar — Eşleşmeleri Güçlendir
          </span>
          {/* badges */}
          <span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 font-medium">
            {advisories.length} eylem alanı
          </span>
          {highCount > 0 && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-rose-100 text-rose-700 font-medium">
              {highCount} yüksek öncelikli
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

      {/* Cards */}
      {!collapsed && (
        <div className="p-3 space-y-2.5">
          {advisories.map(advisory => (
            <AdvisoryCard key={advisory.type} advisory={advisory} />
          ))}

          {/* Footer note */}
          <p className="text-[11px] text-slate-400 text-center pt-1">
            * Tavsiyeler mevcut profil verisi ve eşleşme motoru çıktısından
            türetilmiştir. Kişisel eğitim planı için bir danışmana başvurun.
          </p>
        </div>
      )}
    </div>
  );
}
