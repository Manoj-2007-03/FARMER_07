import { useEffect, useState } from "react";
import { Bell, ListChecks, Plus, Save, ShieldCheck, Webhook } from "lucide-react";
import { apiFetch } from "../api/client";
import { useAuth } from "../context/AuthContext";

interface BotItem {
  id: string;
  en: string;
  ta: string;
  enabled: boolean;
}

export function SettingsPage() {
  const { user } = useAuth();
  const [realtimeAlerts, setRealtimeAlerts] = useState(true);
  const [criticalSound, setCriticalSound] = useState(false);
  const [categories, setCategories] = useState<BotItem[]>([]);
  const [features, setFeatures] = useState<BotItem[]>([]);
  const [newCatEn, setNewCatEn] = useState("");
  const [newCatTa, setNewCatTa] = useState("");
  const [savedMsg, setSavedMsg] = useState("");

  useEffect(() => {
    apiFetch<{ categories: BotItem[]; features: BotItem[] }>("/api/bot-config")
      .then((res) => {
        setCategories(res.categories || []);
        setFeatures(res.features || []);
      })
      .catch(console.error);
  }, []);

  async function saveBotConfig(nextCats = categories, nextFeats = features) {
    await apiFetch("/api/bot-config", {
      method: "PUT",
      body: JSON.stringify({ categories: nextCats, features: nextFeats }),
    });
    setSavedMsg("WhatsApp menu configuration saved.");
    setTimeout(() => setSavedMsg(""), 3000);
  }

  function addCategory() {
    if (!newCatEn.trim()) return;
    const item: BotItem = {
      id: `cat_${Date.now()}`,
      en: newCatEn.trim(),
      ta: newCatTa.trim() || newCatEn.trim(),
      enabled: true,
    };
    const next = [...categories, item];
    setCategories(next);
    setNewCatEn("");
    setNewCatTa("");
    saveBotConfig(next, features);
  }

  return (
    <div className="space-y-4 max-w-4xl">
      <div className="bg-white rounded-xl border border-slate-200/90 p-5 shadow-sm space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 font-display text-sm font-semibold text-[#0F172A]">
            <ListChecks className="w-4 h-4 text-[#15803D]" /> WhatsApp Complaint Categories & Feature Menu
          </div>
          {savedMsg && <span className="text-xs font-medium text-emerald-700">{savedMsg}</span>}
        </div>
        <p className="text-xs text-[#64748B]">
          Toggle or add complaint categories and agricultural features served interactively on WhatsApp without changing code.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
          <div className="space-y-2">
            <div className="text-xs font-semibold text-[#0F172A]">Complaint Categories ({categories.length})</div>
            {categories.map((c, idx) => (
              <label key={c.id} className="flex items-center justify-between p-2 rounded-lg bg-[#F8FAFC] border border-slate-200/70 text-xs">
                <span className="truncate pr-2"><strong>{c.en}</strong> <span className="text-[#64748B]">({c.ta})</span></span>
                <input
                  type="checkbox"
                  checked={c.enabled}
                  onChange={(e) => {
                    const next = categories.map((x, i) => (i === idx ? { ...x, enabled: e.target.checked } : x));
                    setCategories(next);
                  }}
                  className="accent-[#14532D]"
                />
              </label>
            ))}
            <div className="flex gap-2 pt-1">
              <input value={newCatEn} onChange={(e) => setNewCatEn(e.target.value)} placeholder="New category (EN)" className="flex-1 px-2.5 py-1.5 text-xs border border-slate-200 rounded-lg" />
              <input value={newCatTa} onChange={(e) => setNewCatTa(e.target.value)} placeholder="Tamil label" className="flex-1 px-2.5 py-1.5 text-xs border border-slate-200 rounded-lg" />
              <button onClick={addCategory} className="px-2.5 py-1.5 rounded-lg bg-[#14532D] text-white text-xs font-medium inline-flex items-center gap-1">
                <Plus className="w-3.5 h-3.5" /> Add
              </button>
            </div>
          </div>

          <div className="space-y-2">
            <div className="text-xs font-semibold text-[#0F172A]">WhatsApp Feature Menu ({features.length})</div>
            {features.map((f, idx) => (
              <label key={f.id} className="flex items-center justify-between p-2 rounded-lg bg-[#F8FAFC] border border-slate-200/70 text-xs">
                <span className="truncate pr-2"><strong>{f.en}</strong> <span className="text-[#64748B]">({f.ta})</span></span>
                <input
                  type="checkbox"
                  checked={f.enabled}
                  onChange={(e) => {
                    const next = features.map((x, i) => (i === idx ? { ...x, enabled: e.target.checked } : x));
                    setFeatures(next);
                  }}
                  className="accent-[#14532D]"
                />
              </label>
            ))}
          </div>
        </div>

        <div className="flex justify-end pt-2">
          <button
            onClick={() => saveBotConfig()}
            className="px-4 py-2 rounded-lg bg-[#14532D] text-white text-xs font-semibold hover:bg-[#15803D] inline-flex items-center gap-1.5"
          >
            <Save className="w-3.5 h-3.5" /> Save Menu Configuration
          </button>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200/90 p-5 shadow-sm space-y-3">
        <div className="flex items-center gap-2 font-display text-sm font-semibold text-[#0F172A]">
          <Webhook className="w-4 h-4 text-[#15803D]" /> WhatsApp Chatbot Integration Endpoint
        </div>
        <div className="p-3 rounded-lg bg-[#F8FAFC] border border-slate-200 font-mono text-xs text-[#0F172A]">
          POST /api/integrations/whatsapp/complaints
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200/90 p-5 shadow-sm space-y-3">
        <div className="flex items-center gap-2 font-display text-sm font-semibold text-[#0F172A]">
          <Bell className="w-4 h-4 text-[#15803D]" /> Notification Preferences
        </div>
        <div className="space-y-2.5 text-xs">
          <label className="flex items-center justify-between p-2.5 rounded-lg bg-[#F8FAFC] border border-slate-200/70 cursor-pointer">
            <span className="font-medium text-[#0F172A]">Real-time Socket.IO toast alerts</span>
            <input type="checkbox" checked={realtimeAlerts} onChange={(e) => setRealtimeAlerts(e.target.checked)} className="accent-[#14532D]" />
          </label>
          <label className="flex items-center justify-between p-2.5 rounded-lg bg-[#F8FAFC] border border-slate-200/70 cursor-pointer">
            <span className="font-medium text-[#0F172A]">Highlight Critical SLA escalation banners</span>
            <input type="checkbox" checked={criticalSound} onChange={(e) => setCriticalSound(e.target.checked)} className="accent-[#14532D]" />
          </label>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200/90 p-5 shadow-sm space-y-2">
        <div className="flex items-center gap-2 font-display text-sm font-semibold text-[#0F172A]">
          <ShieldCheck className="w-4 h-4 text-[#15803D]" /> SLA Escalation Thresholds & Access Control
        </div>
        <ul className="text-xs text-[#64748B] list-disc pl-5 space-y-1">
          <li><strong className="text-[#0F172A]">Critical Priority SLA:</strong> 24 hours</li>
          <li><strong className="text-[#0F172A]">High Priority SLA:</strong> 48 hours</li>
          <li><strong className="text-[#0F172A]">Medium Priority SLA:</strong> 72 hours</li>
          <li><strong className="text-[#0F172A]">Active Role:</strong> {user?.role} ({user?.district} jurisdiction)</li>
        </ul>
      </div>
    </div>
  );
}
