"use client";
/**
 * use-prepare.ts
 * Hook for the Prepare workspace page.
 *
 * Flow:
 *   1. Try GET /api/match/prepare/{programSlug}
 *   2. On success → return real PrepareResponse (isMock=false)
 *   3. On failure → return MOCK_PREPARE_RESPONSE stamped with the real
 *      program summary from the shortlist entry (isMock=true)
 *
 * The mock lets the full UI render and demonstrate all 9 sections while
 * the backend preparation.py endpoint is being built. No business logic
 * is replicated here — tasks, readiness, and timeline are all hardcoded
 * fixtures, not computed from student data.
 */
import { useState, useEffect } from "react";
import { prepareApi } from "./api";
import type { PrepareResponse, ShortlistEntry } from "./types";

// ── Static mock fixture ───────────────────────────────────────────────────────
// Represents a Turkish student (B1 German, adequate budget) applying to
// TU Berlin Computer Science. Demonstrates all 9 sections with realistic data.
//
// Verification records in the mock reflect realistic provenance:
//   Language, Documents, Platform → Inferred (country_default) — standard German defaults
//   Academic (Studienkolleg)      → Inferred (engine signal from matching engine)
//   Deadline                      → Unknown  (no data at all)
//   Financial                     → Inferred (computed from student budget + program cost)
//   Portfolio                     → Inferred (matches engine.requires_portfolio = false)

// Shared sentinel records used across the mock — mirror schemas/requirements.py sentinels.
const _UNKNOWN_V = {
  status:        "Unknown"          as const,
  source:        "unknown"          as const,
  source_url:    null,
  last_verified: null,
  confidence:    "none"             as const,
  notes:         null,
};
const _INFERRED_COUNTRY_V = {
  status:        "Inferred"         as const,
  source:        "country_default"  as const,
  source_url:    null,
  last_verified: null,
  confidence:    "low"              as const,
  notes:         null,
};
const _INFERRED_ENGINE_V = {
  status:        "Inferred"         as const,
  source:        "inferred"         as const,
  source_url:    null,
  last_verified: null,
  confidence:    "medium"           as const,
  notes:         null,
};

const MOCK_BASE: PrepareResponse = {
  meta: {
    schema_version: 1,
    generated_at: new Date().toISOString(),
    student_id:   "demo",
    program_slug: "demo",
  },
  program: {
    university_name:          "TU Berlin",
    program_name:             "Computer Science (B.Sc.)",
    country:                  "Germany",
    city:                     "Berlin",
    flag_emoji:               "🇩🇪",
    degree_level:             "Bachelor's",
    duration_years:           3,
    language_of_instruction:  "German",
    match_score:              78,
    pathway_type:             "Studienkolleg",
    is_dual_degree:           false,
    gross_tuition_usd:        3000,
    net_tuition_usd:          0,
    total_annual_cost_usd:    17400,
    monthly_living_cost_usd:  1450,
  },
  readiness: {
    overall_readiness:         34,
    label:                     "Önemli Adımlar Gerekli",
    color:                     "orange",
    completed_percentage:      33,
    estimated_ready_in_months: 30,
    recommended_next_action: {
      task_id:                    "t_lang_de_to_c1",
      title:                      "Almanca C1 seviyesine ulaş",
      category:                   "language",
      priority:                   "critical",
      estimated_duration_months:  18,
      cta_label:                  null,
      cta_url:                    null,
    },
  },
  completed_requirements: [
    {
      category: "financial", label: "Finansal Durum",
      detail: "Yıllık $17,400 maliyeti bütçen karşılıyor.", icon: "💰",
      // Financial is computed from known budget/cost values — Inferred (engine signal).
      req_verification: _INFERRED_ENGINE_V,
    },
    {
      category: "portfolio", label: "Portfolyo",
      detail: "Bu program portfolyo gerektirmiyor.", icon: "🎨",
      // Portfolio requirement derived from match_result.requires_portfolio signal — Inferred.
      req_verification: _INFERRED_ENGINE_V,
    },
  ],
  missing_requirements: [
    {
      category: "language", label: "Dil Şartı", severity: "critical", is_blocking: true,
      detail:   "Almanca C1 gerekiyor — şu an B1 seviyesindesin. 2 CEFR seviyesi açık.",
      task_ids: ["t_lang_de_to_c1"], icon: "🌐",
      // min_cefr came from _DEFAULT_MIN_CEFR["DE"] country table — Inferred.
      req_verification: _INFERRED_COUNTRY_V,
    },
    {
      category: "academic", label: "Akademik Hazırlık", severity: "critical", is_blocking: true,
      detail:   "Studienkolleg hazırlık yılı gerekiyor (Almanya direkt giriş şartı).",
      task_ids: ["t_studienkolleg"], icon: "🎓",
      // Studienkolleg comes from match_result.remediation_steps (matching engine) — Inferred.
      req_verification: _INFERRED_ENGINE_V,
    },
    {
      category: "documents", label: "Belgeler", severity: "medium", is_blocking: false,
      detail:   "Diploma apostili ve transkript hazırlanmalı.",
      task_ids: ["t_doc_apostille"], icon: "📄",
      // Documents from _COUNTRY_DOCS["Germany"] table — Inferred.
      req_verification: _INFERRED_COUNTRY_V,
    },
    {
      category: "application", label: "Başvuru", severity: "critical", is_blocking: true,
      detail:   "Başvuru tarihi bilinmiyor. Tüm planlama bu bilgiye bağlı.",
      task_ids: ["t_deadline_verify", "t_platform_uniassist"], icon: "📋",
      // Deadline is completely Unknown; platform is inferred from country defaults.
      req_verification: _UNKNOWN_V,
    },
  ],
  tasks: [
    {
      task_id: "t_deadline_verify", category: "application",
      priority: "critical", is_blocking: true,
      title:            "Başvuru tarihini öğren",
      reason:           "Bu programın başvuru tarihi henüz doğrulanmamış.",
      estimated_impact: "Bitiş tarihini bilmek tüm hazırlık planını netleştirir.",
      completion_rule:  "Üniversitenin web sitesinde resmi tarihi bul ve not et.",
      estimated_duration_months: 0,
      effort_level: "low", effort_label: "Düşük Efor",
      depends_on: [], cta_label: "TU Berlin", cta_url: "https://www.tu-berlin.de/menue/studium/studienbuero/",
      timeline_start_month: 0, timeline_end_month: 0, is_on_critical_path: true,
      // Deadline task generated because deadline is Unknown → carries Unknown verification.
      req_verification: _UNKNOWN_V,
    },
    {
      task_id: "t_lang_de_to_c1", category: "language",
      priority: "critical", is_blocking: true,
      title:            "Almanca C1 seviyesine ulaş",
      reason:           "TU Berlin Bilgisayar Mühendisliği için Almanca C1 gerekiyor. Şu an B1 seviyesindesin.",
      estimated_impact: "Dil şartını karşılamak başvuru için zorunlu bir ön koşul.",
      completion_rule:  "TestDaF TDN-4 veya DSH-2 başarısıyla tamamlanmış olmalı.",
      estimated_duration_months: 18,
      effort_level: "high", effort_label: "Yüksek Efor",
      depends_on: [], cta_label: null, cta_url: null,
      timeline_start_month: 0, timeline_end_month: 18, is_on_critical_path: true,
      // min_cefr from _DEFAULT_MIN_CEFR["DE"] country default → Inferred.
      req_verification: _INFERRED_COUNTRY_V,
    },
    {
      task_id: "t_studienkolleg", category: "academic",
      priority: "critical", is_blocking: true,
      title:            "Studienkolleg hazırlık programını tamamla",
      reason:           "Almanya'da lisans başvurusu için Türk diplomasıyla Studienkolleg şart.",
      estimated_impact: "Feststellungsprüfung mezuniyeti tüm Alman devlet üniversitelerine başvuru hakkı verir.",
      completion_rule:  "Feststellungsprüfung (FSP) sınavını geçmiş olmalısın.",
      estimated_duration_months: 12,
      effort_level: "high", effort_label: "Yüksek Efor",
      depends_on: ["t_lang_de_to_c1"], cta_label: null, cta_url: null,
      timeline_start_month: 18, timeline_end_month: 30, is_on_critical_path: true,
      // From match_result.remediation_steps (matching engine signal) → Inferred.
      req_verification: _INFERRED_ENGINE_V,
    },
    {
      task_id: "t_doc_apostille", category: "documents",
      priority: "medium", is_blocking: false,
      title:            "Belgeleri hazırla (apostil + transkript)",
      reason:           "Uni-Assist başvurusu apostilli diploma ve transkript gerektirir.",
      estimated_impact: "Belgelerin hazır olması başvuru sürecini hızlandırır.",
      completion_rule:  "Apostilli diploma ve onaylı transkript elden hazır olmalı.",
      estimated_duration_months: 2,
      effort_level: "medium", effort_label: "Orta Efor",
      depends_on: [], cta_label: null, cta_url: null,
      timeline_start_month: 0, timeline_end_month: 2, is_on_critical_path: false,
      // From _COUNTRY_DOCS["Germany"] country default → Inferred.
      req_verification: _INFERRED_COUNTRY_V,
    },
    {
      task_id: "t_platform_uniassist", category: "application",
      priority: "high", is_blocking: false,
      title:            "Uni-Assist hesabı aç",
      reason:           "Almanya'daki çoğu üniversite Uni-Assist üzerinden başvuru alıyor.",
      estimated_impact: "Hesabın hazır olması başvuru sürecini hızlandırır.",
      completion_rule:  "uni-assist.de'de hesap açılmış ve e-posta doğrulanmış olmalı.",
      estimated_duration_months: 0,
      effort_level: "low", effort_label: "Düşük Efor",
      depends_on: [], cta_label: "Uni-Assist", cta_url: "https://www.uni-assist.de/",
      timeline_start_month: 0, timeline_end_month: 0, is_on_critical_path: false,
      // From _COUNTRY_PLATFORM["Germany"] → Inferred.
      req_verification: _INFERRED_COUNTRY_V,
    },
  ],
  warnings: [
    {
      code: "DEADLINE_UNKNOWN",
      message: "Bu programın başvuru tarihi henüz doğrulanmamış. Önce tarihi öğrenmeden kesin plan kurmak zor.",
      severity: "error", category: "application",
      action_label: "Tarihi doğrula", action_url: "https://www.tu-berlin.de/menue/studium/studienbuero/",
    },
    {
      code: "REQUIREMENTS_INFERRED",
      message: "Dil şartı TU Berlin'in resmi sayfasından değil, Almanya genelinden tahmin edildi. Doğrulaman önerilir.",
      severity: "warning", category: "language",
      action_label: null, action_url: null,
    },
  ],
  scholarships: {
    auto_awarded: [],
    apply_required: [
      { name: "DAAD Scholarship", amount_label: null, notes: "Almanya'da lisans öğrencileri için başvuru bazlı burs.", task_id: null },
    ],
  },
  application: {
    platform: {
      name: "Uni-Assist", primary_url: "https://www.uni-assist.de/",
      direct_application_url: null,
      is_inferred: true,                // Deprecated — kept for backward compat
      verification: _INFERRED_COUNTRY_V, // From _COUNTRY_PLATFORM["Germany"]
    },
    deadlines: [],
    rolling_admissions: false,
    required_documents: [
      {
        doc_id: "apostille_diploma", label: "Diploma Apostili",
        is_inferred: true,                // Deprecated
        verification: _INFERRED_COUNTRY_V,
      },
      {
        doc_id: "transcript", label: "Transkript",
        is_inferred: true,
        verification: _INFERRED_COUNTRY_V,
      },
      {
        doc_id: "language_cert", label: "Dil Sertifikası (TestDaF/DSH)",
        is_inferred: false,               // Language cert requirement is well-known
        verification: _INFERRED_ENGINE_V, // Still inferred — from engine signal, not official page
      },
    ],
  },
  timeline: {
    total_months: 30,
    phases: [
      { label: "Hemen Başla", month_range: [0, 1],   task_ids: ["t_deadline_verify", "t_lang_de_to_c1", "t_doc_apostille", "t_platform_uniassist"] },
      { label: "Bu Dönem",    month_range: [2, 5],   task_ids: [] },
      { label: "Orta Vadeli", month_range: [6, 11],  task_ids: [] },
      { label: "Uzun Vadeli", month_range: [12, 30], task_ids: ["t_studienkolleg"] },
    ],
    critical_path_task_ids: ["t_lang_de_to_c1", "t_studienkolleg"],
  },
  data_quality: {
    confidence: "low",
    confidence_reasons: [
      "Başvuru tarihi bilinmiyor — hazırlık takvimi doğru hesaplanamıyor.",
      "Program gereksinimleri resmi kaynaktan girilmemiş.",
    ],
    sections: {
      language: {
        source: "country_default", source_url: null, last_verified: null, confidence: "low",
        verification_status: "Inferred",   // _DEFAULT_MIN_CEFR["DE"] — country table
      },
      academic: {
        source: "inferred", source_url: null, last_verified: "2025-03-01", confidence: "medium",
        verification_status: "Inferred",   // match_result.remediation_steps
      },
      portfolio: {
        source: "unknown", source_url: null, last_verified: null, confidence: "none",
        verification_status: "Unknown",    // No data
      },
      financial: {
        source: "official", source_url: "https://www.tu-berlin.de/tuition", last_verified: "2025-11-01", confidence: "high",
        verification_status: "Needs Review", // official but last_verified > 365d ago from today (2026-07-20)
      },
      required_documents: {
        source: "country_default", source_url: null, last_verified: null, confidence: "low",
        verification_status: "Inferred",   // _COUNTRY_DOCS["Germany"]
      },
      application_platform: {
        source: "inferred", source_url: null, last_verified: null, confidence: "low",
        verification_status: "Inferred",   // _COUNTRY_PLATFORM["Germany"]
      },
      application_deadlines: {
        source: "unknown", source_url: null, last_verified: null, confidence: "none",
        verification_status: "Unknown",    // No deadline data at all
      },
    },
    generated_by: null,
  },
};

// ── Hook ─────────────────────────────────────────────────────────────────────

export interface UsePrepareResult {
  data:    PrepareResponse | null;
  loading: boolean;
  error:   string;
  isMock:  boolean;
}

/**
 * Fetches PrepareResponse for one shortlisted programme.
 * Falls back to MOCK_BASE (stamped with the real program summary from the
 * shortlist entry) when the backend endpoint is not yet available.
 */
export function usePrepare(
  programSlug: string | null,
  entry: ShortlistEntry | null,
): UsePrepareResult {
  const [data,    setData]    = useState<PrepareResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState("");
  const [isMock,  setIsMock]  = useState(false);

  useEffect(() => {
    if (!programSlug || !entry) {
      setData(null);
      return;
    }

    setLoading(true);
    setError("");
    setData(null);

    prepareApi.get(programSlug)
      .then(res => {
        setData(res);
        setIsMock(false);
      })
      .catch(() => {
        // Backend endpoint not yet available — use mock stamped with real entry data
        const mock: PrepareResponse = {
          ...MOCK_BASE,
          meta: {
            ...MOCK_BASE.meta,
            program_slug: programSlug,
            generated_at: new Date().toISOString(),
          },
          program: {
            ...MOCK_BASE.program,
            university_name:         entry.universityName,
            program_name:            entry.programmeName,
            country:                 entry.country,
            city:                    entry.city,
            match_score:             Math.round(entry.matchScore),
            language_of_instruction: entry.languageOfInstruction,
            net_tuition_usd:         entry.netTuitionUsd,
            total_annual_cost_usd:   entry.totalAnnualCostUsd,
          },
        };
        setData(mock);
        setIsMock(true);
      })
      .finally(() => setLoading(false));
  }, [programSlug, entry?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  return { data, loading, error, isMock };
}
