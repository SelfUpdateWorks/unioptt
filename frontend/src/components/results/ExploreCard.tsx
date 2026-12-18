"use client";
import { useShortlist, toSlug } from "@/lib/shortlist";
import {
  LANG_LABEL, CEFR_ARR, deriveUniversityDifferentiator, deriveReasonSentence,
  type Category,
} from "@/lib/match-utils";
import type { ProgramMatchResult, StudentVectorInput } from "@/lib/types";
import Link from "next/link";
import { track } from "@/lib/analytics";

interface Props {
  result:   ProgramMatchResult;
  rank:     number;
  /** Overrides the blended score. The academic section shows the ranking as
   *  it stands before the inventory, so it must show that ranking's score
   *  too — otherwise the position and the number beside it come from two
   *  different calculations. */
  score?:   number;
  vector?:  StudentVectorInput;
  category: Category;
}

export function ExploreCard({ result, rank, score: scoreOverride, vector, category }: Props) {
  const { isInShortlist, addEntry, removeEntry, isFull } = useShortlist();

  const id     = toSlug(result.university_name, result.program_name);
  const inList = isInShortlist(id);
  const canAdd = !isFull || inList;

  const score          = scoreOverride ?? result.match_score;
  const differentiator = deriveUniversityDifferentiator(result);
  const reason         = deriveReasonSentence(result);

  // Language gap
  const lang    = (result.language_of_instruction ?? "").toUpperCase();
  const stuLang = vector?.languages?.find(l => l.language_code.toUpperCase() === lang);
  // A school exemption meets the requirement whatever level was typed —
  // the engine already treats it so; the card now says the same.
  const langMet = result.language_exempt_by_school
    ? true
    : stuLang
      ? CEFR_ARR.indexOf(stuLang.cefr_level) >= CEFR_ARR.indexOf("B2")
      : null;

  const scoreBadge =
    score >= 80 ? "border-emerald-200 bg-emerald-50 text-emerald-700"
    : score >= 65 ? "border-brand-200 bg-brand-50 text-brand-700"
    :               "border-amber-200 bg-amber-50 text-amber-700";

  function handleShortlist(e: React.MouseEvent) {
    e.preventDefault();
    if (inList) removeEntry(id);
    else if (canAdd) addEntry(result);
  }

  return (
    <div className={`bg-white border rounded-xl overflow-hidden transition-all hover:shadow-md ${
      inList ? "border-brand-300 shadow-sm" : "border-slate-100 shadow-sm"
    }`}>

      {/* Top row */}
      <div className="p-4 pb-2.5">
        <div className="flex items-start gap-3">
          <div className="flex-1 min-w-0">

            {/* Rank + category + differentiator */}
            <div className="flex items-center gap-1.5 flex-wrap mb-2">
              <span className="text-xs font-black text-slate-300 tabular-nums">#{rank}</span>
              <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-bold ${category.countBg} ${category.countText}`}>
                {category.icon} {category.title}
              </span>
              {differentiator && (
                <span className="px-1.5 py-0.5 bg-indigo-50 text-indigo-600 border border-indigo-100 rounded-full text-xs font-semibold">
                  ✦ {differentiator}
                </span>
              )}
            </div>

            {/* University + programme */}
            <p className="font-bold text-slate-900 text-sm leading-snug">{result.university_name}</p>
            <p className="text-xs text-slate-500 mt-0.5 leading-snug">{result.program_name}</p>

            {/* Location */}
            <p className="text-xs text-slate-400 mt-1.5">
              📍 {result.city}, {result.country}
              {result.is_dual_degree && (
                <span className="ml-2 text-indigo-600 font-semibold">· 🎓 Çift Diploma</span>
              )}
            </p>
          </div>

          {/* Score badge */}
          <div className={`shrink-0 text-center px-2.5 py-1.5 rounded-xl border-2 ${scoreBadge}`}>
            <span className="block text-xl font-black leading-none tabular-nums">{score.toFixed(0)}</span>
            <span className="block text-[9px] font-bold uppercase tracking-wide opacity-60 mt-0.5">/100</span>
          </div>
        </div>
      </div>

      {/* Stats row */}
      <div className="flex items-center border-t border-slate-100 divide-x divide-slate-100">
        {/* Confidence */}
        <div className="flex-1 px-3 py-2 text-center">
          <p className="text-[10px] text-slate-400 leading-none mb-0.5">Güven</p>
          <p className={`text-xs font-bold leading-snug ${
            result.confidence_label === "Çok Yüksek" || result.confidence_label === "Yüksek"
              ? "text-emerald-600"
              : result.confidence_label === "Orta"
              ? "text-amber-600"
              : "text-slate-400"
          }`}>
            {result.confidence_label || "—"}
          </p>
        </div>

        {/* Language */}
        <div className="flex-1 px-3 py-2 text-center">
          <p className="text-[10px] text-slate-400 leading-none mb-0.5">Dil</p>
          <p className={`text-xs font-bold leading-snug ${
            langMet === true ? "text-emerald-600" : langMet === false ? "text-amber-600" : "text-slate-700"
          }`}>
            {LANG_LABEL[result.language_of_instruction] ?? result.language_of_instruction}
            {langMet === true ? " ✓" : langMet === false ? " ⚠" : ""}
          </p>
          {result.language_exempt_by_school && (
            <p className="text-[10px] text-emerald-600 leading-none mt-0.5">okul muafiyeti</p>
          )}
        </div>

        {/* Cost */}
        <div className="flex-1 px-3 py-2 text-center">
          <p className="text-[10px] text-slate-400 leading-none mb-0.5">Yıllık</p>
          <p className={`text-xs font-bold leading-snug ${result.net_tuition_usd === 0 ? "text-emerald-600" : "text-slate-700"}`}>
            {result.net_tuition_usd === 0
              ? "Ücretsiz"
              : `$${(result.total_annual_cost_usd / 1000).toFixed(1)}k`}
          </p>
        </div>
      </div>

      {/* Reason sentence */}
      {reason && (
        <div className="px-4 py-2.5 border-t border-slate-100">
          <p className="text-xs text-slate-500 italic leading-snug line-clamp-2 pl-2.5 border-l-2 border-brand-200">
            {reason}
          </p>
        </div>
      )}

      {/* Action row */}
      <div className="flex border-t border-slate-100">
        <Link
          href={`/results/choose/${encodeURIComponent(id)}`}
          onClick={() => track("university_opened", { university_name: result.university_name, rank })}
          className="flex-1 py-2.5 text-center text-xs font-semibold text-slate-600 hover:text-brand-700 hover:bg-slate-50 transition-colors"
        >
          Detayları Gör →
        </Link>
        <div className="w-px bg-slate-100" />
        <button
          onClick={handleShortlist}
          title={
            inList         ? "Shortlist'ten çıkar"
            : isFull       ? "Shortlist dolu (maks. 5)"
            :                "Shortlist'e ekle"
          }
          disabled={!inList && isFull}
          className={`px-4 py-2.5 text-base transition-colors ${
            inList         ? "text-brand-600 hover:text-red-500"
            : canAdd       ? "text-slate-300 hover:text-brand-600"
            :                "text-slate-200 cursor-not-allowed"
          }`}
        >
          {inList ? "♥" : "♡"}
        </button>
      </div>
    </div>
  );
}
