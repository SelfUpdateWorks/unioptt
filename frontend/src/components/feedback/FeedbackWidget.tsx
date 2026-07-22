"use client";
/**
 * FeedbackWidget — Alpha floating feedback button.
 *
 * Non-intrusive: small pill tucked in the bottom-right corner.
 * Lightweight: file input only (no heavy html2canvas dependency).
 * Self-contained: all state is local, no props required.
 *
 * Captured metadata (never asks the user):
 *   - Current page path (window.location.pathname)
 *   - Browser name + version + screen resolution
 *   - Anonymous analytics session ID (from sessionStorage)
 *   - Timestamp (added by the backend)
 *
 * PII: none. No user IDs, emails, or personal details ever leave the widget.
 */
import { useState, useRef, useCallback } from "react";
import { feedbackApi } from "@/lib/api";

/* ─── Types ──────────────────────────────────────────────────────────────────── */

type FeedbackType = "confusing" | "bug" | "suggestion" | "general";

interface FeedbackTypeConfig {
  id:    FeedbackType;
  icon:  string;
  label: string;
}

/* ─── Constants ──────────────────────────────────────────────────────────────── */

const FEEDBACK_TYPES: FeedbackTypeConfig[] = [
  { id: "confusing",  icon: "😕", label: "Kafa Karışıklığı" },
  { id: "bug",        icon: "🐛", label: "Hata"             },
  { id: "suggestion", icon: "💡", label: "Öneri"            },
  { id: "general",    icon: "💬", label: "Genel"            },
];

const MAX_IMAGE_BYTES = 3 * 1024 * 1024; // 3 MB

/* ─── Helpers ────────────────────────────────────────────────────────────────── */

function getBrowserInfo(): string {
  if (typeof navigator === "undefined") return "";
  const ua = navigator.userAgent;
  let browser = "Unknown";
  if (ua.includes("Edg/"))       browser = `Edge ${ua.match(/Edg\/([\d.]+)/)?.[1] ?? ""}`;
  else if (ua.includes("Chrome"))  browser = `Chrome ${ua.match(/Chrome\/([\d.]+)/)?.[1] ?? ""}`;
  else if (ua.includes("Firefox")) browser = `Firefox ${ua.match(/Firefox\/([\d.]+)/)?.[1] ?? ""}`;
  else if (ua.includes("Safari"))  browser = `Safari ${ua.match(/Version\/([\d.]+)/)?.[1] ?? ""}`;
  const res = typeof screen !== "undefined" ? `${screen.width}×${screen.height}` : "";
  return [browser, res].filter(Boolean).join(" / ");
}

function getSessionId(): string | undefined {
  if (typeof sessionStorage === "undefined") return undefined;
  return sessionStorage.getItem("kdde_session_id") ?? undefined;
}

function getCurrentPage(): string {
  if (typeof window === "undefined") return "";
  return window.location.pathname;
}

/* ─── Component ─────────────────────────────────────────────────────────────── */

export function FeedbackWidget() {
  const [open,       setOpen]       = useState(false);
  const [type,       setType]       = useState<FeedbackType | null>(null);
  const [message,    setMessage]    = useState("");
  const [screenshot, setScreenshot] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [success,    setSuccess]    = useState(false);
  const [error,      setError]      = useState("");

  const fileInputRef = useRef<HTMLInputElement>(null);

  const resetForm = useCallback(() => {
    setType(null);
    setMessage("");
    setScreenshot(null);
    setSubmitting(false);
    setSuccess(false);
    setError("");
  }, []);

  function handleOpen() {
    resetForm();
    setOpen(true);
  }

  function handleClose() {
    setOpen(false);
    // Delay reset so the widget doesn't flash blank content during close
    setTimeout(resetForm, 250);
  }

  function handleImageSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > MAX_IMAGE_BYTES) {
      setError("Görüntü 3 MB'tan küçük olmalı.");
      return;
    }
    const reader = new FileReader();
    reader.onload = (ev) => {
      setScreenshot(ev.target?.result as string);
      setError("");
    };
    reader.readAsDataURL(file);
    // Reset so the same file can be re-attached after removing
    e.target.value = "";
  }

  async function handleSubmit() {
    if (!type) {
      setError("Lütfen bir kategori seç.");
      return;
    }
    setSubmitting(true);
    setError("");
    try {
      await feedbackApi.submit({
        feedback_type:   type,
        message:         message.trim() || undefined,
        current_page:    getCurrentPage(),
        browser_info:    getBrowserInfo(),
        screenshot_data: screenshot ?? undefined,
        session_id:      getSessionId(),
      });
      setSuccess(true);
      setTimeout(handleClose, 2200);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Gönderilemedi. Tekrar dene.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      {/* ── Floating trigger ────────────────────────────────────────────────── */}
      <button
        onClick={handleOpen}
        aria-label="Geri bildirim gönder"
        className={`
          fixed bottom-5 right-5 z-40
          flex items-center gap-1.5 px-3 py-2
          bg-white/80 hover:bg-white
          border border-slate-200 hover:border-slate-300
          shadow-md hover:shadow-lg
          rounded-full
          text-[11px] font-semibold text-slate-500 hover:text-slate-800
          backdrop-blur-sm transition-all duration-150
          active:scale-95
        `}
      >
        <span className="text-sm leading-none">💬</span>
        <span className="hidden sm:inline">Geri Bildirim</span>
      </button>

      {/* ── Modal ───────────────────────────────────────────────────────────── */}
      {open && (
        <>
          {/* Backdrop — closes on click */}
          <div
            className="fixed inset-0 z-40"
            onClick={handleClose}
            aria-hidden
          />

          {/* Panel — positioned above the trigger button */}
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Geri bildirim formu"
            className="
              fixed bottom-16 right-5 z-50
              w-80 max-w-[calc(100vw-2.5rem)]
              bg-white border border-slate-200
              rounded-2xl shadow-2xl overflow-hidden
            "
          >
            {/* Header */}
            <div className="flex items-center justify-between px-4 py-3 border-b border-slate-100">
              <p className="text-sm font-bold text-slate-900">Geri Bildirim Gönder</p>
              <button
                onClick={handleClose}
                aria-label="Kapat"
                className="w-7 h-7 flex items-center justify-center rounded-lg
                           text-slate-400 hover:text-slate-700 hover:bg-slate-100
                           text-lg leading-none transition-colors"
              >
                ×
              </button>
            </div>

            {success ? (
              /* ── Success ────────────────────────────────────────────────── */
              <div className="px-4 py-10 text-center">
                <p className="text-4xl mb-3">✓</p>
                <p className="text-sm font-semibold text-slate-800">
                  Gönderildi — teşekkürler!
                </p>
                <p className="text-xs text-slate-400 mt-1">
                  Geri bildirimlerin ürünü iyileştiriyor.
                </p>
              </div>
            ) : (
              /* ── Form ───────────────────────────────────────────────────── */
              <div className="p-4 space-y-4">

                {/* Type picker */}
                <div>
                  <p className="text-[11px] font-semibold text-slate-400 uppercase tracking-wide mb-2">
                    Kategori
                  </p>
                  <div className="grid grid-cols-2 gap-1.5">
                    {FEEDBACK_TYPES.map((ft) => (
                      <button
                        key={ft.id}
                        onClick={() => { setType(ft.id); setError(""); }}
                        className={`
                          flex items-center gap-2 px-3 py-2.5 rounded-xl border
                          text-left text-xs font-medium transition-colors
                          ${type === ft.id
                            ? "border-brand-400 bg-brand-50 text-brand-800"
                            : "border-slate-100 bg-slate-50 text-slate-600 hover:border-slate-300 hover:bg-white"
                          }
                        `}
                      >
                        <span className="text-base leading-none shrink-0" aria-hidden>
                          {ft.icon}
                        </span>
                        <span>{ft.label}</span>
                      </button>
                    ))}
                  </div>
                </div>

                {/* Message */}
                <div>
                  <label className="text-[11px] font-semibold text-slate-400 uppercase tracking-wide block mb-1.5">
                    Mesaj{" "}
                    <span className="normal-case text-slate-300">(isteğe bağlı)</span>
                  </label>
                  <textarea
                    className="
                      w-full resize-none text-xs rounded-xl border border-slate-200
                      focus:outline-none focus:ring-2 focus:ring-brand-300
                      p-2.5 text-slate-700 placeholder:text-slate-300 bg-slate-50
                    "
                    rows={3}
                    placeholder="Bu sayfada ne gördün?"
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    maxLength={2000}
                  />
                </div>

                {/* Screenshot */}
                <div>
                  {screenshot ? (
                    <div className="flex items-center gap-3">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img
                        src={screenshot}
                        alt="Ekran görüntüsü önizlemesi"
                        className="w-16 h-12 object-cover rounded-lg border border-slate-200 shrink-0"
                      />
                      <div className="min-w-0">
                        <p className="text-xs text-slate-500 truncate">Ekran görüntüsü eklendi</p>
                        <button
                          onClick={() => setScreenshot(null)}
                          className="text-[11px] text-red-500 hover:text-red-700 transition-colors"
                        >
                          Kaldır
                        </button>
                      </div>
                    </div>
                  ) : (
                    <button
                      onClick={() => fileInputRef.current?.click()}
                      className="text-xs text-slate-400 hover:text-slate-600 transition-colors"
                    >
                      📎 Ekran görüntüsü ekle
                    </button>
                  )}
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    className="hidden"
                    onChange={handleImageSelect}
                  />
                </div>

                {/* Error */}
                {error && (
                  <p className="text-[11px] text-red-600 bg-red-50 border border-red-200 px-3 py-2 rounded-xl">
                    {error}
                  </p>
                )}

                {/* Submit */}
                <button
                  onClick={handleSubmit}
                  disabled={submitting || !type}
                  className="
                    w-full py-2.5 rounded-xl text-sm font-semibold
                    flex items-center justify-center gap-2 transition-colors
                    bg-slate-900 text-white
                    hover:bg-slate-700
                    disabled:bg-slate-100 disabled:text-slate-400
                    disabled:cursor-not-allowed
                  "
                >
                  {submitting ? (
                    <>
                      <span className="w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin" />
                      Gönderiliyor…
                    </>
                  ) : (
                    "Gönder"
                  )}
                </button>

                {/* Privacy note */}
                <p className="text-[10px] text-slate-300 text-center leading-relaxed">
                  Sayfa adresi ve tarayıcı bilgisi otomatik eklenir. Kişisel veri toplanmaz.
                </p>
              </div>
            )}
          </div>
        </>
      )}
    </>
  );
}
