"use client";
import { useState, useEffect } from "react";
import { assessmentApi, feedbackApi } from "@/lib/api";
import type { AssessmentItem, BatteryType } from "@/lib/types";
import { track, usePageTime } from "@/lib/analytics";
import { invalidateMatchCache } from "@/lib/results-context";

// The MPQ-40 cross-cultural battery was retired on 30 Nov 2026. Every student
// using Unioptt has already decided to study abroad, so items asking whether
// they are open to other cultures produce almost no variance — the scale could
// not tell anyone apart. It also had no effect on matching, and its scores were
// being shown back to students as labelled "low" against no norm at all.
// See docs/psychometric-findings-log.md, F2, F6, F9b and F10.
//
// Nothing here counts batteries, so removing the entry is enough: the completion
// check below reads BATTERIES.length, and mpq_completed simply never becomes
// true, which the engine already treats as "not taken" and scores as neutral.
const BATTERIES: { id: BatteryType; label: string; desc: string; mins: number }[] = [
  { id: "riasec", label: "Kariyer İlgi Envanteri (RIASEC)", desc: "Hangi tür işler seni heyecanlandırıyor?", mins: 5 },
  { id: "offpp",  label: "Kişilik Profili (OFFPP-37)",       desc: "Kişilik örüntüsü ve akademik uyum analizi", mins: 8 },
];

const LIKERT_LABELS = [
  "Hiç katılmıyorum",
  "Katılmıyorum",
  "Kararsızım",
  "Katılıyorum",
  "Tamamen katılıyorum",
];

// ─── Skeleton loader shown while questions fetch ──────────────────────────────

function QuestionSkeleton() {
  return (
    <div className="max-w-xl mx-auto animate-pulse">
      <div className="mb-6 space-y-2">
        <div className="h-3 bg-slate-200 rounded-full w-3/4" />
        <div className="h-1.5 bg-slate-200 rounded-full" />
      </div>
      <div className="card">
        <div className="h-5 bg-slate-200 rounded-lg w-5/6 mx-auto mb-2" />
        <div className="h-5 bg-slate-200 rounded-lg w-4/6 mx-auto mb-8" />
        <div className="grid grid-cols-5 gap-2">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="h-20 bg-slate-100 rounded-xl" />
          ))}
        </div>
      </div>
    </div>
  );
}

// ─── Main component ───────────────────────────────────────────────────────────

export default function AssessmentPage() {
  const studentId =
    typeof window !== "undefined" ? localStorage.getItem("kdde_student_id") ?? "" : "";

  const [activeBattery, setActiveBattery]   = useState<BatteryType | null>(null);
  const [items, setItems]                   = useState<AssessmentItem[]>([]);
  const [responses, setResponses]           = useState<Record<string, number>>({});
  const [currentIdx, setCurrentIdx]         = useState(0);
  const [completed, setCompleted]           = useState<Set<BatteryType>>(new Set());
  const [loading, setLoading]               = useState(false);
  const [submitting, setSubmitting]         = useState(false);
  const [submitError, setSubmitError]       = useState("");
  const { getElapsed, reset } = usePageTime();

  // Post-assessment discovery insight — shown once, answer persisted in localStorage
  const [insightAnswered, setInsightAnswered] = useState<boolean>(() =>
    typeof window !== "undefined" && !!localStorage.getItem("kdde_insight_answered")
  );

  async function handleInsight(response: "definitely" | "maybe" | "not_really") {
    setInsightAnswered(true);
    localStorage.setItem("kdde_insight_answered", response);
    // Fire-and-forget — never interrupt the UX
    feedbackApi.submit({
      feedback_type:    "assessment_insight",
      insight_response: response,
      current_page:     "/assessment",
      session_id:       typeof sessionStorage !== "undefined"
        ? sessionStorage.getItem("kdde_session_id") ?? undefined
        : undefined,
    }).catch(() => {});
  }

  useEffect(() => {
    if (!activeBattery) return;
    reset();
    track("assessment_started", { battery: activeBattery });
    setLoading(true);
    assessmentApi.getQuestions(activeBattery).then((data) => {
      setItems(data);
      setResponses({});
      setCurrentIdx(0);
      setLoading(false);
    });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeBattery]);

  const current  = items[currentIdx];
  const progress = items.length > 0 ? (currentIdx / items.length) * 100 : 0;

  async function handleAnswer(value: number) {
    const newResponses = { ...responses, [current.id]: value };
    setResponses(newResponses);

    if (currentIdx < items.length - 1) {
      setCurrentIdx(currentIdx + 1);
    } else {
      if (!studentId) {
        setSubmitError("Oturum bilgisi bulunamadı. Lütfen tekrar giriş yap.");
        return;
      }
      setSubmitting(true);
      setSubmitError("");
      try {
        await assessmentApi.submit(studentId, activeBattery!, newResponses);
        // The results page caches its ranking for thirty minutes. Those
        // results were computed from a vector that did not contain these
        // answers, so they are now wrong — drop them and let the next visit
        // re-run matching.
        invalidateMatchCache();
        track("assessment_completed", { battery: activeBattery!, time_spent_s: getElapsed() });
        setCompleted((prev) => new Set(prev).add(activeBattery!));
        setActiveBattery(null);
      } catch (e: unknown) {
        setSubmitError(e instanceof Error ? e.message : "Cevaplar kaydedilemedi. Tekrar dene.");
      } finally {
        setSubmitting(false);
      }
    }
  }

  // ── Loading state ─────────────────────────────────────────────────────────

  if (activeBattery && loading) {
    return <QuestionSkeleton />;
  }

  // ── Submit error state ────────────────────────────────────────────────────

  if (submitError) {
    return (
      <div className="max-w-xl mx-auto space-y-4">
        <div className="px-4 py-3 bg-red-50 border border-red-200 rounded-xl text-sm text-red-700">
          {submitError}
        </div>
        <button
          onClick={() => { setSubmitError(""); setActiveBattery(null); }}
          className="btn-secondary w-full"
        >
          ← Envanterlere Dön
        </button>
      </div>
    );
  }

  // ── Submitting state ──────────────────────────────────────────────────────

  if (submitting) {
    return (
      <div className="max-w-xl mx-auto flex flex-col items-center justify-center h-48 gap-3 text-center">
        <div className="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
        <p className="text-sm text-slate-500">Cevapların kaydediliyor…</p>
      </div>
    );
  }

  // ── Question view ─────────────────────────────────────────────────────────

  if (activeBattery && !loading && current) {
    const battery = BATTERIES.find(b => b.id === activeBattery);
    return (
      <div className="max-w-xl mx-auto">

        {/* Progress header */}
        <div className="mb-6">
          <div className="flex justify-between items-center text-xs text-slate-400 mb-2">
            <span className="font-medium">{battery?.label}</span>
            <span className="tabular-nums font-semibold text-slate-500">
              {currentIdx + 1} <span className="text-slate-300">/</span> {items.length}
            </span>
          </div>
          <div className="h-1.5 bg-slate-200 rounded-full overflow-hidden">
            <div
              className="h-full bg-brand-500 rounded-full transition-all duration-300 ease-out"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>

        {/* Question card */}
        <div className="card text-center">
          <p className="text-base font-medium text-slate-800 mb-8 leading-relaxed px-2">
            &ldquo;{current.text}&rdquo;
          </p>
          <div className="grid grid-cols-5 gap-2">
            {LIKERT_LABELS.map((label, i) => (
              <button
                key={i}
                onClick={() => handleAnswer(i + 1)}
                className="flex flex-col items-center gap-1.5 p-2.5 rounded-xl border border-slate-200
                           hover:border-brand-400 hover:bg-brand-50
                           active:bg-brand-100 active:border-brand-500
                           transition-colors duration-100
                           text-xs text-slate-500 hover:text-brand-700"
              >
                <span className="text-2xl font-bold text-slate-700 group-hover:text-brand-700">
                  {i + 1}
                </span>
                <span className="leading-tight text-center text-[10px]">{label}</span>
              </button>
            ))}
          </div>
          <button
            onClick={() => setActiveBattery(null)}
            className="mt-6 text-xs text-slate-400 hover:text-slate-600 transition-colors"
          >
            Sonra Devam Et
          </button>
        </div>
      </div>
    );
  }

  // ── Battery selection view ────────────────────────────────────────────────

  return (
    <div>
      <h1 className="text-2xl font-bold text-slate-900 mb-1">Değerlendirme Envanterleri</h1>
      <p className="text-sm text-slate-500 mb-8">
        Eşleştirme için envanter gerekmiyor — profilin yeterli.
        Bu envanterler, akademik listede alt sıralarda kalan ama ilgi profiline
        uyan programları ayrıca göstermemizi sağlar.
      </p>

      <div className="grid sm:grid-cols-3 gap-4">
        {BATTERIES.map((b) => {
          const done = completed.has(b.id);
          return (
            <div
              key={b.id}
              className={`card flex flex-col gap-3 transition-shadow ${
                done ? "border-accent-400 shadow-sm" : ""
              }`}
            >
              {done && (
                <span className="badge badge-green self-start">✓ Tamamlandı</span>
              )}
              <div className="flex-1">
                <h3 className="font-semibold text-slate-900 mb-1 text-sm">{b.label}</h3>
                <p className="text-sm text-slate-500">{b.desc}</p>
              </div>
              <p className="text-xs text-slate-400">≈ {b.mins} dakika</p>
              <button
                onClick={() => setActiveBattery(b.id)}
                className={done ? "btn-secondary text-sm" : "btn-primary text-sm"}
                disabled={loading}
              >
                {done ? "Tekrar Yap" : "Başla"}
              </button>
            </div>
          );
        })}
      </div>

      {/* Results CTA — always visible.
          The assessment used to be a gate: this card, and the only link to the
          results, appeared solely once every battery was finished. Matching
          never needed it — the engine scores a missing battery as neutral by
          design, and that path is covered by persona P6 — so the gate cost
          20–25 minutes before a student saw anything at all. Every comparable
          platform shows results after nine questions or fewer. The assessment
          now refines a list the student has already seen, and unlocks the
          second section of the report rather than the whole of it.
          See capstone/research/competitor_analysis.md §5.1. */}
      <div className="mt-8 p-5 bg-brand-50 border border-brand-200 rounded-2xl flex flex-col sm:flex-row items-start sm:items-center gap-4">
        <div className="flex-1">
          {completed.size === BATTERIES.length ? (
            <>
              <p className="font-semibold text-brand-900">Envanterleri tamamladın 🎉</p>
              {/* Two things were wrong with the old line. The Sana Uygun section
                  lives on the results page, not in the report. And it opens only
                  when the score band is wide enough for the inventory to separate
                  anything — on a broad-eligibility profile it is withheld, with a
                  reason. Promising it here produced a student who completed both
                  batteries and then could not find the section anywhere. */}
              <p className="text-sm text-brand-700 mt-0.5">
                Sonuçlar sayfandaki sıralama envanterinle birlikte yeniden
                hesaplandı.
              </p>
            </>
          ) : (
            <>
              <p className="font-semibold text-brand-900">Sonuçların hazır</p>
              <p className="text-sm text-brand-700 mt-0.5">
                Akademik ve finansal eşleşmen profilinden hesaplandı. Envanteri
                tamamlarsan ilgi profiline uyan programları da ayrıca gösterebiliriz.
              </p>
            </>
          )}
        </div>
        <a href="/results" className="btn-primary shrink-0">
          Sonuçlarımı Gör →
        </a>
      </div>

      {completed.size === BATTERIES.length && (
        <>
          {/* Post-assessment insight question — shown once per user */}
          {insightAnswered ? (
            <div className="mt-4 p-4 bg-slate-50 border border-slate-100 rounded-2xl text-center">
              <p className="text-sm text-slate-500">
                Geri bildirimin için teşekkürler 🙏
              </p>
            </div>
          ) : (
            <div className="mt-4 p-5 bg-white border border-slate-200 rounded-2xl shadow-sm">
              <p className="text-sm font-semibold text-slate-800 mb-4 text-center">
                Unioptt, daha önce ciddiye almadığın bir fırsatı keşfetmene yardım etti mi?
              </p>
              <div className="grid grid-cols-3 gap-2">
                {(
                  [
                    { value: "definitely",  label: "Kesinlikle", emoji: "✨" },
                    { value: "maybe",       label: "Belki",      emoji: "🤔" },
                    { value: "not_really",  label: "Pek değil",  emoji: "😐" },
                  ] as const
                ).map(({ value, label, emoji }) => (
                  <button
                    key={value}
                    onClick={() => handleInsight(value)}
                    className="flex flex-col items-center gap-1.5 py-3 px-2 rounded-xl border border-slate-100
                               bg-slate-50 hover:bg-brand-50 hover:border-brand-300
                               text-xs font-medium text-slate-600 hover:text-brand-700
                               transition-colors duration-100 active:scale-95"
                  >
                    <span className="text-xl">{emoji}</span>
                    <span>{label}</span>
                  </button>
                ))}
              </div>
              <p className="text-[10px] text-slate-300 text-center mt-3">
                Cevabın ürünü geliştirmemize yardımcı olur. Anonim tutulur.
              </p>
            </div>
          )}
        </>
      )}
    </div>
  );
}
