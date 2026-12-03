"use client";
import { useEffect, useRef } from "react";
import { useResultsContext } from "@/lib/results-context";
import { categorize, CATEGORY_BY_KEY } from "@/lib/match-utils";
import { ExploreCard }       from "@/components/results/ExploreCard";
import { ShortlistDock }     from "@/components/results/ShortlistDock";
import { ResultsTrustStrip } from "@/components/trust/TrustLayer";
import type { StudentVectorInput } from "@/lib/types";
import { track } from "@/lib/analytics";

// ─── Narrative helpers (Explore-only — not needed elsewhere) ──────────────────

const RIASEC_KEYS: Record<string, keyof StudentVectorInput> = {
  R: "realistic", I: "investigative", A: "artistic",
  S: "social",    E: "enterprising",  C: "conventional",
};

function topCodes(v: StudentVectorInput, n = 3): string[] {
  return (["R","I","A","S","E","C"] as const)
    .map(c => ({ c, val: v[RIASEC_KEYS[c]] as number }))
    .sort((a, b) => b.val - a.val)
    .slice(0, n)
    .map(x => x.c);
}

const PROFILE_TITLES: Record<string, string> = {
  SE: "Global Stratejist",     ES: "Girişimci Lider",
  IE: "Analitik İnovatör",     EI: "Stratejik Düşünür",
  IS: "Empatik Araştırmacı",   SI: "İnsan Odaklı Bilim İnsanı",
  IA: "Yaratıcı Teknolojist",  AI: "Tasarım Düşünürü",
  IR: "Mühendis Zihin",        RI: "Teknik Yapıcı",
  AS: "Yaratıcı İletişimci",   SA: "Kültürel Elçi",
  AE: "Yaratıcı Girişimci",    EA: "Vizyon Sahibi Lider",
  SC: "Toplum Lideri",         EC: "Stratejik Organizatör",
};

const PROFILE_NARRATIVES: Record<string, string> = {
  SE: "Envanter sonuçların, insanları ve fikirleri birleştirme konusunda doğal bir yeteneğe sahip birini ortaya koyuyor. Hem derinlemesine dinleyebiliyor hem de grubu harekete geçirebiliyorsun — bu kombinezon liderlik rollerinde çok nadir görülür.",
  IE: "Analitik zekan ile girişimci bakış açını aynı anda kullanabilen az sayıda profil tipi var — sen bu tipin içindesin. Bir problemi hem veriyle çözebiliyor hem de çözümü hayata geçirecek stratejiyi kurabiliyorsun.",
  IS: "Araştırma ve anlama dürtüsün, öğrendiklerini başkalarıyla paylaşma isteğiyle bir araya geliyor. Bu profil; akademik dünya, tıp, psikoloji ve kamu politikası gibi alanlarda çok güçlü bir zemin oluşturuyor.",
  IR: "Mühendislik ve fen bilimleri senin için sadece iş değil, düşünce biçimi. Problem çözme isteğin somut, ölçülebilir sonuçlar üretme güdüsüyle birleşiyor.",
  IA: "Sistematik düşünceni yaratıcı ifadeyle harmanlayabilen ender bir profilsin. Müzik teknolojisi, UX tasarımı, mimarlık ve dijital sanat gibi alanlarda istisnai bir potansiyelin var.",
  ES: "Etrafındakileri motive eden ve sistemi değiştirmeye istekli biri olarak öne çıkıyorsun. Sosyal bağlantılarını stratejik bir şekilde kullanma kapasiten, liderlik ve politikada güçlü bir avantaj.",
  EI: "Veriyi güce dönüştürme konusunda güçlü bir potansiyelin var. Analitik derinliğin sezgisel karar verme becerinle birleşiyor.",
  EC: "Yapılandırılmış ortamlarda liderlik edebilen ve stratejiyi sayıya döken birisin. Finans, hukuk ve yönetim danışmanlığı bu profilin güçlü olduğu alanlar.",
  SI: "İnsanları anlama ve bu anlayışı pratiğe dökme konusunda belirgin bir eğilimin var. Hem empatin hem de düşünsel merakın öne çıkıyor.",
  SA: "Hem sanatçı hem de bağlayıcı bir ruh taşıyorsun. Yaptıklarının insanların duygusal dünyasına dokunmasını istiyorsun.",
  AS: "İnsanları etkileyen içerik ve deneyimler yaratmak için güçlü bir motivasyonun var. İletişim, eğitim ve sahne sanatları bu profilin parladığı alanlardır.",
  AI: "Yaratıcılığın soyut değil, yapılandırılmış bir zemine oturuyor. UX tasarımı, müzik teknolojisi ve dijital sanat için ideal profil.",
  AE: "Yaratıcılığını katma değere dönüştürme konusunda sezgisel bir anlayışın var. Pazarlama, medya ve yaratıcı girişimcilik bu profil için uygun alanlar.",
  EA: "Liderlik yeteneğin ile estetik duyarlılığın birleştiğinde; reklam, prodüksiyon ve sanat yönetimi gibi rollerde doğal bir otorite kuruyorsun.",
  SC: "Sistemi anlamak ve içindeki insanlara hizmet etmek istiyorsun. Hukuk, eğitim yönetimi ve sivil toplum organizasyonları bu motivasyona anlam veriyor.",
};

function deriveStrengths(v: StudentVectorInput) {
  const pool = [
    { label: "Liderlik",          emoji: "🚀", score: v.enterprising },
    { label: "Analitik Düşünme",  emoji: "🔍", score: v.investigative },
    { label: "Yaratıcılık",       emoji: "✨", score: v.artistic },
    { label: "İletişim & Empati", emoji: "🗣️", score: v.social },
    { label: "Problem Çözme",     emoji: "⚡", score: v.realistic },
    { label: "Organizasyon",      emoji: "📋", score: v.conventional },
    { label: "Yenilikçilik",      emoji: "💡", score: v.openness },
    { label: "Öz Disiplin",       emoji: "🎯", score: v.conscientiousness },
    { label: "Kültürel Zeka",     emoji: "🌍", score: v.cultural_empathy },
  ];
  return pool.sort((a, b) => b.score - a.score).slice(0, 4);
}

function deriveReadiness(v: StudentVectorInput) {
  const mpqAvg = (v.cultural_empathy + v.social_initiative + v.open_mindedness + v.emotional_stability_mpq + v.transition_safety) / 5;
  const langBonus = Math.min(15, v.languages.filter(l =>
    l.language_code !== "TR" && ["B2","C1","C2"].includes(l.cefr_level)
  ).length * 5);
  const score = Math.min(100, Math.round(mpqAvg * 0.85 + langBonus));
  if (score >= 80) return { score, level: "Yüksek Hazırlık",  color: "text-emerald-600" };
  if (score >= 65) return { score, level: "İyi Hazırlık",     color: "text-brand-600"   };
  if (score >= 50) return { score, level: "Orta Hazırlık",    color: "text-amber-500"   };
  return               { score, level: "Geliştirilmeli",  color: "text-slate-500"   };
}

// ─── DNA card (compact strip) ─────────────────────────────────────────────────

function DNAStrip({ v }: { v: StudentVectorInput }) {
  const top    = topCodes(v, 3);
  const key2   = top.slice(0, 2).join("");
  const revKey = [top[1], top[0]].join("");
  const title  = PROFILE_TITLES[key2] ?? PROFILE_TITLES[revKey] ?? "Keşif Odaklı";
  const rd     = deriveReadiness(v);
  const str    = deriveStrengths(v);

  return (
    <div className="rounded-2xl overflow-hidden flex items-stretch bg-slate-900 min-h-[64px]">
      <div className="flex-1 px-5 py-4 min-w-0">
        <p className="text-[10px] font-bold uppercase tracking-widest text-indigo-400 mb-0.5">
          🧬 Kariyer & Akademik DNA
        </p>
        <p className="text-white font-bold text-base leading-snug truncate">{title}</p>
        <p className={`text-[11px] mt-1 ${rd.color}`}>
          Uluslararası Hazırlık: <span className="font-bold">{rd.score}/100</span> · {rd.level}
        </p>
      </div>
      <div className="flex items-center gap-1.5 px-4 py-3 flex-wrap content-center max-w-[200px]">
        {str.map(s => (
          <span key={s.label} className="text-[10px] px-2 py-0.5 bg-indigo-900 text-indigo-200 rounded-full whitespace-nowrap">
            {s.emoji} {s.label}
          </span>
        ))}
      </div>
      <div className="flex items-center px-4 border-l border-slate-700">
        <a href="/profile" className="text-[11px] text-indigo-400 hover:text-indigo-300 whitespace-nowrap">
          Düzenle →
        </a>
      </div>
    </div>
  );
}

// ─── Pre-match gate ───────────────────────────────────────────────────────────

function PreMatchView({
  vector, profileComplete, loadingMatch, error, runMatch,
}: {
  vector:          StudentVectorInput | null;
  profileComplete: boolean;
  loadingMatch:    boolean;
  error:           string;
  runMatch:        () => void;
}) {
  if (!vector) {
    return (
      <div className="bg-white border border-slate-100 rounded-2xl shadow-sm p-10 text-center">
        <p className="text-2xl mb-2">📋</p>
        <p className="font-semibold text-slate-800 mb-1">Önce profilini oluştur</p>
        <p className="text-sm text-slate-400 mb-5">Eşleştirme için profil bilgilerin gerekli.</p>
        <a href="/profile" className="btn-primary">Profili Doldur →</a>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {/* This used to be advice — "your results will be more accurate if you
          complete your profile" — beside an enabled button. A new account
          could therefore run a match on nothing and receive 394 programmes
          "analysed", every card at Çok Düşük confidence: a report that looked
          authoritative and said nothing. Matching without a curriculum, a
          budget or a language has no eligibility gate to apply, so every
          programme passes and the ranking is sorted noise.
          The assessment stays optional; the profile does not. */}
      {!profileComplete && (
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 flex items-center gap-3 text-sm text-amber-800">
          <span className="text-xl shrink-0">⚠️</span>
          <span>
            Eşleştirme için <strong>lise türün, bütçen ve dil seviyen</strong> gerekli —
            bunlar olmadan hangi programlara başvurabileceğini hesaplayamayız.
          </span>
          <a href="/profile" className="ml-auto shrink-0 text-xs font-semibold px-3 py-1.5 bg-white border border-amber-300 rounded-lg text-amber-700 hover:bg-amber-50 transition-colors">
            Profili Tamamla →
          </a>
        </div>
      )}
      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-sm text-red-700">{error}</div>
      )}
      <DNAStrip v={vector} />
      <div className="text-center pt-2">
        <button
          onClick={runMatch}
          disabled={loadingMatch || !profileComplete}
          className="btn-primary text-base px-8 py-3 disabled:opacity-40 disabled:cursor-not-allowed"
        >
          {loadingMatch ? "Hesaplanıyor…" : "Üniversiteleri Eşleştir →"}
        </button>
        <p className="text-xs text-slate-400 mt-2">
          {profileComplete
            ? "394 program · akademik, finansal ve vize uygunluğu · Numbeo yaşam maliyeti verisi"
            : "Profilini tamamladığında bu düğme açılacak."}
        </p>
      </div>
    </div>
  );
}

// ─── Main Explore page ────────────────────────────────────────────────────────

export default function ExplorePage() {
  const { vector, results, loadingVector, loadingMatch, error, profileComplete, runMatch } =
    useResultsContext();

  // Fire once when results first appear (not on subsequent re-renders)
  const trackedRef = useRef(false);
  useEffect(() => {
    if (results && !trackedRef.current) {
      trackedRef.current = true;
      track("recommendations_viewed", { result_count: results.results.length });
    }
  }, [results]);

  if (loadingVector) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-16 bg-slate-900 rounded-2xl" />
        <div className="h-32 bg-white border border-slate-100 rounded-2xl shadow-sm" />
        <div className="grid sm:grid-cols-2 gap-3">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-40 bg-white border border-slate-100 rounded-xl shadow-sm" />
          ))}
        </div>
      </div>
    );
  }

  if (!results) {
    return (
      <PreMatchView
        vector={vector}
        profileComplete={profileComplete}
        loadingMatch={loadingMatch}
        error={error}
        runMatch={runMatch}
      />
    );
  }

  const list = results.results;

  // Empty results state — matching ran but returned nothing
  if (list.length === 0) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-bold text-slate-900">Fırsatları Keşfet</h1>
          <button onClick={runMatch} disabled={loadingMatch} className="btn-secondary text-xs px-3 py-2">
            {loadingMatch ? "Yenileniyor…" : "↻ Yenile"}
          </button>
        </div>
        {vector && <DNAStrip v={vector} />}
        <div className="bg-white border border-slate-100 rounded-2xl shadow-sm p-10 text-center">
          <p className="text-3xl mb-3">🔍</p>
          <p className="font-semibold text-slate-800 mb-1">Eşleşen program bulunamadı</p>
          <p className="text-sm text-slate-400 mb-5 max-w-xs mx-auto">
            Bütçeni, lisan koşullarını veya tercih ettiğin ülkeleri genişletmeyi dene.
          </p>
          <a href="/profile" className="btn-secondary text-sm">
            Profili Güncelle →
          </a>
        </div>
      </div>
    );
  }

  // ── Two lists ─────────────────────────────────────────────────────────────
  // The academic list answers "where can I get in, and afford to go?" — the
  // ranking a student sees having taken no assessment. The fit list is what
  // the assessment adds on top: the programmes it lifts out of the middle of
  // that ranking.
  //
  // The server returns the real ranking plus, per programme, how far the
  // assessment moved it. The baseline position is therefore just the current
  // one plus that climb, and no second payload is needed.
  const ranked = list.map((r, i) => ({
    result: r,
    rank: i + 1,
    baseRank: i + 1 + (r.assessment_climb ?? 0),
  }));

  const academic = [...ranked].sort((a, b) => a.baseRank - b.baseRank).slice(0, 10);
  const academicKeys = new Set(
    academic.map(x => `${x.result.university_name}|${x.result.program_name}`)
  );

  const fit = results.fit_list_available
    ? [...ranked]
        .filter(x => !academicKeys.has(`${x.result.university_name}|${x.result.program_name}`))
        .filter(x => (x.result.assessment_climb ?? 0) > 0)
        .sort((a, b) => (b.result.assessment_climb ?? 0) - (a.result.assessment_climb ?? 0))
        .slice(0, 5)
    : [];

  const fitKeys = new Set(
    fit.map(x => `${x.result.university_name}|${x.result.program_name}`)
  );
  const rest = ranked.filter(x => {
    const k = `${x.result.university_name}|${x.result.program_name}`;
    return !academicKeys.has(k) && !fitKeys.has(k);
  });

  // Whether the student has taken an inventory is a fact about the student,
  // not something to infer from the ranking. Reading it off the climbs was
  // wrong twice over: an assessment that happens to move nothing reads as no
  // assessment, and so does any ranking produced before the climb fields
  // were deployed. Either way the student who had just finished both
  // batteries was told to go and take them.
  const hasAssessment = Boolean(vector?.riasec_completed || vector?.offpp_completed);

  return (
    <div className="space-y-5 pb-24"> {/* pb-24 leaves room for ShortlistDock */}

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Fırsatları Keşfet</h1>
          <p className="text-sm text-slate-400 mt-0.5">
            {list.length} program · {results.total_programs_evaluated} analiz edildi
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={runMatch}
            disabled={loadingMatch}
            className="btn-secondary text-xs px-3 py-2"
          >
            {loadingMatch ? "Yenileniyor…" : "↻ Yenile"}
          </button>
        </div>
      </div>

      {/* Trust strip — recommendation disclaimer, XAI statement, alpha note */}
      <ResultsTrustStrip />

      {/* DNA strip */}
      {vector && <DNAStrip v={vector} />}

      {/* ── 1 · Academic shortlist ─────────────────────────────────────── */}
      <section className="space-y-2">
        <div className="flex items-start gap-3 px-4 py-3 rounded-2xl border bg-slate-50 border-slate-200">
          <span className="text-xl shrink-0 leading-none mt-0.5">🎓</span>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <h2 className="font-bold text-slate-900 text-sm">Akademik İlk 10</h2>
              <span className="text-[11px] px-2 py-0.5 rounded-full font-semibold bg-slate-200 text-slate-700">
                {academic.length} program
              </span>
            </div>
            <p className="text-[11px] text-slate-500 mt-0.5 leading-snug">
              Girebileceğin, bütçene uyan ve vize açısından uygun programlar.
              Diploma tanınırlığı, maliyet ve dil şartına göre sıralandı.
            </p>
          </div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
          {/* Numbered and scored by the academic ranking, not the blended one.
              Passing the blended rank here produced a section headed
              "Akademik İlk 10" whose cards read #4, #1, #5, #10, #102, #2 —
              ten programmes in academic order wearing their post-inventory
              numbers. It looked exactly like the academic ranking had been
              rearranged by the inventory, which is the one thing this
              section promises never happens. */}
          {academic.map(({ result, baseRank }) => (
            <ExploreCard key={`a${baseRank}`} result={result} rank={baseRank}
                         score={result.match_score - (result.assessment_delta ?? 0)}
                         vector={vector ?? undefined} category={CATEGORY_BY_KEY[categorize(result)]} />
          ))}
        </div>
      </section>

      {/* ── 2 · Fit shortlist — shown only when it means something ──────── */}
      {fit.length > 0 && (
        <section className="space-y-2">
          <div className="flex items-start gap-3 px-4 py-3 rounded-2xl border bg-brand-50 border-brand-200">
            <span className="text-xl shrink-0 leading-none mt-0.5">🧭</span>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="font-bold text-slate-900 text-sm">Sana Uygun {fit.length} Program</h2>
                <span className="text-[11px] px-2 py-0.5 rounded-full font-semibold bg-brand-200 text-brand-800">
                  envanterden
                </span>
              </div>
              <p className="text-[11px] text-slate-500 mt-0.5 leading-snug">
                Akademik listede alt sıralarda kalan, ama ilgi profiline göre öne çıkan programlar.
                Yanlarındaki sayı, envanterin onları kaç sıra yukarı taşıdığını gösteriyor.
              </p>
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {fit.map(({ result, rank, baseRank }) => (
              <div key={`f${rank}`} className="relative">
                <span className="absolute -top-1.5 -right-1.5 z-10 text-[10px] font-bold px-2 py-0.5
                                 rounded-full bg-brand-600 text-white shadow-sm">
                  {baseRank}. → {rank}.
                </span>
                <ExploreCard result={result} rank={rank}
                             vector={vector ?? undefined} category={CATEGORY_BY_KEY[categorize(result)]} />
              </div>
            ))}
          </div>
        </section>
      )}

      {/* The fit list is withheld in two different situations, and the
          difference matters to the student: either they have not taken the
          assessment, or they have and it cannot separate these programmes.
          The second is a finding about their options, not a missing step. */}
      {fit.length === 0 && !hasAssessment && (
        <section className="rounded-2xl border border-dashed border-slate-200 bg-white p-5 flex flex-col sm:flex-row items-start sm:items-center gap-4">
          <span className="text-2xl shrink-0">🧭</span>
          <div className="flex-1">
            <p className="font-semibold text-slate-800 text-sm">Sana Uygun 5 Program</p>
            <p className="text-[13px] text-slate-500 mt-0.5 leading-snug">
              Bu bölüm, ilgi envanterini tamamlayınca açılıyor. Akademik listede
              alt sıralarda kalan ama sana uyan programları gösterir — yaklaşık 7 dakika.
            </p>
          </div>
          <a href="/assessment" className="btn-primary shrink-0 text-sm">Envanteri Yap →</a>
        </section>
      )}

      {fit.length === 0 && hasAssessment && results.fit_list_suppressed_reason && (
        <section className="rounded-2xl border border-amber-200 bg-amber-50 p-5 flex gap-3">
          <span className="text-xl shrink-0">⚖️</span>
          <div>
            <p className="font-semibold text-amber-900 text-sm">
              Uyum sıralaması bu profil için gösterilmiyor
            </p>
            <p className="text-[13px] text-amber-800 mt-1 leading-snug">
              {results.fit_list_suppressed_reason}
            </p>
            <p className="text-[12px] text-amber-700 mt-2 leading-snug">
              Bu iyi bir haber: seçeneklerinin çoğu sana açık. Envanter sonuçların
              raporunda yine yer alıyor.
            </p>
          </div>
        </section>
      )}

      {/* ── 3 · Everything else, folded away ───────────────────────────── */}
      {rest.length > 0 && (
        <details className="group rounded-2xl border border-slate-200 bg-white">
          <summary className="cursor-pointer select-none px-4 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 rounded-2xl">
            Diğer {rest.length} programı gör
            <span className="ml-2 font-normal text-slate-400 text-[12px]">
              uygun, ancak ilk listelere girmedi
            </span>
          </summary>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 p-3 pt-0">
            {rest.map(({ result, rank }) => (
              <ExploreCard key={`r${rank}`} result={result} rank={rank}
                           vector={vector ?? undefined} category={CATEGORY_BY_KEY[categorize(result)]} />
            ))}
          </div>
        </details>
      )}

      {/* Shortlist dock (sticky, appears when ≥1 entry) */}
      <ShortlistDock />
    </div>
  );
}
