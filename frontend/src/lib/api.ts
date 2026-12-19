/**
 * Type-safe API client for the KDDE backend.
 * Uses native fetch with JWT auth via HTTP-only cookie handled server-side,
 * plus an Authorization header for client-side calls.
 */
import type {
  TokenResponse,
  StudentVectorInput,
  MatchResponse,
  AssessmentItem,
  BatteryType,
  PrepareResponse,
} from "./types";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/**
 * An API failure that preserves the server's structured detail.
 *
 * Callers can branch on `payload.code` — e.g. a minor whose parental consent
 * is still pending needs to be routed back into the consent flow, not shown a
 * dead-end error.
 */
export class ApiError extends Error {
  status: number;
  payload?: Record<string, unknown>;

  constructor(message: string, status: number, payload?: Record<string, unknown>) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }
}

/**
 * Cold-start tolerance.
 *
 * The API is hosted on a tier that suspends the service after a period of
 * inactivity. The first request after suspension must wait for the container
 * to boot, which routinely takes 30–60s — far longer than a normal request.
 *
 * A single short timeout therefore guarantees a failure for the first visitor
 * of any quiet period, which is exactly the worst person to fail. Instead:
 *   • normal requests use a short timeout (fast feedback on real problems)
 *   • a request that times out is retried once with a long timeout, on the
 *     assumption that it triggered a cold boot and the server is now waking
 */
const TIMEOUT_NORMAL_MS = 20_000;
const TIMEOUT_COLD_MS   = 75_000;

/** Wakes the API without blocking the UI. Safe to call repeatedly. */
export function warmUpApi(): void {
  if (typeof window === "undefined") return;
  fetch(`${BASE_URL}/health`, { method: "GET" }).catch(() => {});
}

async function fetchWithTimeout(
  url: string,
  options: RequestInit,
  timeoutMs: number
): Promise<Response> {
  const controller = new AbortController();
  const timeoutId  = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } finally {
    clearTimeout(timeoutId);
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token =
    typeof window !== "undefined" ? localStorage.getItem("kdde_token") : null;

  const init: RequestInit = {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  };

  let res: Response;
  try {
    res = await fetchWithTimeout(`${BASE_URL}${path}`, init, TIMEOUT_NORMAL_MS);
  } catch (err) {
    const aborted = err instanceof Error && err.name === "AbortError";
    if (!aborted) throw err;

    // Likely a cold boot — retry once with a long window before giving up.
    try {
      res = await fetchWithTimeout(`${BASE_URL}${path}`, init, TIMEOUT_COLD_MS);
    } catch (retryErr) {
      if (retryErr instanceof Error && retryErr.name === "AbortError") {
        throw new Error(
          "Sunucu yanıt vermedi. Birkaç saniye sonra tekrar dener misin?"
        );
      }
      throw retryErr;
    }
  }

  // 401 → token expired or invalid — clear session and redirect to login
  if (res.status === 401) {
    if (typeof window !== "undefined") {
      localStorage.removeItem("kdde_token");
      localStorage.removeItem("kdde_student_id");
      window.location.href = "/login";
    }
    throw new Error("Oturumun sona erdi. Lütfen tekrar giriş yap.");
  }

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: "Unknown error" }));
    const detail = body?.detail;

    // Some endpoints return a structured detail so the caller can react to the
    // *kind* of failure rather than parse a message. Plain `new Error(object)`
    // would stringify to "[object Object]" and lose it.
    if (detail && typeof detail === "object") {
      throw new ApiError(
        detail.message ?? `HTTP ${res.status}`,
        res.status,
        detail as Record<string, unknown>
      );
    }
    throw new ApiError(detail ?? `HTTP ${res.status}`, res.status);
  }

  return res.json() as Promise<T>;
}

// ─── Auth ─────────────────────────────────────────────────────────────────────

export const authApi = {
  register: (email: string, password: string, birthYear: number) =>
    request<{ status: string; user_id: string; student_profile_id: string; is_minor: boolean; token?: string }>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, birth_year: birthYear }),
    }),

  login: (email: string, password: string) =>
    request<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  /** Issues a consent code and emails it to the parent. Also used to resend. */
  requestConsent: (userId: string, parentEmail: string, parentPhone: string) =>
    request<{ status: string; delivery: string; parent_email?: string }>(
      "/auth/consent/request",
      {
        method: "POST",
        body: JSON.stringify({
          user_id: userId,
          parent_email: parentEmail,
          parent_phone: parentPhone,
        }),
      }
    ),

  verifyConsent: (userId: string, token: string, parentEmail: string, parentPhone: string) =>
    request<TokenResponse>("/auth/consent/verify", {
      method: "POST",
      body: JSON.stringify({
        user_id: userId,
        token,
        parent_email: parentEmail,
        parent_phone: parentPhone,
        consent_given: true,
      }),
    }),
};

// ─── Assessment ───────────────────────────────────────────────────────────────

export const assessmentApi = {
  getQuestions: (battery: BatteryType) =>
    request<AssessmentItem[]>(`/assessment/questions/${battery}`),

  submit: (studentId: string, battery: BatteryType, responses: Record<string, number>) =>
    request<{ student_id: string; battery: string; scores: Record<string, number> }>(
      "/assessment/submit",
      {
        method: "POST",
        body: JSON.stringify({ student_id: studentId, battery, responses }),
      }
    ),
};

// ─── Matching ─────────────────────────────────────────────────────────────────

export const matchApi = {
  run: (student: StudentVectorInput) =>
    request<MatchResponse>("/match/", {
      method: "POST",
      body: JSON.stringify(student),
    }),

  cultureMap: (
    country: string,
    emotional_stability_mpq: number,   // MPQ-40 ES (not OFFPP Big Five)
    social_initiative: number,
    conscientiousness: number,
    cultural_empathy: number
  ) =>
    request<CultureClashReport>("/match/culture-map", {
      method: "POST",
      body: JSON.stringify({
        country,
        emotional_stability_mpq,
        social_initiative,
        conscientiousness,
        cultural_empathy,
      }),
    }),
};

export type CultureClashReport = {
  country: string;
  communication_title: string;
  communication_reality: string;
  communication_risk: string;
  communication_prescription: string;
  persuasion_reality: string;
  persuasion_prescription: string;
  disagreeing_title: string;
  disagreeing_reality: string;
  disagreeing_risk: string;
  disagreeing_prescription: string;
  scheduling_title: string;
  scheduling_reality: string;
  scheduling_prescription: string;
  overall_risk_level: "LOW" | "MEDIUM" | "HIGH";
  overall_risk_tr: string;
};

// ─── Profile ──────────────────────────────────────────────────────────────────

export const reportApi = {
  emailParent: (
    studentId: string,
    parentEmail: string,
    studentName: string,
    topMatches: Array<{
      university_name: string;
      program_name: string;
      net_tuition_usd: number;
      monthly_living_cost_usd: number;
      total_annual_cost_usd: number;
    }>
  ) =>
    request<{ status: string; parent_email: string; note: string }>("/report/email-parent", {
      method: "POST",
      body: JSON.stringify({
        student_id: studentId,
        parent_email: parentEmail,
        student_name: studentName,
        top_matches: topMatches,
      }),
    }),
};

// ─── Preparation Engine ───────────────────────────────────────────────────────

export const prepareApi = {
  /**
   * Fetch the full Prepare page JSON for one shortlisted programme.
   * Endpoint: GET /api/match/prepare/{program_slug}
   * Returns PrepareResponse or throws — caller handles fallback to mock.
   */
  get: (programSlug: string) =>
    request<PrepareResponse>(
      `/match/prepare/${encodeURIComponent(programSlug)}` +
      `?student_id=${encodeURIComponent(
        typeof window !== "undefined"
          ? localStorage.getItem("kdde_student_id") ?? ""
          : ""
      )}`
    ),
};

// ─── Alpha Feedback ───────────────────────────────────────────────────────────

type FeedbackType = "confusing" | "bug" | "suggestion" | "general" | "assessment_insight";

export const feedbackApi = {
  /**
   * Submit a feedback entry. No auth required — must work even if auth is broken.
   * Fire-and-forget usage is fine: .catch(() => {})
   */
  submit: (payload: {
    feedback_type: FeedbackType;
    message?: string;
    current_page?: string;
    browser_info?: string;
    insight_response?: "definitely" | "maybe" | "not_really";
    screenshot_data?: string;
    session_id?: string;
  }) =>
    request<{ id: string; status: string }>("/feedback/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};

// ─── Profile ──────────────────────────────────────────────────────────────────

// ─── Shortlist (server-side source of truth) ─────────────────────────────────

export interface ShortlistItemDTO {
  program_slug:        string;
  university_name:     string;
  program_name:        string;
  country?:            string | null;
  status:              string;
  match_score_at_add?: number | null;
  added_at?:           string | null;
}

export const shortlistApi = {
  list: (studentId: string) =>
    request<ShortlistItemDTO[]>(`/shortlist/${studentId}`),

  upsert: (studentId: string, slug: string, body: ShortlistItemDTO) =>
    request<ShortlistItemDTO>(`/shortlist/${studentId}/${encodeURIComponent(slug)}`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),

  remove: (studentId: string, slug: string) =>
    request<{ status: string }>(`/shortlist/${studentId}/${encodeURIComponent(slug)}`, {
      method: "DELETE",
    }),

  /** One-shot migration of a browser-held list. Server entries win. */
  sync: (studentId: string, items: ShortlistItemDTO[]) =>
    request<ShortlistItemDTO[]>(`/shortlist/${studentId}/sync`, {
      method: "POST",
      body: JSON.stringify(items),
    }),
};

// ─── Programme verification (research agent) ─────────────────────────────────

export type ResearchStatus =
  | "none" | "queued" | "running" | "failed" | "unsupported" | "verified";

export interface ProgrammeVerification {
  status:       ResearchStatus;
  /** When verified: a re-check in progress, if any. */
  recheck?:     "queued" | "running" | null;
  verified_at?: string | null;
  /** Per-status section counts, e.g. { Verified: 4, "Needs Review": 2 }. */
  sections?:    Record<string, number>;
}

export const verificationApi = {
  /** Status per programme slug (at most 20). Public; no student data. */
  status: (slugs: string[]) =>
    request<Record<string, ProgrammeVerification>>(
      `/requirements/status?slugs=${encodeURIComponent(slugs.slice(0, 20).join(","))}`
    ),
};

export const profileApi = {
  get: (studentId: string) =>
    request<StudentVectorInput>(`/profile/${studentId}`),

  getMatchVector: (studentId: string) =>
    request<StudentVectorInput>(`/profile/${studentId}/match-vector`),

  update: (studentId: string, profile: Partial<StudentVectorInput>) =>
    request<StudentVectorInput>(`/profile/${studentId}`, {
      method: "PUT",
      body: JSON.stringify(profile),
    }),
};
