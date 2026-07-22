"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useShortlist } from "@/lib/shortlist";

const NAV = [
  { href: "/results/explore", label: "Keşfet",   sub: "Fırsatları keşfet", step: 1  },
  { href: "/results/choose",  label: "Seç",       sub: "Shortlist & karar", step: 2  },
  { href: "/results/prepare", label: "Hazırlan",  sub: "Aksiyon planı",     step: 3  },
];

export function WorkspaceNav() {
  const pathname = usePathname();
  const { count } = useShortlist();

  return (
    <nav className="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden">
      <div className="grid grid-cols-3 divide-x divide-slate-100">
        {NAV.map((item) => {
          const isActive  = pathname.startsWith(item.href);
          const isChoose  = item.step === 2;

          return (
            <Link
              key={item.href}
              href={item.href}
              className={`relative flex flex-col items-center justify-center py-3.5 px-2 text-center transition-colors ${
                isActive
                  ? "bg-brand-50 text-brand-700"
                  : "text-slate-500 hover:bg-slate-50 hover:text-slate-700"
              }`}
            >
              {/* Step number — tiny, top-left */}
              <span className={`absolute top-2 left-3 text-[9px] font-black tabular-nums ${
                isActive ? "text-brand-400" : "text-slate-300"
              }`}>
                {item.step}
              </span>

              <div className="flex items-center gap-1.5">
                <span className={`text-sm font-bold ${isActive ? "text-brand-700" : "text-slate-600"}`}>
                  {item.label}
                </span>
                {isChoose && count > 0 && (
                  <span className="inline-flex items-center justify-center w-4 h-4 text-[9px] font-black rounded-full bg-brand-600 text-white leading-none">
                    {count}
                  </span>
                )}
              </div>

              <span className={`text-[10px] mt-0.5 ${isActive ? "text-brand-500" : "text-slate-400"}`}>
                {item.sub}
              </span>

              {/* Active underline */}
              {isActive && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-brand-600" />
              )}
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
