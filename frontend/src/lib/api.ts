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

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token =
    typeof window !== "undefined" ? localStorage.getItem("kdde_token") : null;

  // 15-second timeout — prevents indefinite hangs on slow networks
  const controller = new AbortController();
  const timeoutId  = setTimeout(() => controller.abort(), 15_000);

  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...options.headers,
      },
    });
  } catch (err) {
    clearTimeout(timeoutId);
    if (err instanceof Error && err.name === "AbortError") {
      throw new Error("İstek zaman aşımına uğradı. Bağlantını kontrol et.");
    }
    throw err;
  }
  clearTimeout(timeoutId);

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
    const error = await res.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(error.detail ?? `HTTP ${res.status}`);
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

  verifyConsent: (token: string, parentEmail: string, parentPhone: string) =>
    request<TokenResponse>("/auth/consent/verify", {
      method: "POST",
      body: JSON.stringify({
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
    request<PrepareResponse>(`/match/prepare/${encodeURIComponent(programSlug)}`),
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
