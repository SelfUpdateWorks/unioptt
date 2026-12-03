"use client";
/**
 * shortlist.ts
 * Persistent shortlist — max 5 entries, stored in localStorage.
 * Status lifecycle: exploring → evaluating → first-choice
 */
import { useState, useEffect, useCallback } from "react";
import type { ShortlistEntry, ShortlistStatus, ProgramMatchResult } from "./types";
import { toSlug } from "./match-utils";
import { track } from "./analytics";
import { shortlistApi, type ShortlistItemDTO } from "./api";

export { toSlug };

function currentStudentId(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("kdde_student_id");
}

const STORAGE_PREFIX = "kdde_shortlist";
const MAX_ENTRIES    = 5;

/** The storage key for the student who is signed in right now.
 *
 *  This used to be one global key, "kdde_shortlist", shared by every account
 *  that had ever used the browser. Two consequences, both seen in testing:
 *  a new profile opened its Seç page already holding the previous profile's
 *  five universities, and — worse — because hydrateFromServer() pushes any
 *  local entries up via /sync, those universities were then written into the
 *  new student's server record. One person's choices became another's data.
 *
 *  Signed out, the shortlist is per-browser and ephemeral; that is the
 *  anonymous key below, and it is cleared the moment a student signs in.
 */
function storageKey(): string {
  const sid = currentStudentId();
  return sid ? `${STORAGE_PREFIX}:${sid}` : `${STORAGE_PREFIX}:anon`;
}

/**
 * Server sync.
 *
 * localStorage remains the read path so the UI stays instant and keeps working
 * offline, but every mutation is mirrored to the backend. The shortlist is the
 * clearest signal of what a student actually wants — losing it on a device
 * change, as the previous browser-only implementation did, throws away the most
 * informative data the product collects.
 *
 * Mirroring is fire-and-forget: a failed sync must never block or revert a
 * student's action. On mount the server list is treated as authoritative, with
 * any purely local entries pushed up once via /sync.
 */

function toDTO(e: ShortlistEntry): ShortlistItemDTO {
  return {
    program_slug:       e.id,
    university_name:    e.universityName,
    program_name:       e.programmeName,
    country:            e.country,
    status:             e.status,
    match_score_at_add: e.matchScore,
  };
}

function readStorage(): ShortlistEntry[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = localStorage.getItem(storageKey());
    return raw ? (JSON.parse(raw) as ShortlistEntry[]) : [];
  } catch {
    return [];
  }
}

function writeStorage(entries: ShortlistEntry[]): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(storageKey(), JSON.stringify(entries));
}

/**
 * Reconciles the browser copy with the server, once per page load.
 *
 * Shared across every useShortlist() consumer via the module-level promise, so
 * mounting twenty result cards still performs a single round trip. The result
 * is written to localStorage, which each hook instance then re-reads.
 *
 * Failures are silent by design: if the API is unreachable the student keeps
 * working from the local copy.
 */
let hydration: Promise<void> | null = null;

function hydrateFromServer(): Promise<void> {
  if (hydration) return hydration;

  hydration = (async () => {
    const studentId = currentStudentId();
    if (!studentId) return;

    try {
      const local  = readStorage();
      const server = local.length
        ? await shortlistApi.sync(studentId, local.map(toDTO))
        : await shortlistApi.list(studentId);

      // The server is authoritative for membership and status, but stores only
      // decision-relevant columns — display fields are recovered from the local
      // copy where available.
      const merged: ShortlistEntry[] = server.map((s) => {
        const prior = local.find((l) => l.id === s.program_slug);
        return {
          id:                    s.program_slug,
          universityName:        s.university_name,
          programmeName:         s.program_name,
          country:               s.country ?? prior?.country ?? "",
          city:                  prior?.city ?? "",
          matchScore:            s.match_score_at_add ?? prior?.matchScore ?? 0,
          confidenceLabel:       prior?.confidenceLabel ?? "",
          languageOfInstruction: prior?.languageOfInstruction ?? "",
          totalAnnualCostUsd:    prior?.totalAnnualCostUsd ?? 0,
          netTuitionUsd:         prior?.netTuitionUsd ?? 0,
          status:                (s.status as ShortlistStatus) ?? "exploring",
          addedAt:               s.added_at ?? prior?.addedAt ?? new Date().toISOString(),
          lastViewedAt:          prior?.lastViewedAt,
        };
      });

      writeStorage(merged);
    } catch {
      // Offline or API unavailable — the local copy remains in use.
    }
  })();

  return hydration;
}

export function useShortlist() {
  const [entries, setEntries] = useState<ShortlistEntry[]>(readStorage);

  // keep localStorage in sync on every change
  useEffect(() => {
    writeStorage(entries);
  }, [entries]);

  // Hydrate from the server once per page load.
  //
  // useShortlist() is called by every result card as well as the dock, so a
  // per-instance fetch would fire one request per card. The module-level
  // promise below ensures exactly one round trip is made and shared: the
  // first caller performs it, the rest await the same result and then re-read
  // the (now updated) local copy.
  useEffect(() => {
    let cancelled = false;
    hydrateFromServer().then(() => {
      if (!cancelled) setEntries(readStorage());
    });
    return () => { cancelled = true; };
  }, []);

  // Side effects (analytics, server sync) are performed outside the state
  // updater. React invokes updaters twice in development StrictMode, so a
  // network call placed inside one fires twice per user action.
  const addEntry = useCallback((result: ProgramMatchResult) => {
    const id = toSlug(result.university_name, result.program_name);
    if (entries.length >= MAX_ENTRIES) return;
    if (entries.some(e => e.id === id)) return;

    const entry: ShortlistEntry = {
      id,
      universityName:        result.university_name,
      programmeName:         result.program_name,
      country:               result.country,
      city:                  result.city,
      matchScore:            result.match_score,
      confidenceLabel:       result.confidence_label,
      languageOfInstruction: result.language_of_instruction,
      totalAnnualCostUsd:    result.total_annual_cost_usd,
      netTuitionUsd:         result.net_tuition_usd,
      status:                "exploring",
      addedAt:               new Date().toISOString(),
    };

    // Guard again inside the updater against races from rapid clicks.
    setEntries(prev => {
      if (prev.length >= MAX_ENTRIES || prev.some(e => e.id === id)) return prev;
      return [...prev, entry];
    });

    track("shortlist_added", { university_name: result.university_name });
    const sid = currentStudentId();
    if (sid) shortlistApi.upsert(sid, id, toDTO(entry)).catch(() => {});
  }, [entries]);

  const removeEntry = useCallback((id: string) => {
    const entry = entries.find(e => e.id === id);
    setEntries(prev => prev.filter(e => e.id !== id));

    if (entry) track("shortlist_removed", { university_name: entry.universityName });
    const sid = currentStudentId();
    if (sid) shortlistApi.remove(sid, id).catch(() => {});
  }, [entries]);

  const updateStatus = useCallback((id: string, status: ShortlistStatus) => {
    setEntries(prev => prev.map(e => e.id === id ? { ...e, status } : e));

    const entry = entries.find(e => e.id === id);
    const sid   = currentStudentId();
    if (sid && entry) {
      shortlistApi.upsert(sid, id, toDTO({ ...entry, status })).catch(() => {});
    }
  }, [entries]);

  const markViewed = useCallback((id: string) => {
    setEntries(prev =>
      prev.map(e =>
        e.id === id
          ? {
              ...e,
              lastViewedAt: new Date().toISOString(),
              // auto-promote from exploring → evaluating on first deep-dive
              status: e.status === "exploring" ? "evaluating" : e.status,
            }
          : e
      )
    );
  }, []);

  const isInShortlist = useCallback(
    (id: string) => entries.some(e => e.id === id),
    [entries],
  );

  const getEntry = useCallback(
    (id: string) => entries.find(e => e.id === id) ?? null,
    [entries],
  );

  return {
    entries,
    count:         entries.length,
    isFull:        entries.length >= MAX_ENTRIES,
    MAX_ENTRIES,
    addEntry,
    removeEntry,
    updateStatus,
    markViewed,
    isInShortlist,
    getEntry,
  };
}
