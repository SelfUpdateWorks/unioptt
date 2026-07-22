"use client";
/**
 * Founder Mode — Alpha Monitoring Dashboard
 *
 * Access gate: NEXT_PUBLIC_ADMIN_ENABLED must equal "true".
 * API auth:    X-Admin-Key header from NEXT_PUBLIC_ADMIN_KEY env var.
 *
 * This page is intentionally NOT linked from the navigation.
 * Navigate to /admin directly.  The URL itself is not a secret —
 * the X-Admin-Key header is the security boundary.
 *
 * No personal information is displayed.
 */

import { useState, useEffect, useCallback } from "react";

// ─── Types ────────────────────────────────────────────────────────────────────

interface Overview {
  generated_at: string;
  users:        { total: number };
  assessments:  { started: number; completed: number; completion_rate: number | null };
  funnel:       Record<string, number>;
  most_abandoned_step: string | null;
  universities: {
    most_viewed:      { name: string; count: number }[];
    most_shortlisted: { name: string; count: number }[];
  };
  avg_result_count: number | null;
  feedback: { total: number; by_type: Record<string, number> };
  recent_errors: { id: string; message: string; page: string; at: string }[];
  insight_responses: Record<string, number>;
  event_totals: Record<string, number>;
}

// ─── Constants ─────────────────────────────────────────────────────────────────

const ADMIN_ENABLED = process.env.NEXT_PUBLIC_ADMIN_ENABLED === "true";
const ADMIN_KEY     = process.env.NEXT_PUBLIC_ADMIN_KEY ?? "";
const BASE_URL      = process.env.NEXT_PUBLIC_API_URL   ?? "http://localhost:8000";

const FUNNEL_LABELS: Record<string, string> = {
  onboarding_started:   "Onboarding başladı",
  profile_completed:    "Profil tamamlandı",
  assessment_started:   "Envanter başladı",
  assessment_completed: "Envanter tamamlandı",
  recommendations_viewed: "Sonuçlar görüntülendi",
};

const FB_TYPE_LABELS: Record<string, string> = {
  confusing:          "Kafa karışıklığı 😕",
  bug:                "Hata 🐛",
  suggestion:         "Öneri 💡",
  general:            "Genel 💬",
  assessment_insight: "Keşif sorusu 🎯",
};

const INSIGHT_LABELS: Record<string, string> = {
  definitely: "Kesinlikle ✨",
  maybe:      "Belki 🤔",
  not_really: "Pek değil 😐",
};

// ─── Helpers ──────────────────────────────────────────────────────────────────

function fmt(n: number | null | undefined): string {
  if (n == null) return "—";
  return n.toLocaleString("tr-TR");
}

function pct(n: number | null): string {
  if (n == null) return "—";
  return `${n}%`;
}

function relTime(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime();
  const m = Math.floor(diff / 60_000);
  if (m < 1)   return "Az önce";
  if (m < 60)  return `${m}dk önce`;
  const h = Math.floor(m / 60);
  if (h < 24)  return `${h}sa önce`;
  return `${Math.floor(h / 24)}g önce`;
}

// ─── Sub-components ───────────────────────────────────────────────────────────

function Stat({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="bg-slate-800 border border-slate-700 rounded-xl p-4">
      <p className="text-[11px] font-semibold uppercase tracking-widest text-slate-400 mb-1">{label}</p>
      <p className="text-2xl font-bold text-white tabular-nums">{value}</p>
      {sub && <p className="text-[11px] text-slate-500 mt-0.5">{sub}</p>}
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="space-y-2">
      <h2 className="text-[11px] font-bold uppercase tracking-widest text-slate-500">{title}</h2>
      {children}
    </div>
  );
}

function RankList({ items, valueKey, label }: {
  items: { name: string; count: number }[];
  valueKey?: string;
  label: string;
}) {
  if (items.length === 0) {
    return <p className="text-slate-600 text-xs italic">Henüz veri yok.</p>;
  }
  const max = items[0]?.count ?? 1;
  return (
    <div className="space-y-1.5">
      {items.map((item, i) => (
        <div key={item.name} className="flex items-center gap-3">
          <span className="text-[11px] text-slate-500 w-4 shrink-0 tabular-nums">{i + 1}</span>
          <div className="flex-1 min-w-0">
            <div className="flex items-center justify-between mb-0.5">
              <span className="text-xs text-slate-200 truncate">{item.name}</span>
              <span className="text-[11px] text-slate-400 tabular-nums shrink-0 ml-2">{item.count}</span>
            </div>
            <div className="h-1 bg-slate-700 rounded-full overflow-hidden">
              <div
                className="h-full bg-indigo-500 rounded-full"
                style={{ width: `${Math.round((item.count / max) * 100)}%` }}
              />
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

// ─── Main page ────────────────────────────────────────────────────────────────

export default function AdminPage() {

  // Gate — render nothing if env var is absent
  if (!ADMIN_ENABLED) {
    return null;
  }

  const [data,    setData]    = useState<Overview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState("");

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`${BASE_URL}/admin/overview`, {
        headers: { "X-Admin-Key": ADMIN_KEY },
      });
      if (res.status === 403) {
        setError("Geçersiz admin anahtarı. NEXT_PUBLIC_ADMIN_KEY doğru ayarlandı mı?");
        return;
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setData(await res.json());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Bağlantı hatası.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  // ── Shared page shell ────────────────────────────────────────────────────

  return (
    <div className="min-h-screen bg-slate-900 text-white">
      {/* Header */}
      <header className="border-b border-slate-800 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="text-slate-500 font-bold">Unioptt</span>
          <span className="px-2 py-0.5 text-[10px] font-bold bg-amber-900 text-amber-300 border border-amber-700 rounded-full">
            Kurucu Modu
          </span>
        </div>
        <div className="flex items-center gap-3">
          {data && (
            <span className="text-[11px] text-slate-600">
              {relTime(data.generated_at)}
            </span>
          )}
          <button
            onClick={fetchData}
            disabled={loading}
            className="text-xs px-3 py-1.5 bg-slate-800 border border-slate-700 rounded-lg text-slate-300 hover:bg-slate-700 disabled:opacity-40 transition-colors"
          >
            {loading ? "Yükleniyor…" : "↻ Yenile"}
          </button>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-8 space-y-10">

        {/* Error state */}
        {error && (
          <div className="p-4 bg-red-900/40 border border-red-700 rounded-xl text-sm text-red-300">
            {error}
          </div>
        )}

        {/* Skeleton while loading */}
        {loading && !data && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 animate-pulse">
            {[...Array(8)].map((_, i) => (
              <div key={i} className="h-20 bg-slate-800 rounded-xl" />
            ))}
          </div>
        )}

        {data && (
          <>
            {/* ── Key metrics ─────────────────────────────────────────────── */}
            <Section title="Genel Bakış">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <Stat
                  label="Kullanıcılar"
                  value={fmt(data.users.total)}
                />
                <Stat
                  label="Envanter Tamamlama"
                  value={pct(data.assessments.completion_rate)}
                  sub={`${fmt(data.assessments.completed)} / ${fmt(data.assessments.started)} başladı`}
                />
                <Stat
                  label="Ort. Sonuç Sayısı"
                  value={data.avg_result_count != null ? fmt(data.avg_result_count) : "—"}
                  sub="eşleştirme başına"
                />
                <Stat
                  label="Geri Bildirim"
                  value={fmt(data.feedback.total)}
                  sub="toplam submission"
                />
              </div>
            </Section>

            {/* ── Onboarding funnel ──────────────────────────────────────── */}
            <Section title="Onboarding Dönüşüm Hunisi">
              <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 space-y-3">
                {Object.entries(data.funnel).map(([step, count]) => {
                  const firstCount = Object.values(data.funnel)[0] || 1;
                  const bar = Math.round((count / firstCount) * 100);
                  const isWorst = step === data.most_abandoned_step;
                  return (
                    <div key={step}>
                      <div className="flex items-center justify-between mb-1">
                        <span className={`text-xs ${isWorst ? "text-amber-400 font-semibold" : "text-slate-300"}`}>
                          {FUNNEL_LABELS[step] ?? step}
                          {isWorst && <span className="ml-2 text-[10px] px-1.5 py-0.5 bg-amber-900 text-amber-400 rounded-full">En çok terkedilen</span>}
                        </span>
                        <span className="text-xs text-slate-400 tabular-nums">{fmt(count)}</span>
                      </div>
                      <div className="h-1.5 bg-slate-700 rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full transition-all ${isWorst ? "bg-amber-500" : "bg-indigo-500"}`}
                          style={{ width: `${bar}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </Section>

            {/* ── University rankings ─────────────────────────────────────── */}
            <div className="grid sm:grid-cols-2 gap-6">
              <Section title="En Çok Görüntülenen Üniversiteler">
                <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
                  <RankList items={data.universities.most_viewed} label="görüntüleme" />
                </div>
              </Section>
              <Section title="En Çok Listeye Eklenen">
                <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
                  <RankList items={data.universities.most_shortlisted} label="ekleme" />
                </div>
              </Section>
            </div>

            {/* ── Feedback breakdown ──────────────────────────────────────── */}
            <div className="grid sm:grid-cols-2 gap-6">
              <Section title="Geri Bildirim Dağılımı">
                <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 space-y-2">
                  {Object.entries(data.feedback.by_type).length === 0 && (
                    <p className="text-slate-600 text-xs italic">Henüz geri bildirim yok.</p>
                  )}
                  {Object.entries(data.feedback.by_type).map(([type, count]) => (
                    <div key={type} className="flex items-center justify-between text-sm">
                      <span className="text-slate-300">{FB_TYPE_LABELS[type] ?? type}</span>
                      <span className="text-white font-semibold tabular-nums">{count}</span>
                    </div>
                  ))}
                </div>
              </Section>
              <Section title="Keşif Sorusu Yanıtları">
                <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 space-y-2">
                  {Object.keys(data.insight_responses).length === 0 && (
                    <p className="text-slate-600 text-xs italic">Henüz yanıt yok.</p>
                  )}
                  {Object.entries(data.insight_responses).map(([r, count]) => (
                    <div key={r} className="flex items-center justify-between text-sm">
                      <span className="text-slate-300">{INSIGHT_LABELS[r] ?? r}</span>
                      <span className="text-white font-semibold tabular-nums">{count}</span>
                    </div>
                  ))}
                </div>
              </Section>
            </div>

            {/* ── Recent errors ───────────────────────────────────────────── */}
            <Section title="Son Hata Bildirimleri">
              {data.recent_errors.length === 0 ? (
                <div className="bg-slate-800 border border-slate-700 rounded-xl p-5 text-center">
                  <p className="text-slate-500 text-sm">✓ Hata bildirimi yok</p>
                </div>
              ) : (
                <div className="space-y-2">
                  {data.recent_errors.map(err => (
                    <div
                      key={err.id}
                      className="bg-slate-800 border border-slate-700 rounded-xl px-4 py-3 flex items-start gap-3"
                    >
                      <span className="text-red-500 shrink-0 mt-0.5">🐛</span>
                      <div className="flex-1 min-w-0">
                        <p className="text-xs text-slate-300 leading-snug line-clamp-2">
                          {err.message || <em className="text-slate-600">Mesaj yok</em>}
                        </p>
                        <p className="text-[11px] text-slate-600 mt-1">
                          {err.page || "—"} · {relTime(err.at)}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Section>

            {/* ── Raw event totals (collapsed) ────────────────────────────── */}
            <Section title="Ham Etkinlik Sayıları">
              <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-x-6 gap-y-2">
                  {Object.entries(data.event_totals)
                    .sort((a, b) => b[1] - a[1])
                    .map(([event, count]) => (
                      <div key={event} className="flex items-center justify-between text-xs">
                        <span className="text-slate-500 font-mono truncate">{event}</span>
                        <span className="text-slate-300 tabular-nums ml-2 shrink-0">{count}</span>
                      </div>
                    ))}
                </div>
              </div>
            </Section>

            {/* Footer note */}
            <p className="text-[11px] text-slate-700 text-center pb-8">
              Founder Mode · Unioptt Alpha · Kişisel veri gösterilmemektedir
            </p>
          </>
        )}
      </main>
    </div>
  );
}
