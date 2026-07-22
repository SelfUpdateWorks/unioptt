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

export { toSlug };

const STORAGE_KEY  = "kdde_shortlist";
const MAX_ENTRIES  = 5;

function readStorage(): ShortlistEntry[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as ShortlistEntry[]) : [];
  } catch {
    return [];
  }
}

function writeStorage(entries: ShortlistEntry[]): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(STORAGE_KEY, JSON.stringify(entries));
}

export function useShortlist() {
  const [entries, setEntries] = useState<ShortlistEntry[]>(readStorage);

  // keep localStorage in sync on every change
  useEffect(() => {
    writeStorage(entries);
  }, [entries]);

  const addEntry = useCallback((result: ProgramMatchResult) => {
    const id = toSlug(result.university_name, result.program_name);
    setEntries(prev => {
      if (prev.length >= MAX_ENTRIES)                            return prev;
      if (prev.some(e => e.id === id))                          return prev;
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
      track("shortlist_added", { university_name: result.university_name });
      return [...prev, entry];
    });
  }, []);

  const removeEntry = useCallback((id: string) => {
    setEntries(prev => {
      const entry = prev.find(e => e.id === id);
      if (entry) track("shortlist_removed", { university_name: entry.universityName });
      return prev.filter(e => e.id !== id);
    });
  }, []);

  const updateStatus = useCallback((id: string, status: ShortlistStatus) => {
    setEntries(prev =>
      prev.map(e => e.id === id ? { ...e, status } : e)
    );
  }, []);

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
