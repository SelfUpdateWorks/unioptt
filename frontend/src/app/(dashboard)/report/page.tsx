"use client";
import { useState, useEffect, useRef } from "react";
import { profileApi, matchApi, reportApi } from "@/lib/api";
import { track } from "@/lib/analytics";
import type { CultureClashReport } from "@/lib/api";
import type { StudentVectorInput, MatchResponse, ProgramMatchResult } from "@/lib/types";

// ─── Curriculum display names ────────────────────────────────────────────────
// The report used to print the internal code ("FRENCH_BAC_BILATERAL"), which
// reads as a French Baccalauréat to a parent. Labels say which diploma it is.
const CURRICULUM_LABEL: Record<string, string> = {
  ANADOLU_LISESI:       "Türk lise diploması",
  STANDARD_YKS:         "Türk lise diploması",
  MESLEK_LISESI:        "Meslek lisesi diploması",
  VOCATIONAL_YKS:       "Meslek lisesi diploması",
  ABITUR:               "Alman Abitur",
  ABITUR_GERMAN:        "Alman Abitur",
  AP5_TRACK:            "Türk lise diploması + AP",
  AP_AMERICAN:          "Türk lise diploması + AP",
  GIB:                  "Karma dilli IB (GIB)",
  GIB_MIXED_IB:         "Karma dilli IB (GIB)",
  IB:                   "IB Diploması",
  IB_DIPLOMA:           "IB Diploması",
  FRENCH_BAC_AEFE:      "Fransız Bakaloryası (AEFE)",
  FRENCH_AEFE:          "Fransız Bakaloryası (AEFE)",
  FRENCH_BAC_BILATERAL: "Türk lise diploması (Fransızca eğitim, LabelFrancÉducation)",
  DSD_TRACK:            "Türk lise diploması + DSD II",
  MATURA:               "Avusturya / İsviçre Maturası",
};

// ─── RIASEC interpretation ────────────────────────────────────────────────────

const RIASEC_META: Record<string, { tr: string; desc: string; color: string }> = {
  R: { tr: "Gerçekçi",    desc: "Uygulamalı, mekanik, fiziksel aktiviteler", color: "#f59e0b" },
  I: { tr: "Araştırmacı", desc: "Analitik düşünme, bilim, araştırma",         color: "#6366f1" },
  A: { tr: "Sanatsal",    desc: "Yaratıcı ifade, sanat, müzik, yazarlık",     color: "#ec4899" },
  S: { tr: "Sosyal",      desc: "İnsanlarla çalışma, öğretme, yardım etme",  color: "#10b981" },
  E: { tr: "Girişimci",   desc: "Liderlik, satış, girişimcilik, ikna",        color: "#f97316" },
  C: { tr: "Geleneksel",  desc: "Düzenli çalışma, veri, sistemler",           color: "#64748b" },
};


// Blueprint Template A §2 — OFFPP-37 Big Five display labels
const OFFPP_META = [
  { key: "openness",           tr: "Deneyime Açıklık",   desc: "Yeni fikirlere, sanat ve soyut düşünceye yatkınlık",   color: "#8b5cf6" },
  { key: "conscientiousness",  tr: "Öz-Disiplin",        desc: "Planlılık, sorumluluk, akademik süreklilik",            color: "#06b6d4" },
  { key: "extraversion",       tr: "Dışadönüklük",       desc: "Sosyal enerji, grup çalışması ve ağ kurma kapasitesi",  color: "#f97316" },
  { key: "agreeableness",      tr: "Uyumluluk",          desc: "İşbirliği, empati ve çatışmadan kaçınma eğilimi",       color: "#10b981" },
  { key: "emotional_stability", tr: "Duygusal Denge",     desc: "Düşük = baskı altında kaygıya yatkınlık (Nörotizm ters)",  color: "#ef4444" },
];

/** The academic ranking: the order the student saw on the results page.
 *
 *  The server returns the blended ranking plus, per programme, how far the
 *  inventory moved it. A programme's position before that move is therefore
 *  its current position plus the climb, and sorting on that recovers the
 *  ranking the Akademik İlk 10 was drawn from.
 */
function academicOrder(results: MatchResponse): ProgramMatchResult[] {
  return results.results
    .map((r, i) => ({ r, baseRank: i + 1 + (r.assessment_climb ?? 0) }))
    .sort((a, b) => a.baseRank - b.baseRank)
    .map(x => x.r);
}

/** Countries for the Culture Map: those the student's own shortlist leans on.
 *
 *  This used to take the first five distinct countries in engine order, so a
 *  country with one programme at rank 40 could take a slot, while a country
 *  first seen at rank 60 was dropped however many programmes it had further
 *  down. Now: count countries across the top 50 of the academic ranking (the
 *  list the student is shown) and keep the most frequent, up to four.
 */
function cultureCountries(results: MatchResponse): string[] {
  const counts = new Map<string, number>();
  for (const r of academicOrder(results).slice(0, 50)) {
    counts.set(r.country, (counts.get(r.country) ?? 0) + 1);
  }
  return [...counts.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4)
    .map(([c]) => c);
}

// ─── Dialogue guide (same logic as backend, for preview) ─────────────────────

function dialogueGuide(v: StudentVectorInput, name: string): string[] {
  const s: string[] = [];
  // With no completed battery every score here is the engine's neutral 50,
  // and the fallback below would praise a "strong readiness profile" that was
  // never measured. Give practical advice only.
  if (!v.offpp_completed && !v.mpq_completed) {
    return [`Okul seçimi kesinleştikten sonra üniversitenin uluslararası öğrenci ofisi ve Türk öğrenci dernekleriyle erken iletişim kurun.`];
  }
  if (v.flexibility < 45)
    s.push(`${name}, organize ortamlarda en iyi performansını gösterir. Gitmeden 3 ay önce bir kültürel oryantasyon programına başlamasını öneririz.`);
  if (v.social_initiative < 45)
    s.push(`${name} derinlikli ve bağımsız düşünür. Üniversite mentorluk programları ve Türk öğrenci toplulukları adaptasyonu kolaylaştıracaktır.`);
  if (v.cultural_empathy < 50)
    s.push(`Yurt dışının ilk ayları en yoğun uyum dönemidir. Hedef ülkenin kültürü hakkında birlikte araştırma yapmak ${name}'nin özgüvenini güçlendirir.`);
  if (v.emotional_stability < 35)
    s.push(`${name} detay odaklı ve özenlidir. Sınav dönemlerinde baskı yerine 'seni görüyorum ve güveniyorum' mesajları ve haftalık video görüşmeleri öneririz.`);
  if (v.transition_safety < 50)
    s.push(`Okul seçimi kesinleştikten sonra üniversitenin uluslararası öğrenci ofisi ve Türk öğrenci dernekleriyle erken iletişim kurun.`);
  if (s.length === 0)
    s.push(`${name}'nin profili yurt dışı eğitime güçlü bir hazırlık potansiyeli göstermektedir. Kararlarına güvenmek en değerli katkınız olacaktır.`);
  return s;
}

// ─── Score bar ────────────────────────────────────────────────────────────────

function ScoreBar({ label, value, color, desc }: { label: string; value: number; color?: string; desc?: string }) {
  const pct = Math.round(value);
  const bg = color ?? "#6366f1";
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs">
        <span className="font-medium text-slate-700">{label}</span>
        <span className="text-slate-500">{pct}/100</span>
      </div>
      {desc && <p className="text-xs text-slate-400 -mt-0.5">{desc}</p>}
      <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all"
          style={{ width: `${pct}%`, backgroundColor: bg }}
        />
      </div>
    </div>
  );
}

// ─── Match row (compact for report) ──────────────────────────────────────────

function MatchRow({ r, rank }: { r: ProgramMatchResult; rank: number }) {
  const [open, setOpen] = useState(false);
  const score = r.match_score;
  const color = score >= 80 ? "#10b981" : score >= 60 ? "#6366f1" : "#f97316";
  return (
    <div className="border border-slate-100 rounded-2xl shadow-sm overflow-hidden bg-white">
      <div className="flex items-center gap-4 p-4">
        <span className="text-xs font-black text-slate-300 tabular-nums w-6">#{rank}</span>
        <div className="flex-1 min-w-0">
          <p className="font-semibold text-slate-900 text-sm truncate">{r.university_name}</p>
          <p className="text-xs text-slate-500 truncate">{r.program_name} · {r.city}, {r.country}</p>
          {r.scholarships_awarded.filter(s => !s.startsWith("🏅")).map((s, i) => (
            <span key={i} className="inline-block mt-1 mr-1 px-2 py-0.5 bg-emerald-50 text-emerald-700 rounded-full text-xs">🎓 {s}</span>
          ))}
        </div>
        <div className="text-right shrink-0 space-y-0.5">
          <p className="text-2xl font-black" style={{ color }}>{score.toFixed(0)}</p>
          <p className="text-xs text-slate-400">/100</p>
        </div>
        <div className="text-right shrink-0 hidden sm:block">
          <p className="text-sm font-bold text-slate-900">${r.total_annual_cost_usd.toLocaleString()}</p>
          <p className="text-xs text-slate-400">yıllık toplam</p>
        </div>
        <button onClick={() => setOpen(!open)} className="text-xs text-brand-600 shrink-0">
          {open ? "▲" : "▼"}
        </button>
      </div>
      {open && (
        <div className="border-t border-slate-100 p-4 bg-slate-50 grid sm:grid-cols-3 gap-3">
          <div className="text-center bg-white rounded-xl p-3">
            <p className="font-bold text-slate-900">${r.net_tuition_usd.toLocaleString()}</p>
            <p className="text-xs text-slate-400">Net Öğrenim Ücreti</p>
          </div>
          <div className="text-center bg-white rounded-xl p-3">
            <p className="font-bold text-slate-900">${r.monthly_living_cost_usd.toLocaleString()}/ay</p>
            <p className="text-xs text-slate-400">Yaşam Maliyeti (Numbeo)</p>
          </div>
          <div className="text-center bg-white rounded-xl p-3">
            <p className="font-bold text-slate-900">${r.total_annual_cost_usd.toLocaleString()}</p>
            <p className="text-xs text-slate-400">Yıllık Toplam</p>
          </div>
          {r.match_rationale && (
            <div className="sm:col-span-3 text-sm text-slate-600">{r.match_rationale}</div>
          )}
          {r.remediation_steps.length > 0 && (
            <div className="sm:col-span-3 p-3 bg-amber-50 border border-amber-200 rounded-xl">
              <p className="text-xs font-semibold text-amber-700 mb-1">Geliştirme adımları:</p>
              {r.remediation_steps.map((s, i) => (
                <p key={i} className="text-xs text-amber-800">• {s}</p>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ─── Culture Map accordion (Template A §4) ───────────────────────────────────

function CultureMapCard({ report }: { report: CultureClashReport }) {
  const [open, setOpen] = useState(false);
  const riskColors = {
    LOW:    { bg: "bg-emerald-50",  border: "border-emerald-200", text: "text-emerald-700", badge: "bg-emerald-100 text-emerald-800" },
    MEDIUM: { bg: "bg-amber-50",    border: "border-amber-200",   text: "text-amber-700",   badge: "bg-amber-100 text-amber-800" },
    HIGH:   { bg: "bg-red-50",      border: "border-red-200",     text: "text-red-700",     badge: "bg-red-100 text-red-800" },
  };
  const c = riskColors[report.overall_risk_level];

  return (
    <div className={`border rounded-xl overflow-hidden ${c.border}`}>
      <button
        className={`w-full flex items-center justify-between p-4 text-left ${c.bg}`}
        onClick={() => setOpen(!open)}
      >
        <div className="flex items-center gap-3">
          <span className="font-semibold text-slate-800 text-sm">{report.country}</span>
          <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${c.badge}`}>
            {report.overall_risk_tr}
          </span>
        </div>
        <span className={`text-xs font-medium ${c.text}`}>{open ? "▲ Kapat" : "▼ Detay"}</span>
      </button>

      {open && (
        <div className="p-4 bg-white space-y-4 text-sm">
          {/* Scale 1 — Communication */}
          <div>
            <p className="font-semibold text-slate-800 mb-1">
              📢 Geri Bildirim Kültürü — {report.communication_title}
            </p>
            <p className="text-slate-600 leading-relaxed mb-1">{report.communication_reality}</p>
            <p className="text-slate-500 italic mb-1">{report.communication_risk}</p>
            <p className="text-brand-700 font-medium">{report.communication_prescription}</p>
          </div>
          <hr className="border-slate-100" />
          {/* Scale 2 — Persuasion */}
          <div>
            <p className="font-semibold text-slate-800 mb-1">📝 Akademik Yazı Stili</p>
            <p className="text-slate-600 leading-relaxed mb-1">{report.persuasion_reality}</p>
            <p className="text-brand-700 font-medium">{report.persuasion_prescription}</p>
          </div>
          <hr className="border-slate-100" />
          {/* Scale 3 — Disagreeing */}
          <div>
            <p className="font-semibold text-slate-800 mb-1">
              🙋 Sınıf İçi Katılım — {report.disagreeing_title}
            </p>
            <p className="text-slate-600 leading-relaxed mb-1">{report.disagreeing_reality}</p>
            <p className="text-slate-500 italic mb-1">{report.disagreeing_risk}</p>
            <p className="text-brand-700 font-medium">{report.disagreeing_prescription}</p>
          </div>
          <hr className="border-slate-100" />
          {/* Scale 4 — Scheduling */}
          <div>
            <p className="font-semibold text-slate-800 mb-1">
              🗓️ Zaman & Bürokrasi — {report.scheduling_title}
            </p>
            <p className="text-slate-600 leading-relaxed mb-1">{report.scheduling_reality}</p>
            <p className="text-brand-700 font-medium">{report.scheduling_prescription}</p>
          </div>
        </div>
      )}
    </div>
  );
}

// ─── Interest-Major Fit explainer (Template A §3) ─────────────────────────────

function InterestMajorFit({ vector, results }: { vector: StudentVectorInput; results: MatchResponse }) {
  const c = vector.conscientiousness ?? 50;
  const o = vector.openness ?? 50;

  // Determine strength qualitative labels
  const cLabel = c >= 65 ? "yüksek" : c >= 45 ? "orta" : "gelişim alanı";
  const oLabel = o >= 65 ? "yüksek" : o >= 45 ? "orta" : "gelişim alanı";

  // Count I/A RIASEC programs in top results
  const iaCount = results.results.filter(r => {
    const prog = r.program_name ?? "";
    return prog.toLowerCase().includes("design") || prog.toLowerCase().includes("art") ||
           prog.toLowerCase().includes("sanat") || prog.toLowerCase().includes("mimari") ||
           r.university_name.toLowerCase().includes("art");
  }).length;

  return (
    <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-3">
      <h3 className="font-semibold text-slate-800">🎯 İlgi-Program Uyum Analizi</h3>
      <p className="text-xs text-slate-500 leading-relaxed">
        Eşleşme algoritması RIASEC ilgi puanlarını kişilik özellikleriyle birleştirerek
        sadece "ilgi çekici" değil, <em>uzun vadede başarılı olunacak</em> programları öne çıkarır.
      </p>
      <div className="grid sm:grid-cols-2 gap-3">
        <div className="p-3 bg-cyan-50 border border-cyan-200 rounded-xl">
          <p className="text-xs font-semibold text-cyan-800 mb-1">📐 Öz-Disiplin ({c.toFixed(0)}/100 — {cLabel})</p>
          <p className="text-xs text-cyan-700 leading-relaxed">
            {c >= 55
              ? "Yüksek öz-disiplin, yoğun müfredatlı programlarda akademik sürekliliği destekler."
              : c < 45
              ? "Öz-disiplin gelişim alanınız. Sıkı yapılandırılmış programlarda zorluk yaşanabilir; proje bazlı ve esnek müfredatlı programlar daha uyumlu gelebilir."
              : "Orta düzey öz-disiplin geniş bir program yelpazesine uyumludur."}
          </p>
        </div>
        <div className="p-3 bg-violet-50 border border-violet-200 rounded-xl">
          <p className="text-xs font-semibold text-violet-800 mb-1">🌀 Deneyime Açıklık ({o.toFixed(0)}/100 — {oLabel})</p>
          <p className="text-xs text-violet-700 leading-relaxed">
            {o >= 55
              ? "Yüksek açıklık, Sanatsal ve Araştırmacı ilgi profilleriyle birlikte yaratıcı–analitik alanlara yatkınlık gösterir."
              : o < 45
              ? "Açıklık skoru düşük: Girişimci (E) ve Geleneksel (C) programlar daha uyumlu çıkabilir."
              : "Orta düzey açıklık çok yönlü program eşleşmesine olanak tanır."}
          </p>
        </div>
      </div>
      {iaCount > 0 && (
        <div className="p-3 bg-pink-50 border border-pink-200 rounded-xl text-xs text-pink-800">
          <strong>Not:</strong> Eşleşme listenizde {iaCount} Sanatsal/Yaratıcı program yer almaktadır.
          Deneyime Açıklık ({oLabel}) bu programlarda başarınızı doğrudan etkiler.
        </div>
      )}
    </div>
  );
}

// ─── Main page ────────────────────────────────────────────────────────────────

export default function ReportPage() {
  const studentId =
    typeof window !== "undefined" ? localStorage.getItem("kdde_student_id") ?? "" : "";

  const [tab, setTab]                       = useState<"student" | "parent">("student");
  const [vector, setVector]                 = useState<StudentVectorInput | null>(null);
  const [results, setResults]               = useState<MatchResponse | null>(null);
  const [loading, setLoading]               = useState(true);
  const [error, setError]                   = useState("");
  const [cultureReports, setCultureReports] = useState<Record<string, CultureClashReport>>({});

  // Email modal state
  const [showEmailModal, setShowEmailModal] = useState(false);
  const [parentEmail, setParentEmail]       = useState("");
  const [studentName, setStudentName]       = useState("");
  const [emailSending, setEmailSending]     = useState(false);
  const [emailSent, setEmailSent]           = useState(false);

  const reportRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!studentId) { setLoading(false); return; }
    (async () => {
      try {
        const v = await profileApi.getMatchVector(studentId);
        setVector(v);
        const r = await matchApi.run(v);
        setResults(r);

        // Fetch culture map reports for each unique matched country
        const uniqueCountries = cultureCountries(r);
        const reports: Record<string, CultureClashReport> = {};
        await Promise.all(
          uniqueCountries.map(async (country) => {
            try {
              reports[country] = await matchApi.cultureMap(
                country,
                v.emotional_stability_mpq ?? 50,  // MPQ-40 cross-cultural ES
                v.social_initiative ?? 50,
                v.conscientiousness ?? 50,
                v.cultural_empathy ?? 50
              );
            } catch {
              // Skip countries without a culture profile (no crash)
            }
          })
        );
        setCultureReports(reports);
      } catch (e: unknown) {
        setError(e instanceof Error ? e.message : "Yükleme hatası.");
      } finally {
        setLoading(false);
      }
    })();
  }, [studentId]);

  function handlePrint() {
    track("report_downloaded");
    window.print();
  }

  async function handleEmailParent() {
    if (!studentId || !parentEmail || !results) return;
    setEmailSending(true);
    try {
      await reportApi.emailParent(
        studentId,
        parentEmail,
        studentName || "Öğrenci",
        academicOrder(results).slice(0, 3).map((r) => ({
          university_name: r.university_name,
          program_name: r.program_name,
          net_tuition_usd: r.net_tuition_usd,
          monthly_living_cost_usd: r.monthly_living_cost_usd,
          total_annual_cost_usd: r.total_annual_cost_usd,
        }))
      );
      setEmailSent(true);
      setTimeout(() => { setShowEmailModal(false); setEmailSent(false); }, 2500);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "E-posta gönderilemedi.");
    } finally {
      setEmailSending(false);
    }
  }

  if (loading) return (
    <div className="flex flex-col items-center justify-center h-64 gap-3">
      <div className="w-8 h-8 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
      <p className="text-slate-400 text-sm">Rapor hazırlanıyor…</p>
    </div>
  );

  if (error) return (
    <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-sm text-red-700">{error}</div>
  );

  if (!vector || !results) return (
    <div className="card text-center py-16">
      <p className="text-slate-400 text-sm">
        Önce <a href="/assessment" className="text-brand-600 underline">envanterleri tamamla</a> ve{" "}
        <a href="/results" className="text-brand-600 underline">eşleştirmeyi çalıştır</a>.
      </p>
    </div>
  );

  /* The report used to list results.results — the blended ranking, inventory
     included. The results page, since the Academic 10 / Fit 5 split, leads with
     the academic ranking. So the two disagreed: a student told on screen that
     "the inventory produces no meaningful separation in this list" then opened
     a report whose top five were reordered by exactly that inventory, and whose
     parent summary costed those five. Both orderings cannot be the honest one;
     the academic ranking is, because it is the one the student was shown and
     the one the suppression rule says to trust. */
  const ranked = academicOrder(results);

  const top3 = ranked.slice(0, 3);
  const riasecDone = Boolean(vector.riasec_completed);
  const offppDone  = Boolean(vector.offpp_completed);
  const riasecSorted = (["R","I","A","S","E","C"] as const)
    .map(c => ({ code: c, val: (vector as unknown as Record<string, number>)[c.toLowerCase() === "r" ? "realistic" : c.toLowerCase() === "i" ? "investigative" : c.toLowerCase() === "a" ? "artistic" : c.toLowerCase() === "s" ? "social" : c.toLowerCase() === "e" ? "enterprising" : "conventional"] }))
    .sort((a, b) => b.val - a.val);
  const topCode = riasecSorted.slice(0, 3).map(x => x.code).join("");

  // Unique countries from top results that have a culture report
  const matchedCountriesWithReports = cultureCountries(results)
    .filter(c => cultureReports[c]);

  // ── Print styles injected inline ──────────────────────────────────────────
  const printStyle = `
    @media print {
      .no-print { display: none !important; }
      .print-break { page-break-before: always; }
      body { -webkit-print-color-adjust: exact; color-adjust: exact; }
    }
  `;

  const parentGuide = dialogueGuide(vector, studentName || "Öğrenciniz");

  return (
    <div className="max-w-2xl" ref={reportRef}>
      <style>{printStyle}</style>

      {/* ── Top bar ─────────────────────────────────────────── */}
      <div className="flex items-start justify-between mb-6 no-print">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Detaylı Rapor</h1>
          <p className="text-slate-500 text-sm mt-1">
            {results.total_programs_evaluated} program analiz edildi ·{" "}
            {results.eligible_count} uygun bulundu
          </p>
        </div>
        <div className="flex gap-2">
          <button onClick={handlePrint} className="btn-secondary text-sm">
            🖨️ Yazdır / PDF
          </button>
          <button onClick={() => setShowEmailModal(true)} className="btn-primary text-sm">
            ✉️ Ebeveyne Gönder
          </button>
        </div>
      </div>

      {/* ── Tab switcher ─────────────────────────────────────── */}
      <div className="flex gap-1 bg-slate-100 p-1 rounded-xl mb-6 no-print">
        {(["student","parent"] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`flex-1 py-2 rounded-lg text-sm font-semibold transition-all ${
              tab === t ? "bg-white text-slate-900 shadow-sm" : "text-slate-500 hover:text-slate-700"
            }`}
          >
            {t === "student" ? "📄 Öğrenci Raporu" : "👨‍👩‍👧 Ebeveyn Özeti"}
          </button>
        ))}
      </div>

      {/* ══════════════════════════════════════════════════════
          STUDENT REPORT — Template A
      ══════════════════════════════════════════════════════ */}
      {tab === "student" && (
        <div className="space-y-5">

          {/* Header */}
          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm">
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-bold text-slate-800">Unioptt Üniversite Eşleşme Raporu</h2>
              <span className="text-xs text-slate-400">
                {new Date().toLocaleDateString("tr-TR")} · Geçerlilik: 6 ay
              </span>
            </div>
            <div className="flex flex-wrap gap-2 text-xs">
              <span className="px-2.5 py-1 bg-slate-100 rounded-full text-slate-600 font-medium">{CURRICULUM_LABEL[vector.curriculum_type] ?? vector.curriculum_type}</span>
              <span className="px-2.5 py-1 bg-slate-100 rounded-full text-slate-600 font-medium">GPA {(vector.gpa_unweighted ?? 0).toFixed(1)}</span>
              <span className="px-2.5 py-1 bg-slate-100 rounded-full text-slate-600 font-medium">
                Bütçe ${(vector.max_annual_budget_usd ?? 0).toLocaleString()}/yıl
              </span>
              {vector.dual_citizenship && (
                <span className="px-2.5 py-1 bg-emerald-50 text-emerald-700 rounded-full font-medium">
                  🇪🇺 {vector.dual_citizenship} vatandaşlığı
                </span>
              )}
              {vector.languages.map(l => (
                <span key={l.language_code} className="px-2.5 py-1 bg-brand-50 text-brand-600 rounded-full font-medium">
                  {l.language_code} {l.cefr_level}
                </span>
              ))}
            </div>
          </div>

          {/* §2 — Assessment sections.
              Until 18 December 2026 these rendered unconditionally. A student
              who had taken no inventory got six RIASEC bars at 50, "Baskın kod:
              RIA" (the first three letters of a six-way tie), five personality
              bars at 50 and an interpretation of them — the engine's neutral
              placeholders presented as a measured profile. Each section now
              renders only when its battery was actually completed. */}
          {!riasecDone && !offppDone && (
            <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-2">
              <h3 className="font-semibold text-slate-800">İlgi ve Kişilik Profili</h3>
              <p className="text-xs text-slate-500 leading-relaxed">
                Henüz envanter yapılmadı, bu yüzden raporda ilgi ve kişilik analizi yok.
                Eşleşmeler yalnızca akademik bilgilerine, bütçene ve dillerine göre sıralandı.
              </p>
              <a href="/assessment" className="inline-block text-xs font-semibold text-brand-600 hover:text-brand-700">
                Envanteri yap →
              </a>
            </div>
          )}

          {/* §2 — RIASEC Profile */}
          {riasecDone && (
            <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-slate-800">Kariyer İlgi Profili (RIASEC)</h3>
                <span className="text-xs font-bold px-2.5 py-1 bg-brand-50 text-brand-700 rounded-full">
                  Baskın kod: {topCode}
                </span>
              </div>
              {riasecSorted.map(({ code, val }) => (
                <ScoreBar
                  key={code}
                  label={RIASEC_META[code].tr}
                  value={val}
                  color={RIASEC_META[code].color}
                  desc={RIASEC_META[code].desc}
                />
              ))}
              <p className="text-xs text-slate-400 pt-1">
                Baskın kodunuz <strong>{topCode}</strong> — bu profile en uygun programlar
                eşleştirme listesinde yukarıda yer alır.
              </p>
            </div>
          )}

          {/* §2b — IPIP/OFFPP Big Five Profile */}
          {offppDone && (
            <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-3">
              <h3 className="font-semibold text-slate-800">Kişilik Profili (OFFPP-37)</h3>
              <p className="text-xs text-slate-400">
                Unioptt kişilik ölçeği — akademik uyum, sınıf katılımı ve yurt dışı adaptasyonunu etkiler.
              </p>
              {OFFPP_META.map(({ key, tr, desc, color }) => (
                <ScoreBar
                  key={key}
                  label={tr}
                  value={(vector as unknown as Record<string, number>)[key] ?? 50}
                  color={color}
                  desc={desc}
                />
              ))}
            </div>
          )}

          {/* §3 — Interest-Major Fit */}
          {offppDone && (
            <InterestMajorFit vector={vector} results={results} />
          )}

          {/* §5 — Culture Map (per matched country) */}
          {matchedCountriesWithReports.length > 0 && (
            <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-3">
              <div>
                <h3 className="font-semibold text-slate-800">🌍 Kültürel Uyum Haritası</h3>
                <p className="text-xs text-slate-500 mt-1">
                  Erin Meyer'in Kültür Haritası modeline dayalı ülke rehberi (kişiye göre değişmez) —
                  her ülke için iletişim, ikna, tartışma ve zaman kültürü rehberi.
                </p>
              </div>
              {matchedCountriesWithReports.map((country) => (
                <CultureMapCard key={country} report={cultureReports[country]} />
              ))}
            </div>
          )}

          {/* §6 — Match results */}
          <div className="space-y-3">
            <div className="px-1">
              <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
                Tüm Eşleşmeler — {ranked.length} program
              </p>
              {/* This list is the blended ranking: academic eligibility plus the
                  inventory. The results page shows the two separately, so without
                  this line the report's order looks inexplicably different from
                  the Akademik İlk 10 the student saw a moment earlier. */}
              <p className="text-[11px] text-slate-500 mt-0.5 leading-snug">
                Girebileceğin, bütçene uyan ve alanına yakın programlar —
                Sonuçlar sayfasındaki Akademik İlk 10 ile aynı sıralama.
                {results.fit_list_available
                  ? " Envanterin öne çıkardığı programlar Sonuçlar sayfasındaki Sana Uygun bölümünde ayrıca listeleniyor."
                  : ""}
              </p>
            </div>
            {ranked.map((r, i) => (
              <MatchRow key={i} r={r} rank={i + 1} />
            ))}
          </div>

          {/* GDPR notice */}
          <div className="p-4 bg-brand-50 border border-brand-200 rounded-2xl text-xs text-brand-800 leading-relaxed">
            <strong>GDPR Madde 22 — İnsan Denetimi:</strong> Bu rapor yapay zeka destekli
            bir sistem tarafından üretilmiştir. Sertifikalı bir eğitim danışmanından insan
            denetimi talep etme hakkınız bulunmaktadır.{" "}
            <a href="/results" className="underline">Uzman İncelemesi Talep Et →</a>
          </div>
        </div>
      )}

      {/* ══════════════════════════════════════════════════════
          PARENT SUMMARY — Template B — "Aile İletişim ve Güvenlik Özeti"
      ══════════════════════════════════════════════════════ */}
      {tab === "parent" && (
        <div className="space-y-5">
          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm">
            <h2 className="font-bold text-slate-800 mb-1">Aile İletişim ve Güvenlik Özeti</h2>
            <p className="text-xs text-slate-400">
              Bu özet ebeveynler için hazırlanmıştır. Ham psikometrik skorlar içermez;
              bunun yerine öğrencinin güçlü yanlarını destekleyen pratik rehberlik sunar.
            </p>
          </div>

          {/* Financial Blueprint */}
          <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm">
            <h3 className="font-semibold text-slate-800 mb-1">💰 Finansal Plan</h3>
            <p className="text-xs text-slate-500 mb-4">
              Maliyetler Numbeo Küresel Yaşam Endeksi ile hesaplanmıştır
              (öğrenim + kira + yemek + ulaşım, USD/yıl)
            </p>
            <div className="overflow-x-auto">
              <table className="w-full text-sm border-collapse">
                <thead>
                  <tr className="border-b-2 border-slate-100">
                    <th className="py-2 pr-4 text-left font-semibold text-slate-700 text-xs uppercase tracking-wide">Üniversite / Program</th>
                    <th className="py-2 text-right font-semibold text-slate-700 text-xs uppercase tracking-wide">Net Öğrenim</th>
                    <th className="py-2 text-right font-semibold text-slate-700 text-xs uppercase tracking-wide">Yaşam/Ay</th>
                    <th className="py-2 text-right font-semibold text-slate-700 text-xs uppercase tracking-wide">Yıllık Toplam</th>
                  </tr>
                </thead>
                <tbody>
                  {top3.map((r, i) => (
                    <tr key={i} className="border-b border-slate-50">
                      <td className="py-3 pr-4">
                        <p className="font-medium text-slate-800 text-sm">{r.university_name}</p>
                        <p className="text-xs text-slate-400">{r.program_name}</p>
                      </td>
                      <td className="py-3 text-right text-sm">${r.net_tuition_usd.toLocaleString()}</td>
                      <td className="py-3 text-right text-sm">${r.monthly_living_cost_usd.toLocaleString()}</td>
                      <td className="py-3 text-right text-sm font-bold text-slate-900">${r.total_annual_cost_usd.toLocaleString()}</td>
                    </tr>
                  ))}
                  {/* Istanbul comparison row */}
                  <tr className="border-t-2 border-slate-200">
                    <td className="py-2 pr-4 text-xs text-slate-400 italic" colSpan={2}>
                      📍 Karşılaştırma: İstanbul öğrenci yaşam maliyeti
                    </td>
                    <td className="py-2 text-right text-xs text-slate-400">~$550</td>
                    <td className="py-2 text-right text-xs text-slate-400">~$6,600</td>
                  </tr>
                </tbody>
              </table>
            </div>
            {top3.some(r => r.scholarships_awarded.some(s => !s.startsWith("🏅"))) && (
              <div className="mt-3 p-3 bg-emerald-50 border border-emerald-200 rounded-xl">
                <p className="text-xs font-semibold text-emerald-700 mb-1">🎓 Otomatik Burslar:</p>
                {top3.map((r, i) =>
                  r.scholarships_awarded.filter(s => !s.startsWith("🏅")).map((s, j) => (
                    <p key={`${i}-${j}`} className="text-xs text-emerald-800">
                      {r.university_name}: {s}
                    </p>
                  ))
                )}
              </div>
            )}
          </div>

          {/* Culture Risk Overview (Template B §2 — no raw scores) */}
          {matchedCountriesWithReports.length > 0 && (
            <div className="p-5 bg-white border border-slate-100 rounded-2xl shadow-sm space-y-3">
              <h3 className="font-semibold text-slate-800">🌍 Kültürel Uyum Özeti</h3>
              <p className="text-xs text-slate-500 leading-relaxed">
                Hedef ülkenin iletişim ve zaman kültürünün Türkiye'den ne kadar farklı olduğu
                (öğrenciye göre değil, ülkeye göre). Büyük fark bir engel değil, önceden
                hazırlanılabilecek bir alanı gösterir.
              </p>
              <div className="grid sm:grid-cols-2 gap-2">
                {matchedCountriesWithReports.map((country) => {
                  const report = cultureReports[country];
                  const riskConfig = {
                    LOW:    { bg: "bg-emerald-50",  border: "border-emerald-200", badge: "bg-emerald-100 text-emerald-800", icon: "✅" },
                    MEDIUM: { bg: "bg-amber-50",    border: "border-amber-200",   badge: "bg-amber-100 text-amber-800",   icon: "⚠️" },
                    HIGH:   { bg: "bg-red-50",      border: "border-red-200",     badge: "bg-red-100 text-red-800",       icon: "🔴" },
                  }[report.overall_risk_level];
                  return (
                    <div key={country} className={`p-3 rounded-xl border ${riskConfig.bg} ${riskConfig.border}`}>
                      <div className="flex items-center justify-between mb-1">
                        <span className="font-semibold text-slate-800 text-sm">{riskConfig.icon} {country}</span>
                        <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${riskConfig.badge}`}>
                          {report.overall_risk_tr}
                        </span>
                      </div>
                      <p className="text-xs text-slate-600">
                        Geri bildirim: <em>{report.communication_title}</em>
                      </p>
                    </div>
                  );
                })}
              </div>
              <p className="text-xs text-slate-400 pt-1">
                Öğrenci raporunda her ülke için detaylı rehberlik ve hazırlık önerileri bulunmaktadır.
              </p>
            </div>
          )}

          {/* Dialogue Guide */}
          <div className="p-5 bg-amber-50 border border-amber-200 rounded-2xl shadow-sm">
            <h3 className="font-semibold text-slate-800 mb-1">💬 Destekleyici İletişim Rehberi</h3>
            <p className="text-xs text-slate-500 mb-4">
              Öğrencinin kişilik profili incelenerek hazırlanan, güçlü yanlarını destekleyen öneriler.
              Bu bölüm psikolojik analiz değil, ebeveyn-öğrenci ilişkisini güçlendiren pratik rehberliktir.
            </p>
            <ul className="space-y-3">
              {parentGuide.map((g, i) => (
                <li key={i} className="flex gap-3 text-sm text-slate-700">
                  <span className="text-amber-500 mt-0.5 shrink-0">→</span>
                  <span className="leading-relaxed">{g}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Legal */}
          <div className="p-4 bg-slate-50 border border-slate-200 rounded-2xl text-xs text-slate-500 leading-relaxed">
            Bu rapor Unioptt Global Üniversite Eşleştirme Platformu tarafından üretilmiştir.
            GDPR Madde 22 kapsamında insan denetimi talep etme hakkınız bulunmaktadır.
            Psikolojik değerlendirmeler klinik tanı amacı taşımaz.{" "}
            <strong>Rapor geçerlilik tarihi: {new Date(Date.now() + 1000 * 60 * 60 * 24 * 180).toLocaleDateString("tr-TR")}.</strong>
          </div>
        </div>
      )}

      {/* ── Email modal ──────────────────────────────────────── */}
      {showEmailModal && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4 no-print">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-md p-6 space-y-4">
            <div className="flex justify-between items-center">
              <h3 className="font-bold text-slate-900">Ebeveyn Özetini Gönder</h3>
              <button onClick={() => setShowEmailModal(false)} className="text-slate-400 hover:text-slate-600 text-xl">×</button>
            </div>
            <p className="text-sm text-slate-500">
              "Aile İletişim ve Güvenlik Özeti" finansal plan, kültürel uyum özeti ve
              iletişim rehberiyle birlikte gönderilir. Ham psikometrik skorlar yer almaz.
            </p>
            <div>
              <label className="label">Öğrenci Adı (raporda görünecek)</label>
              <input
                className="input"
                placeholder="örn. Deniz"
                value={studentName}
                onChange={(e) => setStudentName(e.target.value)}
              />
            </div>
            <div>
              <label className="label">Ebeveyn E-posta Adresi</label>
              <input
                className="input"
                type="email"
                placeholder="ebeveyn@email.com"
                value={parentEmail}
                onChange={(e) => setParentEmail(e.target.value)}
              />
            </div>
            {emailSent ? (
              <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl text-sm text-emerald-700">
                ✓ E-posta gönderildi.
              </div>
            ) : (
              <button
                onClick={handleEmailParent}
                disabled={emailSending || !parentEmail}
                className="btn-primary w-full justify-center"
              >
                {emailSending ? "Gönderiliyor…" : "✉️ Raporu Gönder"}
              </button>
            )}
            <p className="text-xs text-slate-400 text-center">
              KVKK uyarısı: Yalnızca onaylı ebeveyn iletişim bilgilerine gönderin.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
