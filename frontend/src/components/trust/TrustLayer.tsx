/**
 * TrustLayer — Alpha trust, transparency, and compliance elements.
 *
 * Three self-contained exports, each used in a different placement:
 *
 *   EarlyAccessBadge  → dashboard header, beside the logo
 *   ResultsTrustStrip → explore page, between the header row and the DNA strip
 *   TrustFooter       → dashboard layout, bottom of every page
 *
 * Tone guide: warm, honest, never legalistic.
 * No walls of text. No alarming language. Just clear, human copy.
 */

// ─── Early Access Badge ────────────────────────────────────────────────────────
//
// Small pill shown in the header so users always know they're in alpha.
// Keeps expectations calibrated without being intrusive.

export function EarlyAccessBadge() {
  return (
    <span
      className="
        inline-flex items-center gap-1
        px-2 py-0.5
        text-[10px] font-bold tracking-wide
        bg-amber-50 text-amber-700
        border border-amber-200
        rounded-full
        select-none
      "
      aria-label="Erken erişim sürümü"
    >
      <span aria-hidden>✦</span>
      <span>Erken Erişim</span>
    </span>
  );
}

// ─── Results Trust Strip ───────────────────────────────────────────────────────
//
// Shown once on the explore page when results are visible.
// Covers: recommendation disclaimer, XAI statement, alpha data note.
// Kept to three short lines so it reads at a glance, not as small print.

export function ResultsTrustStrip() {
  return (
    <div
      className="
        rounded-xl border border-slate-100 bg-slate-50
        px-4 py-3
        space-y-1
      "
      role="note"
      aria-label="Öneri şeffaflık bildirimi"
    >
      {/* Personalisation + disclaimer */}
      <div className="flex items-start gap-2">
        <span className="text-sm shrink-0 mt-px" aria-hidden>🎯</span>
        <p className="text-[12px] text-slate-600 leading-snug">
          <span className="font-semibold text-slate-800">Öneriler</span>, profiliniz ve güncel program verileri
          kullanılarak kişiselleştirilmektedir.{" "}
          <span className="text-slate-500">
            Başvurmadan önce kabul koşullarını üniversitenin resmi web sitesinden teyit ediniz.
          </span>
        </p>
      </div>

      {/* Explainable AI */}
      <div className="flex items-start gap-2">
        <span className="text-sm shrink-0 mt-px" aria-hidden>🔍</span>
        <p className="text-[12px] text-slate-500 leading-snug">
          Her eşleşmenin gerekçesini kart detaylarında bulabilirsiniz — kara kutu değil, açıklamalı bir sistem.
        </p>
      </div>

      {/* Alpha data note */}
      <div className="flex items-start gap-2">
        <span className="text-sm shrink-0 mt-px" aria-hidden>✦</span>
        <p className="text-[12px] text-slate-400 leading-snug">
          Erken erişim sürümü · Program verileri sürekli güncellenmektedir.
        </p>
      </div>
    </div>
  );
}

// ─── Trust Footer ──────────────────────────────────────────────────────────────
//
// Thin strip at the bottom of every dashboard page.
// Privacy statement + version indicator. One line, low visual weight.

export function TrustFooter() {
  return (
    <footer
      className="
        border-t border-slate-100
        bg-white
        py-3 px-6
        text-center
      "
    >
      <p className="text-[11px] text-slate-400 leading-relaxed">
        Verileriniz yalnızca eşleştirme amacıyla kullanılır ve üçüncü taraflarla paylaşılmaz.
        {" · "}
        GDPR &amp; KVKK uyumlu
        {" · "}
        <span className="text-slate-300">Unioptt Alpha v0.1</span>
      </p>
    </footer>
  );
}
