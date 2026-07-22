"use client";
/**
 * analytics.ts — Privacy-friendly product analytics for Unioptt.
 *
 * Architecture
 * ────────────
 *  track(event, props)      ← called by product code
 *       │
 *  AnalyticsAdapter interface
 *       │
 *  ┌────┴──────────────────────────────────────────────┐
 *  │  LocalStorageBuffer (Alpha default)               │
 *  │  PostHog / Plausible / Mixpanel / GA4 via swap   │
 *  └───────────────────────────────────────────────────┘
 *
 * Swapping backends — example (PostHog):
 *   import posthog from 'posthog-js';
 *   posthog.init('YOUR_KEY', { api_host: 'https://eu.posthog.com' });
 *   configureAnalytics({ track: (n, p) => posthog.capture(n, p) });
 *
 * Privacy guarantees (enforced here, never in callers):
 *   ✓ No student_profile_id, user_id, email, name, GPA, budget, or birth year
 *   ✓ University / program names are public catalogue data — safe to collect
 *   ✓ Session ID is a random UUID per browser tab, never tied to identity
 *   ✓ Session count lives in localStorage as an anonymous integer
 */

import { useRef } from "react";

/* ─── Event catalog ─────────────────────────────────────────────────────────── */

export type EventName =
  | "landing_viewed"
  | "onboarding_started"
  | "profile_completed"
  | "assessment_started"
  | "assessment_completed"
  | "recommendations_viewed"
  | "university_opened"
  | "shortlist_added"
  | "shortlist_removed"
  | "prepare_page_visited"
  | "report_downloaded"
  | "returned_user"
  | "session_ended";

/* ─── Adapter interface ─────────────────────────────────────────────────────── */

export interface AnalyticsAdapter {
  /** Fire an analytics event. Must never throw. */
  track(name: string, properties?: Record<string, unknown>): void;
}

/* ─── LocalStorageBuffer (default for Alpha) ────────────────────────────────── */

const BUFFER_KEY   = "kdde_analytics";
const MAX_BUFFERED = 200;

class LocalStorageBuffer implements AnalyticsAdapter {
  track(name: string, properties?: Record<string, unknown>): void {
    if (typeof window === "undefined") return;
    try {
      const raw   = localStorage.getItem(BUFFER_KEY);
      const log: unknown[] = raw ? (JSON.parse(raw) as unknown[]) : [];
      log.push({ event: name, ...properties });
      if (log.length > MAX_BUFFERED) log.splice(0, log.length - MAX_BUFFERED);
      localStorage.setItem(BUFFER_KEY, JSON.stringify(log));
    } catch { /* quota exceeded — drop silently */ }
    if (process.env.NODE_ENV !== "production") {
      // eslint-disable-next-line no-console
      console.debug("[analytics]", name, properties ?? "");
    }
  }
}

/* ─── Session management ────────────────────────────────────────────────────── */

const SS_SESSION_ID   = "kdde_session_id";
const SS_SESSION_START = "kdde_session_start";
const SS_LAST_STEP    = "kdde_last_step";
const LS_SESSIONS_CNT = "kdde_sessions_count";

function getOrCreateSessionId(): string {
  if (typeof window === "undefined") return "";
  let id = sessionStorage.getItem(SS_SESSION_ID);
  if (!id) {
    id =
      typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
        ? crypto.randomUUID()
        : Math.random().toString(36).slice(2) + Date.now().toString(36);
    sessionStorage.setItem(SS_SESSION_ID, id);
    sessionStorage.setItem(SS_SESSION_START, String(Date.now()));
  }
  return id;
}

function getSessionDurationS(): number {
  if (typeof window === "undefined") return 0;
  const start = Number(sessionStorage.getItem(SS_SESSION_START) ?? "0");
  return start > 0 ? Math.round((Date.now() - start) / 1000) : 0;
}

/** Returns how many times the app has been loaded in this browser. */
export function getSessionsCount(): number {
  if (typeof window === "undefined") return 0;
  return Number(localStorage.getItem(LS_SESSIONS_CNT) ?? "0");
}

function incrementSessionsCount(): number {
  if (typeof window === "undefined") return 0;
  const next = getSessionsCount() + 1;
  localStorage.setItem(LS_SESSIONS_CNT, String(next));
  return next;
}

/* ─── Module state ──────────────────────────────────────────────────────────── */

let _adapter: AnalyticsAdapter = new LocalStorageBuffer();
let _initialized = false;

/* ─── Auto-initialization ───────────────────────────────────────────────────── */

function ensureInitialized(): void {
  if (typeof window === "undefined" || _initialized) return;
  _initialized = true;

  getOrCreateSessionId();
  incrementSessionsCount();

  // Emit session_ended when the tab is hidden (close / navigate away / phone locks)
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState !== "hidden") return;
    const dropOffStep = sessionStorage.getItem(SS_LAST_STEP) ?? "";
    try {
      _adapter.track("session_ended", {
        duration_s:    getSessionDurationS(),
        drop_off_step: dropOffStep,
        timestamp:     new Date().toISOString(),
        session_id:    sessionStorage.getItem(SS_SESSION_ID) ?? "",
      });
    } catch { /* ignore */ }
  });
}

/* ─── Public API — configureAnalytics ───────────────────────────────────────── */

/**
 * Swap the analytics backend at app startup.
 * Call this once before any track() calls, e.g. in the root layout.
 *
 * @example
 * // PostHog
 * import posthog from 'posthog-js';
 * posthog.init('YOUR_KEY');
 * configureAnalytics({ track: (name, props) => posthog.capture(name, props) });
 *
 * @example
 * // Plausible (event-only, no identify)
 * configureAnalytics({
 *   track: (name, props) => window.plausible?.(name, { props }),
 * });
 */
export function configureAnalytics(adapter: AnalyticsAdapter): void {
  _adapter = adapter;
}

/* ─── Public API — track ────────────────────────────────────────────────────── */

// Overloads give callers compile-time errors for wrong/missing properties.
// Events with no properties: the second argument is omitted.
// Events with properties: the second argument is required and typed.

export function track(event: "landing_viewed"):     void;
export function track(event: "onboarding_started"): void;
export function track(event: "report_downloaded"):  void;

export function track(event: "profile_completed",    properties: { time_spent_s: number }): void;
export function track(event: "assessment_started",   properties: { battery: string }): void;
export function track(event: "assessment_completed", properties: { battery: string; time_spent_s: number }): void;
export function track(event: "recommendations_viewed", properties: { result_count: number }): void;
export function track(event: "university_opened",    properties: { university_name: string; rank: number }): void;
export function track(event: "shortlist_added",      properties: { university_name: string }): void;
export function track(event: "shortlist_removed",    properties: { university_name: string }): void;
export function track(event: "prepare_page_visited", properties: { university_name: string }): void;
export function track(event: "returned_user",        properties: { sessions_count: number }): void;
export function track(event: "session_ended",        properties: { duration_s: number; drop_off_step: string }): void;

// Implementation — never exported directly; callers use the typed overloads above.
export function track(event: EventName, properties?: Record<string, unknown>): void {
  try {
    ensureInitialized();
    const sessionId = sessionStorage.getItem(SS_SESSION_ID) ?? "";

    // Update funnel drop-off pointer before emitting
    if (event !== "session_ended") {
      try { sessionStorage.setItem(SS_LAST_STEP, event); } catch { /* ignore */ }
    }

    _adapter.track(event, {
      ...properties,
      timestamp:  new Date().toISOString(),
      session_id: sessionId,
    });
  } catch { /* analytics must NEVER crash the app */ }
}

/* ─── Public API — flushToBackend ───────────────────────────────────────────── */

/**
 * Flush the localStorage analytics buffer to the backend ingest endpoint.
 *
 * Call this once when the user lands on the dashboard (after login).
 * Clears the buffer only on success so events survive transient network failures.
 * Entirely silent — never throws, never logs in production.
 */
export async function flushToBackend(): Promise<void> {
  if (typeof window === "undefined") return;
  try {
    const raw = localStorage.getItem(BUFFER_KEY);
    if (!raw) return;
    const events: unknown[] = JSON.parse(raw);
    if (!Array.isArray(events) || events.length === 0) return;

    const baseUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
    const res = await fetch(`${baseUrl}/analytics/ingest`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ events }),
    });

    if (res.ok) {
      // Clear only on confirmed receipt
      localStorage.removeItem(BUFFER_KEY);
    }
  } catch { /* analytics flush must never crash the app */ }
}

/* ─── Public API — usePageTime ──────────────────────────────────────────────── */

/**
 * React hook that tracks time spent on a page or flow step.
 *
 * @example
 * const { getElapsed, reset } = usePageTime();
 * // Later, when something completes:
 * track('profile_completed', { time_spent_s: getElapsed() });
 * // To restart the timer (e.g. for each assessment battery):
 * reset();
 */
export function usePageTime() {
  const startRef = useRef<number>(Date.now());
  return {
    getElapsed: () => Math.round((Date.now() - startRef.current) / 1000),
    reset:      () => { startRef.current = Date.now(); },
  };
}
