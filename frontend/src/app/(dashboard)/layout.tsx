"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { FeedbackWidget } from "@/components/feedback/FeedbackWidget";
import { EarlyAccessBadge, TrustFooter } from "@/components/trust/TrustLayer";
import { flushToBackend } from "@/lib/analytics";

const NAV = [
  { href: "/profile",    label: "Profilim"  },
  { href: "/assessment", label: "Envanter"  },
  { href: "/results",    label: "Sonuçlar"  },
  { href: "/report",     label: "Raporum"   },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router   = useRouter();

  // Guard: redirect to login if no token
  useEffect(() => {
    const token = typeof window !== "undefined" ? localStorage.getItem("kdde_token") : null;
    if (!token) {
      router.replace("/login");
    } else {
      // Flush buffered analytics events to the backend (fire-and-forget)
      flushToBackend();
    }
  }, [router]);

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <header className="bg-white border-b border-slate-100 sticky top-0 z-10 shadow-[0_1px_3px_0_rgb(0,0,0,0.04)]">
        <div className="max-w-5xl mx-auto flex items-center justify-between px-6 py-3.5">
          <div className="flex items-center gap-2">
            <Link href="/" className="font-bold text-brand-700 text-lg tracking-tight">
              Unioptt
            </Link>
            <EarlyAccessBadge />
          </div>
          <nav className="flex gap-1">
            {NAV.map((n) => {
              const isActive = pathname === n.href || pathname.startsWith(n.href + "/");
              return (
                <Link
                  key={n.href}
                  href={n.href}
                  className={`px-3.5 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-brand-50 text-brand-700"
                      : "text-slate-500 hover:text-slate-800 hover:bg-slate-50"
                  }`}
                >
                  {n.label}
                </Link>
              );
            })}
          </nav>
        </div>
      </header>
      <main className="flex-1 max-w-5xl mx-auto w-full px-6 py-8">
        {children}
      </main>

      {/* Trust footer — privacy + version, every page */}
      <TrustFooter />

      {/* Alpha feedback — fixed bottom-right, above ShortlistDock */}
      <FeedbackWidget />
    </div>
  );
}
