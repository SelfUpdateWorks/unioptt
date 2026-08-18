"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import { authApi } from "@/lib/api";
import { track } from "@/lib/analytics";

export default function RegisterPage() {
  const [step, setStep] = useState<"form" | "minor_gate" | "otp">("form");
  const [form, setForm] = useState({ email: "", password: "", birthYear: "" });
  const [otp, setOtp] = useState("");
  const [parentContact, setParentContact] = useState({ email: "", phone: "" });
  const [userId, setUserId] = useState("");
  const [studentProfileId, setStudentProfileId] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);

  const currentYear = new Date().getFullYear();

  // Resume an unfinished registration. A minor who left before their parent
  // approved — or who mistyped the parent's address — is sent here from the
  // login page with their user id, so they land straight on the consent step
  // instead of being told their account is pending with no way to act on it.
  useEffect(() => {
    if (typeof window === "undefined") return;
    const resume = new URLSearchParams(window.location.search).get("resume");
    if (resume) {
      setUserId(resume);
      setStep("minor_gate");
    }
  }, []);

  async function handleRegister(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await authApi.register(
        form.email,
        form.password,
        parseInt(form.birthYear)
      );
      setUserId(res.user_id);
      setStudentProfileId(res.student_profile_id);
      if (res.is_minor) {
        setStep("minor_gate");
      } else {
        if (res.token) localStorage.setItem("kdde_token", res.token);
        localStorage.setItem("kdde_student_id", res.student_profile_id);
        track("onboarding_started");
        window.location.href = "/profile";
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Bir hata oluştu.");
    } finally {
      setLoading(false);
    }
  }

  // Issues the code and emails it to the parent. Also used by "resend".
  async function sendConsentCode() {
    setError("");
    setNotice("");
    setLoading(true);
    try {
      await authApi.requestConsent(userId, parentContact.email, parentContact.phone);
      setStep("otp");
      setNotice(`Onay kodu ${parentContact.email} adresine gönderildi.`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Kod gönderilemedi.");
    } finally {
      setLoading(false);
    }
  }

  async function handleConsentVerify(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await authApi.verifyConsent(userId, otp, parentContact.email, parentContact.phone);
      if (res.access_token) localStorage.setItem("kdde_token", res.access_token);
      // Use student_profile_id from consent response if available, fall back to registration value
      const profileId = res.student_profile_id ?? studentProfileId;
      if (profileId) localStorage.setItem("kdde_student_id", profileId);
      track("onboarding_started");
      window.location.href = "/profile";
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Doğrulama hatası.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-brand-900 via-brand-700 to-indigo-500 flex flex-col items-center justify-center p-4">

      {/* Brand wordmark */}
      <Link href="/" className="text-white font-bold text-xl mb-8 hover:opacity-80 transition-opacity">
        Unioptt
      </Link>

      <div className="card w-full max-w-sm shadow-xl">

        {step === "form" && (
          <>
            <h1 className="text-lg font-bold text-slate-900 mb-0.5">Hesap Oluştur</h1>
            <p className="text-sm text-slate-500 mb-6">
              Ücretsiz değerlendirmeni başlatmak için kaydol.
            </p>
            <form onSubmit={handleRegister} className="space-y-4">
              <div>
                <label className="label">E-posta</label>
                <input
                  className="input"
                  type="email"
                  required
                  autoComplete="email"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </div>
              <div>
                <label className="label">Şifre</label>
                <input
                  className="input"
                  type="password"
                  required
                  minLength={8}
                  autoComplete="new-password"
                  placeholder="En az 8 karakter"
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                />
              </div>
              <div>
                <label className="label">Doğum Yılı</label>
                <input
                  className="input"
                  type="number"
                  required
                  min={currentYear - 80}
                  max={currentYear - 10}
                  placeholder="örn. 2007"
                  value={form.birthYear}
                  onChange={(e) => setForm({ ...form, birthYear: e.target.value })}
                />
              </div>

              {error && (
                <div className="px-3 py-2.5 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
                  {error}
                </div>
              )}

              <button type="submit" className="btn-primary w-full" disabled={loading}>
                {loading ? "Kaydediliyor…" : "Kayıt Ol"}
              </button>
            </form>
            <p className="text-xs text-slate-400 mt-5 text-center">
              Zaten hesabın var mı?{" "}
              <Link href="/login" className="text-brand-600 hover:text-brand-700 font-medium">
                Giriş Yap
              </Link>
            </p>
          </>
        )}

        {step === "minor_gate" && (
          <>
            <div className="mb-5 p-3.5 bg-amber-50 border border-amber-200 rounded-xl text-sm text-amber-800">
              <p className="font-semibold mb-1">Veli Onayı Gerekli</p>
              <p className="text-xs leading-relaxed">
                18 yaş altı kullanıcılar için hesap oluşturabilmek amacıyla
                ebeveyn/veli onayı alınması zorunludur (KVKK).
              </p>
            </div>
            <form
              onSubmit={(e) => { e.preventDefault(); sendConsentCode(); }}
              className="space-y-4"
            >
              <div>
                <label className="label">Velinin E-postası</label>
                <input
                  className="input"
                  type="email"
                  required
                  value={parentContact.email}
                  onChange={(e) => setParentContact({ ...parentContact, email: e.target.value })}
                />
                <p className="text-xs text-slate-400 mt-1.5">
                  Onay kodu bu adrese gönderilecek.
                </p>
              </div>
              <div>
                <label className="label">Velinin Telefonu</label>
                <input
                  className="input"
                  type="tel"
                  required
                  placeholder="+90 5XX XXX XX XX"
                  value={parentContact.phone}
                  onChange={(e) => setParentContact({ ...parentContact, phone: e.target.value })}
                />
              </div>

              {error && (
                <div className="px-3 py-2.5 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
                  {error}
                </div>
              )}

              <button type="submit" className="btn-primary w-full" disabled={loading}>
                {loading ? "Gönderiliyor…" : "Doğrulama Kodu Gönder"}
              </button>
            </form>
          </>
        )}

        {step === "otp" && (
          <>
            <h2 className="text-base font-semibold text-slate-900 mb-1">
              Onay Kodunu Girin
            </h2>
            <p className="text-sm text-slate-500 mb-5">
              <span className="font-medium text-slate-700">{parentContact.email}</span>{" "}
              adresine gönderilen 6 haneli kodu giriniz. Kod 24 saat geçerlidir.
            </p>
            <form onSubmit={handleConsentVerify} className="space-y-4">
              <input
                className="input text-center text-xl tracking-widest font-mono"
                type="text"
                required
                maxLength={6}
                pattern="[0-9]{6}"
                placeholder="000000"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
              />
              {notice && (
                <div className="px-3 py-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-sm text-emerald-700">
                  {notice}
                </div>
              )}
              {error && (
                <div className="px-3 py-2.5 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
                  {error}
                </div>
              )}
              <button type="submit" className="btn-primary w-full" disabled={loading}>
                {loading ? "Doğrulanıyor…" : "Onayla ve Devam Et"}
              </button>
            </form>
            <div className="mt-4 pt-3 border-t border-slate-100 flex flex-col gap-2">
              <button
                type="button"
                onClick={sendConsentCode}
                disabled={loading}
                className="text-xs text-slate-500 hover:text-brand-600 transition-colors disabled:opacity-50"
              >
                Kod gelmedi mi? Yeniden gönder
              </button>
              <button
                type="button"
                onClick={() => { setOtp(""); setError(""); setNotice(""); setStep("minor_gate"); }}
                className="text-xs text-slate-500 hover:text-brand-600 transition-colors"
              >
                Veli e-postasını yanlış mı girdin? Değiştir
              </button>
            </div>
          </>
        )}

      </div>

      <Link href="/" className="mt-6 text-xs text-white/50 hover:text-white/80 transition-colors">
        ← Ana sayfaya dön
      </Link>
    </div>
  );
}
