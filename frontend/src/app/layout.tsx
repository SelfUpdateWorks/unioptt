import type { Metadata } from "next";
import "@/styles/globals.css";

export const metadata: Metadata = {
  title: "Unioptt — Discover Where You Can Thrive",
  description:
    "Unioptt uses explainable AI to match you with international university programmes "
    + "that fit your personality, academic profile, and budget — no bias, no commission.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="tr" className="h-full">
      <body className="h-full">{children}</body>
    </html>
  );
}
