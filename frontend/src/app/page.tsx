"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { brand } from "@/lib/brand";
import { track } from "@/lib/analytics";
import { warmUpApi } from "@/lib/api";

// ─── Translations ─────────────────────────────────────────────────────────────

const T = {
  en: {
    signIn: "Sign In",
    startJourney: "Start Your Journey",
    badge: "AI-Powered University Matching",
    tagline: brand.tagline,
    heroParagraph:
      "Unioptt matches you to international degree programmes that fit your personality, academic profile, and budget — with full explanations, no commission, no guesswork.",
    ctaPrimary: "Start Your Journey →",
    ctaSecondary: "Explore Universities",
    heroTrust: "Free to use · No commission · Results in under 5 minutes",
    missionLabel: "Our Mission",
    missionHeading: "Education that fits who you actually are.",
    missionBody: brand.mission,
    howLabel: "How We Help",
    howHeading: "Three steps to your right fit.",
    howCards: [
      {
        icon: "🔍",
        title: "Discover Yourself",
        desc: "Complete our psychometric battery — personality, interests, and cultural adaptability. Takes 15–20 minutes. Produces a profile no form-filling can replicate.",
      },
      {
        icon: "🌍",
        title: "Explore Your Possibilities",
        desc: "Our matching engine scores hundreds of programmes across Europe, the US, and beyond against your unique profile — ranked by fit, not fee.",
      },
      {
        icon: "✅",
        title: "Prepare with Confidence",
        desc: "Every match comes with a personalised action plan — language requirements, deadlines, scholarships, and a step-by-step preparation timeline.",
      },
    ],
    whyLabel: `Why ${brand.name}?`,
    whyHeading: "Built for clarity, not confusion.",
    whyValues: brand.values,
    ctaHeading: "Ready to find your place in the world?",
    ctaBody: brand.promise,
    ctaButton: "Start Your Journey — It's Free →",
    footer: `© ${new Date().getFullYear()} ${brand.name}. GDPR & KVKK compliant. All rights reserved.`,
  },
  tr: {
    signIn: "Giriş Yap",
    startJourney: "Keşfetmeye Başla",

    // ── Hero ──────────────────────────────────────────────────────────────────
    // Küçük üst etiket: teknik değil, yön gösterici
    badge: "Uluslararası Eğitimde Yeni Bir Yaklaşım",

    // H1: kısa, akılda kalıcı, doğal Türkçe
    tagline: "Gelişebileceğin yeri keşfet.",

    // Alt paragraph: "eşleştirme" ve "yapay zeka" yok; insan merkezli, samimi
    heroParagraph:
      "İyi bir eğitim kararı, yalnızca en tanınmış isme bakarak verilmez. " +
      "Nerede gelişebileceğini, hangi ortamda potansiyelini en iyi ortaya koyabileceğini " +
      "ve hangi fırsatların seni beklediğini görmek gerekir. " +
      "Unioptt bunun için burada — komisyonsuz, şeffaf, seninle birlikte.",

    ctaPrimary:   "Keşfetmeye Başla →",
    ctaSecondary: "Hesabıma Gir",
    heroTrust:    "Ücretsiz · Komisyonsuz · İlk sonuçlar 5 dakikada",

    // ── Mission ───────────────────────────────────────────────────────────────
    missionLabel: "Neden Buradayız",

    // "Gerçekten sen olan eğitim" gibi ifadelerden kaçın; doğal, felsefik bir cümle
    missionHeading: "Her potansiyele uygun bir gelecek vardır.",

    missionBody:
      "Çoğu insan, yurt dışında eğitim almayı düşündüğünde yalnızca tanınan isimlere yönelir. " +
      "Oysa en doğru tercih, en çok duyulan isim değil; senin hedeflerine, güçlü yönlerine " +
      "ve hayat planına en uygun olandır. " +
      "Unioptt, henüz fark etmediğin fırsatları gün yüzüne çıkarır. " +
      "Karar her zaman senin; biz yalnızca yolu aydınlatıyoruz.",

    // ── Nasıl çalışır ─────────────────────────────────────────────────────────
    howLabel:   "Nasıl Çalışır",
    howHeading: "Yolunu bulmak düşündüğünden daha kolay.",

    howCards: [
      {
        icon: "🔍",
        // "Kendini Keşfet" zaten uses "keşfet"; but "Kendini Tanı" is more honest
        title: "Kendini Tanı",
        desc:
          "Nereye uygun olduğunu anlamak için önce kendini iyi tanıman gerekir. " +
          "İlgi alanlarını, güçlü yönlerini ve yurt dışında ne kadar rahat edeceğini " +
          "keşfeden kısa bir değerlendirme yapıyoruz. " +
          "Yaklaşık 20 dakika. Gerçekten seni yansıtan bir tablo ortaya çıkıyor.",
      },
      {
        icon: "🌍",
        title: "Fırsatları Keşfet",
        desc:
          "Avrupa, ABD ve dünyanın dört bir yanındaki yüzlerce programa bakıyoruz. " +
          "Sana en uygun olanları öne çıkarıyoruz — " +
          "prestij sıralamasına değil, senin profiline göre.",
      },
      {
        icon: "✅",
        title: "Güvenle İlerle",
        desc:
          "İlgini çeken her program için ne gerektiğini net biçimde görürsün. " +
          "Dil koşulları, başvuru tarihleri, burs imkânları — " +
          "adım adım, kafanda soru işareti kalmayacak şekilde.",
      },
    ],

    // ── Neden Unioptt ─────────────────────────────────────────────────────────
    whyLabel: `Neden ${brand.name}?`,

    // "inşa edildi" gibi passive çeviri ifadelerinden kaçın; aktif, sahici bir söz ver
    whyHeading: "Kararın senindir. Biz yalnızca yolu aydınlatıyoruz.",

    whyValues: [
      // 1 — Keşif: hiç düşünülmemiş fırsatlar
      "Adını hiç duymadığın bir üniversite seni bekliyor olabilir.",
      // 2 — Şeffaflık: yapay zeka kelimesini kullanmadan XAI'yi anlat
      "Her önerinin arkasında açık bir gerekçe var; neyi neden seçtiğini bilirsin.",
      // 3 — Uyum: "eşleştirme" yok, "sana uygun" var
      "Yüzlerce programa bakıyoruz; sana gerçekten uygun olanı birlikte buluyoruz.",
      // 4 — Gelişim: duygusal, umut verici kapanış
      "Nerede gelişeceğini bilerek ilerlemek, her şeyi değiştirir.",
    ],

    // ── Final CTA ─────────────────────────────────────────────────────────────
    // "Dünyadaki yerini bulmaya hazır mısın?" çok literal; daha sıcak bir kapanış
    ctaHeading: "Sana uygun bir gelecek, düşündüğünden daha yakın.",
    ctaBody:    "Binlerce ihtimal var. Sana uygun olanı birlikte keşfedelim.",
    ctaButton:  "Keşfetmeye Başla — Ücretsiz →",

    footer: `© ${new Date().getFullYear()} ${brand.name}. GDPR & KVKK uyumlu. Tüm hakları saklıdır.`,
  },
} as const;

type Lang = keyof typeof T;

const CARD_COLORS = [
  "bg-brand-50 text-brand-700 ring-brand-100",
  "bg-indigo-50 text-indigo-700 ring-indigo-100",
  "bg-teal-50 text-teal-700 ring-teal-100",
] as const;

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function LandingPage() {
  const [lang, setLang] = useState<Lang>("tr");
  const t = T[lang];

  useEffect(() => {
    track("landing_viewed");
    // Wake the API while the visitor reads the page, so the first real
    // request (register/login) does not pay the cold-boot cost.
    warmUpApi();
  }, []);

  return (
    <main className="min-h-screen flex flex-col">

      {/* ── Gradient header ─────────────────────────────────────────────────── */}
      <div className="bg-gradient-to-br from-brand-900 via-brand-700 to-indigo-500 flex flex-col">

        {/* Nav */}
        <nav className="flex items-center justify-between px-8 py-5">
          <span className="text-white font-bold text-xl tracking-tight">
            {brand.name}
          </span>
          <div className="flex items-center gap-3">
            {/* Language toggle */}
            <div className="flex rounded-lg overflow-hidden border border-white/20 text-xs font-semibold">
              {(["tr", "en"] as Lang[]).map((l) => (
                <button
                  key={l}
                  onClick={() => setLang(l)}
                  className={`px-3 py-1.5 transition-colors ${
                    lang === l
                      ? "bg-white text-brand-700"
                      : "text-white/70 hover:text-white hover:bg-white/10"
                  }`}
                >
                  {l.toUpperCase()}
                </button>
              ))}
            </div>
            <Link
              href="/login"
              className="text-sm text-white/80 hover:text-white font-medium transition-colors px-4 py-2"
            >
              {t.signIn}
            </Link>
            <Link
              href="/register"
              className="text-sm bg-white text-brand-700 hover:bg-slate-100 font-semibold px-5 py-2 rounded-xl transition-colors"
            >
              {t.startJourney}
            </Link>
          </div>
        </nav>

        {/* Hero */}
        <section className="flex flex-col items-center justify-center text-center px-6 py-28">
          <div className="max-w-3xl">
            <span className="inline-block mb-5 px-4 py-1.5 rounded-full bg-white/10 text-white/75 text-xs font-semibold uppercase tracking-widest">
              {t.badge}
            </span>
            <h1 className="text-5xl sm:text-6xl font-bold text-white leading-[1.1] mb-6 tracking-tight">
              {t.tagline}
            </h1>
            <p className="text-lg sm:text-xl text-white/65 mb-10 max-w-2xl mx-auto leading-relaxed">
              {t.heroParagraph}
            </p>
            <div className="flex flex-col sm:flex-row gap-3 justify-center mb-10">
              <Link
                href="/register"
                className="inline-flex items-center justify-center bg-white text-brand-700 hover:bg-slate-100 font-semibold text-base px-8 py-3.5 rounded-xl transition-colors shadow-lg"
              >
                {t.ctaPrimary}
              </Link>
              <Link
                href="/login"
                className="inline-flex items-center justify-center text-base px-8 py-3.5 rounded-xl font-medium text-white border border-white/25 bg-white/10 hover:bg-white/20 transition-colors"
              >
                {t.ctaSecondary}
              </Link>
            </div>
            <p className="text-xs text-white/40 tracking-wide">{t.heroTrust}</p>
          </div>
        </section>
      </div>

      {/* ── Mission ─────────────────────────────────────────────────────────── */}
      <section className="bg-white py-24 px-6 border-b border-slate-100">
        <div className="max-w-3xl mx-auto text-center">
          <span className="inline-block mb-4 text-xs font-semibold uppercase tracking-widest text-brand-600">
            {t.missionLabel}
          </span>
          <h2 className="text-3xl sm:text-4xl font-bold text-slate-900 leading-tight mb-6">
            {t.missionHeading}
          </h2>
          <p className="text-lg text-slate-500 leading-relaxed">{t.missionBody}</p>
        </div>
      </section>

      {/* ── How We Help ─────────────────────────────────────────────────────── */}
      <section id="how-it-works" className="bg-slate-50 py-24 px-6">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-16">
            <span className="inline-block mb-4 text-xs font-semibold uppercase tracking-widest text-brand-600">
              {t.howLabel}
            </span>
            <h2 className="text-3xl sm:text-4xl font-bold text-slate-900">
              {t.howHeading}
            </h2>
          </div>
          <div className="grid sm:grid-cols-3 gap-8">
            {t.howCards.map((card, i) => (
              <div
                key={i}
                className="bg-white rounded-2xl p-8 shadow-sm ring-1 ring-slate-100 flex flex-col gap-4"
              >
                <span
                  className={`inline-flex items-center justify-center w-12 h-12 text-2xl rounded-2xl ring-1 ${CARD_COLORS[i]}`}
                >
                  {card.icon}
                </span>
                <h3 className="font-bold text-lg text-slate-900">{card.title}</h3>
                <p className="text-sm text-slate-500 leading-relaxed">{card.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Why Unioptt ─────────────────────────────────────────────────────── */}
      <section className="bg-white py-24 px-6">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-16">
            <span className="inline-block mb-4 text-xs font-semibold uppercase tracking-widest text-brand-600">
              {t.whyLabel}
            </span>
            <h2 className="text-3xl sm:text-4xl font-bold text-slate-900">
              {t.whyHeading}
            </h2>
          </div>
          <div className="grid sm:grid-cols-2 gap-6">
            {t.whyValues.map((value, i) => (
              <div
                key={i}
                className="flex items-start gap-4 p-6 rounded-2xl ring-1 ring-slate-100 hover:ring-brand-200 transition-all"
              >
                <span className="flex-shrink-0 w-8 h-8 flex items-center justify-center rounded-full bg-brand-50 text-brand-600 font-bold text-sm">
                  {i + 1}
                </span>
                <p className="text-slate-700 font-medium leading-relaxed">{value}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Final CTA ───────────────────────────────────────────────────────── */}
      <section className="bg-gradient-to-br from-brand-900 via-brand-800 to-indigo-700 py-24 px-6 text-center">
        <div className="max-w-2xl mx-auto">
          <h2 className="text-3xl sm:text-4xl font-bold text-white mb-4">
            {t.ctaHeading}
          </h2>
          <p className="text-white/60 text-lg mb-10">{t.ctaBody}</p>
          <Link
            href="/register"
            className="inline-flex items-center justify-center bg-white text-brand-700 hover:bg-slate-100 font-semibold text-base px-10 py-4 rounded-xl transition-colors shadow-xl"
          >
            {t.ctaButton}
          </Link>
        </div>
      </section>

      {/* ── Footer ──────────────────────────────────────────────────────────── */}
      <footer className="bg-slate-900 text-slate-500 text-xs text-center py-6">
        {t.footer}
      </footer>

    </main>
  );
}
