"use client";
import { ResultsProvider } from "@/lib/results-context";
import { WorkspaceNav }   from "@/components/results/WorkspaceNav";

/**
 * Results workspace layout.
 * Wraps all /results/* routes with:
 *  - ResultsProvider  — owns the one data fetch (profile vector + match results)
 *  - WorkspaceNav     — Keşfet · Seç · Hazırlan tab bar
 */
export default function ResultsLayout({ children }: { children: React.ReactNode }) {
  return (
    <ResultsProvider>
      <div className="flex flex-col gap-5 w-full">
        <WorkspaceNav />
        {children}
      </div>
    </ResultsProvider>
  );
}
