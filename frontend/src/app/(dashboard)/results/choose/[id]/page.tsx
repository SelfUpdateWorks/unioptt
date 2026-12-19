"use client";
import { useEffect } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { useResultsContext }     from "@/lib/results-context";
import { useShortlist, toSlug }  from "@/lib/shortlist";
import { VerificationBadge, useVerification } from "@/components/results/VerificationBadge";
import { ConfidenceBadge }  from "../../ConfidenceEngine";
import { GapAdvisoryPanel } from "../../GapAdvisoryPanel";
import { OpportunityPanel } from "../../OpportunityEngine";
import {
  LANG_LABEL, CEFR_ARR,
  deriveAdvantages, deriveChallenges, deriveCareerOutcomes,
  deriveNextStep, computeBreakdown,
} from "@/lib/match-utils";

export default function UniversityWorkspace() {
  const params    = useParams<{ id: string }>();
  const slug      = decodeURIComponent(params.id ?? "");

  const { vector, results, loadingVector, loadingMatch } = useResultsContext();
  const { isInShortlist, addEntry, removeEntry, markViewed, getEntry } = useShortlist();

  // Find the matching result from context
  const result = results?.results.find(
    r => toSlug(r.university_name, r.program_name) === slug
  ) ?? null;

  const inList = result ? isInShortlist(toSlug(result.university_name, result.program_name)) : false;
  const entry  = result ? getEntry(toSlug(result.university_name, result.program_name)) : null;
  // Research status, for shortlisted programmes only: adding one to the list
  // is what queues the check.
  const verification = useVerification(inList ? [slug] : [])[slug];

  // Auto-promote status: exploring → evaluating on first visit
  useEffect(() => {
    if (result && inList) {
      markViewed(toSlug(result.university_name, result.program_name));
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [slug]);

  // ── Loading / not-found states ────────────────────────────────────────────

  // loadingMatch too: after a profile save the cached ranking is dropped and
  // matching re-runs. Rendering in that window showed "Önce eşleştirmeyi
  // çalıştır" or "Program bulunamadı" for a programme that was about to load.
  if (loadingVector || (loadingMatch && !results)) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-3">
        <div className="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
        <p className="text-slate-400 text-sm">Yükleniyor…</p>
      </div>
    );
  }

  if (!results) {
    return (
      <div className="space-y-4">
        <Link href="/results/explore" className="text-sm text-brand-600 hover:text-brand-800">
          ← Keşfet'e Dön
        </Link>
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-6 text-center">
          <p className="font-semibold text-amber-800">Önce eşleştirmeyi çalıştır</p>
          <p className="text-sm text-amber-700 mt-1">
            Üniversite detayları için eşleştirme gerekli.
          </p>
          <Link href="/results/explore" className="btn-primary mt-4 inline-block">
            Keşfet'e Git →
          </Link>
        </div>
      </div>
    );
  }

  if (!result) {
    // A saved programme that the current profile no longer matches — the
    // student changed a language, the budget or the school after saving it.
    // That is not an invalid URL, and saying so sent testers looking for a bug.
    const saved = getEntry(slug);
    if (saved) {
      return (
        <div className="space-y-4">
          <Link href="/results/choose" className="text-sm text-brand-600 hover:text-brand-800">
            ← Shortlist'e Dön
          </Link>
          <div className="bg-amber-50 border border-amber-200 rounded-2xl p-6 space-y-3">
            <div>
              <p className="font-semibold text-amber-900">{saved.universityName}</p>
              <p className="text-sm text-amber-800">{saved.programmeName}</p>
            </div>
            <p className="text-sm text-amber-800 leading-relaxed">
              Bu programı shortlist&apos;e eklediğinden sonra profilin değişti ve güncel
              eşleştirme listende artık yer almıyor. En sık neden, programın eğitim
              dilinin ({LANG_LABEL[saved.languageOfInstruction] ?? saved.languageOfInstruction})
              dillerin arasında olmaması; bütçe, okul türü ya da hariç tuttuğun ülkeler de
              aynı sonucu verebilir. Eklediğinde puanı {saved.matchScore.toFixed(0)} idi.
            </p>
            <div className="flex flex-wrap gap-2 pt-1">
              <Link href="/profile" className="btn-primary text-sm">Profili Düzenle →</Link>
              <button
                onClick={() => removeEntry(saved.id)}
                className="btn-secondary text-sm"
              >
                Shortlist&apos;ten Çıkar
              </button>
            </div>
          </div>
        </div>
      );
    }
    return (
      <div className="space-y-4">
        <Link href="/results/choose" className="text-sm text-brand-600 hover:text-brand-800">
          ← Shortlist'e Dön
        </Link>
        <div className="bg-red-50 border border-red-200 rounded-2xl p-6 text-center">
          <p className="font-semibold text-red-800">Program bulunamadı</p>
          <p className="text-sm text-red-700 mt-1">Bu URL geçersiz veya eşleştirme sonuçlarında yok.</p>
        </div>
      </div>
    );
  }

  // ── Derived display values ────────────────────────────────────────────────

  const score      = result.match_score;
  const scoreCls   = score >= 80 ? "text-emerald-600" : score >= 65 ? "text-brand-600" : "text-amber-600";
  const advantages = deriveAdvantages(result);
  const challenges = deriveChallenges(result, vector ?? undefined);
  const careerOut  = deriveCareerOutcomes(result);
  const nextStep   = deriveNextStep(result);
  const breakdown  = computeBreakdown(result, vector ?? undefined);
  const autoSchol  = result.scholarships_awarded.filter(s => !s.startsWith("🏅"));
  const applySchol = result.scholarships_awarded.filter(s => s.startsWith("🏅"));

  const lang    = (result.language_of_instruction ?? "").toUpperCase();
  const stuLang = vector?.languages?.find(l => l.language_code.toUpperCase() === lang);
  // A school exemption meets the requirement whatever level was typed —
  // the engine already treats it so; the card now says the same.
  const langMet = result.language_exempt_by_school
    ? true
    : stuLang
      ? CEFR_ARR.indexOf(stuLang.cefr_level) >= CEFR_ARR.indexOf("B2")
      : null;

  const budgetPct = (vector?.max_annual_budget_usd ?? 0) > 0
    ? Math.round((result.total_annual_cost_usd / vector!.max_annual_budget_usd) * 100)
    : null;

  const resultId = toSlug(result.university_name, result.program_name);

  return (
    <div className="space-y-4">

      {/* Back nav */}
      <div className="flex items-center justify-between">
        <Link href="/results/choose" className="text-sm text-slate-500 hover:text-brand-700 font-medium">
          ← Shortlist'e Dön
        </Link>
        {inList ? (
          <button
            onClick={() => removeEntry(resultId)}
            className="text-xs text-red-500 hover:text-red-700 font-medium"
          >
            Shortlist'ten Çıkar
          </button>
        ) : (
          <button
            onClick={() => addEntry(result)}
            className="text-xs text-brand-600 hover:text-brand-800 font-medium"
          >
            ♡ Shortlist'e Ekle
          </button>
        )}
      </div>

      {/* University header */}
      <div className="bg-white border border-slate-100 rounded-2xl shadow-sm p-5">
        <div className="flex items-start gap-4">
          <div className="flex-1 min-w-0">
            {/* Status badge */}
            {entry && (
              <span className={`inline-block text-[10px] font-bold px-2 py-0.5 rounded-full mb-2 ${
                entry.status === "first-choice" ? "bg-emerald-50 text-emerald-700"
                : entry.status === "evaluating" ? "bg-brand-50 text-brand-700"
                : "bg-slate-100 text-slate-600"
              }`}>
                {entry.status === "first-choice" ? "İlk Tercih"
                : entry.status === "evaluating" ? "Değerlendiriliyor"
                : "Keşfediliyor"}
              </span>
            )}
            <h1 className="text-xl font-black text-slate-900 leading-tight">{result.university_name}</h1>
            <p className="text-sm text-slate-600 mt-1 font-medium">{result.program_name}</p>
            {verification && <div className="mt-1.5"><VerificationBadge v={verification} /></div>}
            <p className="text-xs text-slate-400 mt-1.5 flex flex-wrap gap-x-2 gap-y-0.5">
              <span>📍 {result.city}, {result.country}</span>
              <span>🌐 {LANG_LABEL[result.language_of_instruction] ?? result.language_of_instruction}
                {langMet === true ? " ✓" : langMet === false ? " ⚠" : ""}
              </span>
              {result.is_dual_degree && <span className="text-indigo-600 font-semibold">🎓 Çift Diploma</span>}
              {result.requires_portfolio && <span className="text-orange-500 font-semibold">🎨 Portfolyo</span>}
            </p>
          </div>

          {/* Score */}
          <div className="shrink-0 text-center">
            <span className={`text-4xl font-black tabular-nums ${scoreCls}`}>{score.toFixed(0)}</span>
            <p className="text-[10px] text-slate-400">/100 uyum</p>
            {/* Keşfet's "Akademik İlk 10" shows the score before the
                inventory; this page shows the blended one. When they differ,
                show where the difference comes from rather than leave two
                numbers for one programme unexplained. */}
            {Math.abs(result.assessment_delta ?? 0) >= 0.5 && (
              <p className="text-[10px] text-slate-400 mt-0.5 leading-tight">
                akademik {(score - (result.assessment_delta ?? 0)).toFixed(0)}
                {" · "}envanter {(result.assessment_delta ?? 0) > 0 ? "+" : ""}
                {(result.assessment_delta ?? 0).toFixed(0)}
              </p>
            )}
          </div>
        </div>

        {/* Confidence badge */}
        <div className="mt-3 pt-3 border-t border-slate-100">
          <ConfidenceBadge result={result} vector={vector ?? undefined} />
        </div>
      </div>

      {/* Cost grid */}
      <div className="grid grid-cols-4 gap-2">
        {[
          {
            label: "Öğrenim/yıl",
            value: result.net_tuition_usd === 0 ? "Ücretsiz" : `$${(result.net_tuition_usd/1000).toFixed(0)}k`,
            hi: result.net_tuition_usd === 0,
          },
          {
            label: "Yaşam/ay",
            value: `$${result.monthly_living_cost_usd.toLocaleString()}`,
            hi: false,
          },
          {
            label: "Toplam/yıl",
            value: `$${(result.total_annual_cost_usd/1000).toFixed(1)}k`,
            sub: budgetPct !== null ? `bütçenin %${budgetPct}` : null,
            hi: false,
          },
          {
            label: "Dil Uyumu",
            value: langMet === true ? "Karşılandı ✓" : langMet === false ? "Hazırlık gerek ⚠" : "—",
            hi: langMet === true,
          },
        ].map((s, i) => (
          <div key={i} className="bg-white border border-slate-100 rounded-xl px-3 py-3 text-center">
            <p className={`text-sm font-bold leading-snug ${s.hi ? "text-emerald-600" : "text-slate-900"}`}>
              {s.value}
            </p>
            <p className="text-[10px] text-slate-400 mt-0.5">{s.label}</p>
            {s.sub && <p className={`text-[10px] font-semibold mt-0.5 ${budgetPct! <= 100 ? "text-emerald-500" : "text-amber-500"}`}>{s.sub}</p>}
          </div>
        ))}
      </div>

      {/* Strengths & Challenges */}
      <div className="grid grid-cols-2 gap-2">
        <div className="bg-white border border-slate-100 rounded-2xl p-4">
          <p className="text-[10px] font-black uppercase tracking-widest text-emerald-600 mb-2.5">✓ Güçlü Yönler</p>
          <div className="space-y-1.5">
            {advantages.map((a, i) => (
              <div key={i} className="flex items-start gap-1.5">
                <span className="text-emerald-500 text-xs shrink-0 mt-0.5 font-bold">✓</span>
                <span className="text-xs text-slate-700 leading-snug">{a}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="bg-white border border-slate-100 rounded-2xl p-4">
          <p className="text-[10px] font-black uppercase tracking-widest text-amber-600 mb-2.5">⚠ Zorluklar</p>
          <div className="space-y-1.5">
            {challenges.length === 0
              ? <p className="text-xs text-slate-400 italic">Engel tespit edilmedi</p>
              : challenges.map((c, i) => (
                  <div key={i} className="flex items-start gap-1.5">
                    <span className="text-amber-500 text-xs shrink-0 mt-0.5">⚠</span>
                    <span className="text-xs text-slate-700 leading-snug">{c}</span>
                  </div>
                ))
            }
          </div>
        </div>
      </div>

      {/* Requirements */}
      {result.remediation_steps.length === 0 ? (
        <div className="flex items-center gap-3 px-4 py-3.5 bg-emerald-50 border border-emerald-200 rounded-2xl">
          <span className="text-emerald-600 text-lg font-bold shrink-0">✓</span>
          <div>
            <p className="text-sm font-bold text-emerald-800">Doğrudan başvurabilirsin</p>
            <p className="text-xs text-emerald-600 mt-0.5">Tüm giriş koşulları profiliyle uyumlu</p>
          </div>
        </div>
      ) : (
        <div className="bg-white border border-slate-100 rounded-2xl p-4">
          <p className="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-3">📋 Başvurudan Önce Gerekenler</p>
          <div className="space-y-2">
            {result.remediation_steps.map((s, i) => (
              <div key={i} className="flex items-start gap-2.5">
                <span className="shrink-0 w-5 h-5 rounded-full bg-brand-100 text-brand-700 text-[11px] font-bold flex items-center justify-center mt-0.5">
                  {i + 1}
                </span>
                <p className="text-xs text-slate-700 leading-snug">{s}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Scholarships */}
      {(autoSchol.length > 0 || applySchol.length > 0) && (
        <div className="bg-white border border-slate-100 rounded-2xl p-4">
          <p className="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2.5">🎓 Burs Fırsatları</p>
          <div className="flex flex-wrap gap-1.5">
            {autoSchol.map((s, i) => (
              <span key={i} className="px-2.5 py-1 bg-emerald-50 text-emerald-700 border border-emerald-200 rounded-full text-xs font-medium">✓ {s}</span>
            ))}
            {applySchol.map((s, i) => (
              <span key={i} className="px-2.5 py-1 bg-amber-50 text-amber-700 border border-amber-200 rounded-full text-xs">{s}</span>
            ))}
          </div>
        </div>
      )}

      {/* Next step */}
      <div className={`flex items-start gap-3 px-4 py-3.5 rounded-2xl ${nextStep.type === "ready" ? "bg-emerald-50 border border-emerald-200" : "bg-brand-50 border border-brand-200"}`}>
        <span className={`text-sm font-bold shrink-0 mt-0.5 ${nextStep.type === "ready" ? "text-emerald-600" : "text-brand-600"}`}>
          {nextStep.type === "ready" ? "✓" : "→"}
        </span>
        <div>
          <p className={`text-[10px] font-black uppercase tracking-widest mb-0.5 ${nextStep.type === "ready" ? "text-emerald-500" : "text-brand-500"}`}>
            Sonraki Adım
          </p>
          <p className={`text-sm font-semibold leading-snug ${nextStep.type === "ready" ? "text-emerald-800" : "text-brand-900"}`}>
            {nextStep.label}
          </p>
        </div>
      </div>

      {/* Dimension breakdown */}
      <div className="bg-white border border-slate-100 rounded-2xl p-4">
        <p className="text-[10px] font-black uppercase tracking-widest text-brand-600 mb-3">Eşleşme Boyutları</p>
        <div className="space-y-2.5">
          {breakdown.map(dim => (
            <div key={dim.label}>
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs text-slate-600">{dim.label}</span>
                <span className={`text-xs font-bold tabular-nums ${
                  dim.score >= 75 ? "text-emerald-600" : dim.score >= 55 ? "text-brand-600" : "text-amber-600"
                }`}>{dim.score}</span>
              </div>
              <div className="w-full bg-slate-100 rounded-full h-1.5">
                <div
                  className={`h-1.5 rounded-full transition-all ${
                    dim.score >= 75 ? "bg-emerald-500" : dim.score >= 55 ? "bg-brand-500" : "bg-amber-400"
                  }`}
                  style={{ width: `${dim.score}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Career outcomes */}
      {careerOut.length > 0 && (
        <div className="bg-white border border-slate-100 rounded-2xl p-4">
          <p className="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2.5">💼 Kariyer Çıktıları</p>
          <div className="space-y-1.5">
            {careerOut.map((o, i) => (
              <div key={i} className="flex items-start gap-1.5">
                <span className="text-indigo-400 text-xs shrink-0 mt-0.5 font-bold">→</span>
                <span className="text-xs text-slate-700 leading-snug">{o}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Sprint D: Gap advisory for this programme */}
      {vector && (
        <GapAdvisoryPanel results={[result]} vector={vector} />
      )}

      {/* Sprint D: Opportunity panel for this programme */}
      {vector && (
        <OpportunityPanel results={[result]} vector={vector} />
      )}

      {/* Phase 2 teaser */}
      <div className="p-4 bg-slate-50 border border-slate-100 rounded-2xl text-center">
        <p className="text-xs text-slate-400 font-medium">Faz 2 · Karar Desteği (yakında)</p>
        <p className="text-sm text-slate-600 mt-1">
          "Neden bu / Neden değil" analizi ve takas özeti
        </p>
      </div>

    </div>
  );
}
