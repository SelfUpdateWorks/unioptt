"use client";
/**
 * results-context.tsx
 * Owns the one data fetch (profile vector + match results) for all workspace routes.
 * Caches the match result in localStorage for 30 minutes to avoid re-fetching on
 * in-session navigation between Explore / Choose / Prepare.
 */
import {
  createContext, useContext, useState, useEffect, useCallback, useRef,
  type ReactNode,
} from "react";
import { profileApi, matchApi } from "./api";
import type { MatchResponse, StudentVectorInput } from "./types";

const CACHE_KEY_RESULTS   = "kdde_match_results";
const CACHE_KEY_TIMESTAMP = "kdde_match_ts";
const CACHE_TTL_MS        = 30 * 60 * 1000; // 30 minutes

interface ResultsContextValue {
  vector:        StudentVectorInput | null;
  results:       MatchResponse | null;
  loadingVector: boolean;
  loadingMatch:  boolean;
  error:         string;
  profileComplete: boolean;
  runMatch:      () => Promise<void>;
}

const ResultsContext = createContext<ResultsContextValue | null>(null);

export function useResultsContext(): ResultsContextValue {
  const ctx = useContext(ResultsContext);
  if (!ctx) throw new Error("useResultsContext must be used inside <ResultsProvider>");
  return ctx;
}

function readCachedResults(): MatchResponse | null {
  if (typeof window === "undefined") return null;
  try {
    const ts  = Number(localStorage.getItem(CACHE_KEY_TIMESTAMP) ?? "0");
    if (Date.now() - ts > CACHE_TTL_MS) return null;
    const raw = localStorage.getItem(CACHE_KEY_RESULTS);
    return raw ? (JSON.parse(raw) as MatchResponse) : null;
  } catch {
    return null;
  }
}

/** Throw away the cached ranking.
 *
 *  The cache exists so that moving between Keşfet / Seç / Hazırlan does not
 *  re-run matching. It assumed the inputs could not change while the student
 *  was inside the workspace — which was wrong: finishing an inventory changes
 *  the vector, and the cached ranking was then served for up to thirty
 *  minutes afterwards. The student saw a list computed before their answers
 *  existed, under a heading telling them to take the inventory they had just
 *  taken. Anything that writes to the profile or the batteries must call this.
 */
export function invalidateMatchCache(): void {
  if (typeof window === "undefined") return;
  try {
    localStorage.removeItem(CACHE_KEY_RESULTS);
    localStorage.removeItem(CACHE_KEY_TIMESTAMP);
  } catch { /* ignore */ }
}

function writeCachedResults(r: MatchResponse): void {
  if (typeof window === "undefined") return;
  try {
    localStorage.setItem(CACHE_KEY_RESULTS, JSON.stringify(r));
    localStorage.setItem(CACHE_KEY_TIMESTAMP, String(Date.now()));
  } catch { /* quota exceeded — ignore */ }
}

/** The minimum the engine needs before a ranking means anything.
 *
 *  Matches the server-side check in profile.py and match.py — the three must
 *  agree, or the interface offers a button the API will refuse.
 *
 *  GPA is deliberately not required. A student who has not sat their exams yet
 *  still has a curriculum, a budget and a language level, and the engine
 *  scores a missing grade as neutral rather than penalising it. Curriculum
 *  type is required because it drives the diploma recognition rules: without
 *  it there is no eligibility gate at all, every programme passes, and the
 *  result is a ranked list of noise.
 */
function isProfileComplete(v: StudentVectorInput): boolean {
  return Boolean(v.curriculum_type)
    && v.max_annual_budget_usd > 0
    && v.languages.length > 0;
}

export function ResultsProvider({ children }: { children: ReactNode }) {
  const [vector,        setVector]        = useState<StudentVectorInput | null>(null);
  const [results,       setResults]       = useState<MatchResponse | null>(() => readCachedResults());
  const [loadingVector, setLoadingVector] = useState(false);
  const [loadingMatch,  setLoadingMatch]  = useState(false);
  const [error,         setError]         = useState("");

  // Load profile vector once on mount — read studentId inside effect so it's
  // always fresh even if localStorage was written just before this component mounted.
  useEffect(() => {
    const studentId = typeof window !== "undefined"
      ? (localStorage.getItem("kdde_student_id") ?? "")
      : "";
    if (!studentId) return;
    setLoadingVector(true);
    profileApi.getMatchVector(studentId)
      .then(v => setVector(v))
      .catch(e => setError(e instanceof Error ? e.message : "Profil yüklenemedi."))
      .finally(() => setLoadingVector(false));
  }, []);

  const runMatch = useCallback(async () => {
    const studentId = typeof window !== "undefined"
      ? (localStorage.getItem("kdde_student_id") ?? "")
      : "";
    if (!studentId) return;
    setLoadingMatch(true);
    setError("");
    try {
      const freshVector = await profileApi.getMatchVector(studentId);
      setVector(freshVector);
      const res = await matchApi.run(freshVector);
      setResults(res);
      writeCachedResults(res);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Eşleştirme hatası.");
    } finally {
      setLoadingMatch(false);
    }
  }, []);

  const profileComplete = vector ? isProfileComplete(vector) : false;

  // Re-run automatically when the cache was dropped but the student is still
  // entitled to results.
  //
  // Clearing the cache after an inventory (see invalidateMatchCache) fixed a
  // stale ranking but introduced a worse problem: with `results` null, the
  // results page falls back to its pre-match gate, so finishing the inventory
  // appeared to throw the student back to the beginning and lose the academic
  // list they already had. Nothing had been lost — nothing had been re-fetched
  // either, because the only thing that ran matching was a button they had
  // already pressed once.
  //
  // A student whose profile is complete has asked for a ranking; invalidating
  // a cache is our bookkeeping, not a reason to ask them again. The ref makes
  // this fire once per mount, so a genuine failure surfaces as an error rather
  // than a retry loop.
  const autoRan = useRef(false);
  useEffect(() => {
    if (autoRan.current) return;
    if (results || !profileComplete || loadingMatch) return;
    autoRan.current = true;
    void runMatch();
  }, [results, profileComplete, loadingMatch, runMatch]);

  return (
    <ResultsContext.Provider
      value={{
        vector, results, loadingVector, loadingMatch,
        error, profileComplete, runMatch,
      }}
    >
      {children}
    </ResultsContext.Provider>
  );
}
