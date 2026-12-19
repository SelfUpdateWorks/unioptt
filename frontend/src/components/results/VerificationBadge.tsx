"use client";
import { useEffect, useState } from "react";
import { verificationApi, type ProgrammeVerification } from "@/lib/api";

/** How often to re-check while a programme is still being researched. A run
 *  takes 1–3 minutes after the queue picks it up, and the queue is visited
 *  every 10 minutes, so half a minute is frequent enough to feel live. */
const POLL_MS = 30_000;

const pending = (v?: ProgrammeVerification) =>
  v?.status === "queued" || v?.status === "running" ||
  v?.recheck === "queued" || v?.recheck === "running";

/** Verification status for a set of programme slugs. Best-effort: on any
 *  error it simply returns what it had, and the badges stay hidden. */
export function useVerification(slugs: string[]): Record<string, ProgrammeVerification> {
  const [data, setData] = useState<Record<string, ProgrammeVerification>>({});
  const key = slugs.filter(Boolean).join(",");

  useEffect(() => {
    if (!key) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    const load = () => {
      verificationApi.status(key.split(","))
        .then(v => {
          if (cancelled) return;
          setData(v);
          if (Object.values(v).some(pending)) timer = setTimeout(load, POLL_MS);
        })
        .catch(() => {});
    };
    load();
    return () => { cancelled = true; if (timer) clearTimeout(timer); };
  }, [key]);

  return data;
}

/** Whether the research agent has checked this programme against the
 *  university's own pages. Shortlisting a programme queues that check; the
 *  badge tells the student it is happening, and when it is done. */
export function VerificationBadge({ v }: { v?: ProgrammeVerification }) {
  if (!v) return null;
  if (v.status === "verified") {
    const date = v.verified_at
      ? new Date(v.verified_at).toLocaleDateString("tr-TR", { day: "numeric", month: "short", year: "numeric" })
      : null;
    const checked = v.sections?.["Verified"] ?? 0;
    const total = Object.values(v.sections ?? {}).reduce((a, b) => a + b, 0);
    return (
      <span
        className="inline-block text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700"
        title={`Başvuru koşulları üniversitenin kendi sayfalarından kontrol edildi${total ? ` (${checked}/${total} bölüm doğrulandı)` : ""}. Ayrıntılar Hazırlan sayfasında.`}
      >
        ✓ Resmî sayfalardan kontrol edildi{date ? ` · ${date}` : ""}
      </span>
    );
  }
  if (v.status === "queued" || v.status === "running") {
    return (
      <span
        className="inline-block text-[10px] font-bold px-2 py-0.5 rounded-full bg-sky-50 text-sky-700"
        title="Bu programın koşulları üniversitenin kendi sayfalarından kontrol ediliyor. Genellikle 15 dakika içinde biter; hazır olunca Hazırlan sayfası kaynaklı bilgiyle güncellenir."
      >
        ⏳ {v.status === "running" ? "Resmî sayfalar şu an kontrol ediliyor" : "Resmî sayfa kontrolü sırada"}
      </span>
    );
  }
  return null;
}
