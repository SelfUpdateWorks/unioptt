import { redirect } from "next/navigation";

/**
 * /results → /results/explore
 * All content is now in the Explore workspace.
 */
export default function ResultsRoot() {
  redirect("/results/explore");
}
