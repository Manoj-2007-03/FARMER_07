import React, { useState } from "react";
import { Lock, Mail, ShieldCheck, Sprout } from "lucide-react";
import { useAuth } from "../context/AuthContext";

const DEMO_ACCOUNTS = [
  { label: "State Admin", email: "state.admin@tnagri.gov.in" },
  { label: "District Admin (Madurai)", email: "madurai.admin@tnagri.gov.in" },
  { label: "Agri Officer (Madurai)", email: "aravind.ao@tnagri.gov.in" },
];

export function LoginPage() {
  const { login } = useAuth();
  const [email, setEmail] = useState("state.admin@tnagri.gov.in");
  const [password, setPassword] = useState("Admin@2026");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(email, password);
    } catch (err: any) {
      setError(err.message || "Authentication failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#F8FAFC] flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-white rounded-2xl border border-slate-200/90 shadow-sm p-8 space-y-6">
        <div className="flex items-center gap-3.5">
          <div className="w-11 h-11 rounded-xl bg-[#14532D] text-white flex items-center justify-center shadow-sm">
            <Sprout className="w-6 h-6 text-emerald-300" />
          </div>
          <div>
            <h1 className="font-display text-lg font-bold text-[#0F172A] tracking-tight">AgriGrievance Portal</h1>
            <p className="text-xs text-[#64748B]">Department of Agriculture • Grievance Administration</p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium">
              {error}
            </div>
          )}
          <div>
            <label className="block text-xs font-semibold text-[#0F172A] mb-1.5">Official Email</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-[#94A3B8] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full pl-9 pr-3 py-2.5 text-sm bg-[#F8FAFC] border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/25 focus:border-[#15803D]"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#0F172A] mb-1.5">Password</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-[#94A3B8] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-9 pr-3 py-2.5 text-sm bg-[#F8FAFC] border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/25 focus:border-[#15803D]"
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={busy}
            className="w-full py-2.5 rounded-xl bg-[#14532D] text-white text-sm font-semibold hover:bg-[#15803D] transition-colors disabled:opacity-60 shadow-sm"
          >
            {busy ? "Authenticating..." : "Sign In to Admin Portal"}
          </button>
        </form>

        <div className="pt-4 border-t border-slate-100">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold text-[#64748B] uppercase tracking-wider mb-2.5">
            <ShieldCheck className="w-3.5 h-3.5 text-[#15803D]" />
            Demo Role Accounts (Password: Admin@2026)
          </div>
          <div className="flex flex-wrap gap-1.5">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                type="button"
                onClick={() => {
                  setEmail(acc.email);
                  setPassword("Admin@2026");
                }}
                className="px-2.5 py-1.5 rounded-lg text-xs bg-[#F1F5F9] hover:bg-emerald-50 hover:text-[#14532D] text-[#0F172A] font-medium transition-colors"
              >
                {acc.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
