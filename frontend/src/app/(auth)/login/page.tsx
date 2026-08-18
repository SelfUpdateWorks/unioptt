"use client";
import { useState } from "react";
import Link from "next/link";
import { authApi, ApiError } from "@/lib/api";
import { track, getSessionsCount } from "@/lib/analytics";

export default function LoginPage() {
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await authApi.login(form.email, form.password);
      localStorage.setItem("kdde_token", res.access_token);
      if (res.student_profile_id) {
        localStorage.setItem("kdde_student_id", res.student_profile_id);
      }
      // sessions_count reflects prior visits; always ≥1 after first load
      track("returned_user", { sessions_count: getSessionsCount() });
      window.location.href = "/profile";
    } catch (err: unknown) {
      // A minor whose consent is still pending is not a failed login — the
      // account is valid and simply unfinished. Send them back into the
      // consent step (where the parent email can also be corrected) rather
      // than showing an error they have no way to act on.
      if (err instanceof ApiError && err.payload?.code === "consent_pending") {
        const uid = String(err.payload.user_id ?? "");
        window.location.href = `/register?resume=${encodeURIComponent(uid)}`;
        return;
      }
      setError(err instanceof Error ? err.message : "Giriş başarısız.");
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
        <h1 className="text-lg font-bold text-slate-900 mb-0.5">Giriş Yap</h1>
        <p className="text-sm text-slate-500 mb-6">Hesabına hoş geldin.</p>

        <form onSubmit={handleLogin} className="space-y-4">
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
              autoComplete="current-password"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
            />
          </div>

          {error && (
            <div className="px-3 py-2.5 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
              {error}
            </div>
          )}

          <button type="submit" className="btn-primary w-full" disabled={loading}>
            {loading ? "Giriş yapılıyor…" : "Giriş Yap"}
          </button>
        </form>

        <p className="text-xs text-slate-400 mt-5 text-center">
          Hesabın yok mu?{" "}
          <Link href="/register" className="text-brand-600 hover:text-brand-700 font-medium">
            Ücretsiz Kayıt Ol
          </Link>
        </p>
      </div>

      <Link href="/" className="mt-6 text-xs text-white/50 hover:text-white/80 transition-colors">
        ← Ana sayfaya dön
      </Link>
    </div>
  );
}
