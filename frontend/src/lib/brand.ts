/**
 * brand.ts — Unioptt public brand configuration
 *
 * This is the single source of truth for all user-facing brand copy.
 * Internal project codename: KDDE (used only in code comments and architecture docs).
 *
 * Import this in any component that needs brand name, tagline, or copy.
 */

export const brand = {
  /** Public product name shown in all user-facing interfaces. */
  name: "Unioptt",

  /** Hero tagline — primary value statement. */
  tagline: "Discover where you can thrive.",

  /** Mission statement — shown in Mission section and About contexts. */
  mission:
    "We empower people to discover international education opportunities that match their potential, broaden their perspective, and support the future they want to create.",

  /** Short brand promise — shown in CTAs and supporting copy. */
  promise: "We help people discover where they can thrive.",

  /** Four value propositions — shown in 'Why Unioptt?' section. */
  values: [
    "Find opportunities you may never have considered.",
    "Make confident decisions with explainable AI recommendations.",
    "Compare programmes based on your unique profile.",
    "Build a clearer path toward your future.",
  ],
} as const;

export type Brand = typeof brand;
