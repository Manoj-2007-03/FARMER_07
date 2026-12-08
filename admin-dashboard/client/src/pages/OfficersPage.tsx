import { useEffect, useState } from "react";
import { Edit2, Phone, Plus, Power, Search, Users } from "lucide-react";
import { apiFetch } from "../api/client";
import { OfficerModal } from "../components/OfficerModal";
import { useAuth } from "../context/AuthContext";
import { Officer } from "../types";

const AVAIL_BADGE: Record<string, { pill: string; dot: string }> = {
  Available: { pill: "bg-emerald-50 text-emerald-700 border-emerald-200/80", dot: "bg-emerald-500" },
  Busy: { pill: "bg-amber-50 text-amber-800 border-amber-200/80", dot: "bg-amber-500" },
  Unavailable: { pill: "bg-rose-50 text-rose-700 border-rose-200/80", dot: "bg-rose-500" },
  "On Leave": { pill: "bg-slate-100 text-slate-600 border-slate-200", dot: "bg-slate-400" },
};

export function OfficersPage() {
  const { user } = useAuth();
  const [officers, setOfficers] = useState<Officer[]>([]);
  const [search, setSearch] = useState("");
  const [availFilter, setAvailFilter] = useState("All");
  const [editing, setEditing] = useState<Officer | null>(null);
  const [creating, setCreating] = useState(false);

  const canManage = user?.role === "state_admin" || user?.role === "district_admin";

  async function load() {
    const res = await apiFetch<{ items: Officer[] }>("/api/officers");
    setOfficers(res.items);
  }

  useEffect(() => {
    load().catch(console.error);
  }, []);

  async function toggleActive(o: Officer) {
    await apiFetch(`/api/officers/${o._id}`, {
      method: "PATCH",
      body: JSON.stringify({ active: !o.active }),
    });
    load();
  }

  const filtered = officers.filter((o) => {
    const q = search.toLowerCase();
    const matchText = !q || o.name.toLowerCase().includes(q) || o.district.toLowerCase().includes(q) || o.employeeId.toLowerCase().includes(q);
    const matchAvail = availFilter === "All" || o.availability === availFilter;
    return matchText && matchAvail;
  });

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-xl border border-slate-200/90 p-4 flex flex-wrap items-center justify-between gap-3 shadow-sm">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-[#14532D]/10 text-[#14532D] flex items-center justify-center">
            <Users className="w-4 h-4" />
          </div>
          <div>
            <div className="font-display text-sm font-semibold text-[#0F172A]">Agriculture Officers ({filtered.length})</div>
            <div className="text-[11px] text-[#64748B]">Jurisdiction, live availability & resolution workload</div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-[#94A3B8] absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search officer, ID, district..."
              className="pl-8 pr-3 py-1.5 border border-slate-200 rounded-lg bg-[#F8FAFC] focus:bg-white focus:outline-none focus:border-[#15803D]"
            />
          </div>
          <select value={availFilter} onChange={(e) => setAvailFilter(e.target.value)} className="px-2.5 py-1.5 border border-slate-200 rounded-lg bg-[#F8FAFC]">
            <option value="All">All Status</option>
            <option value="Available">Available</option>
            <option value="Busy">Busy</option>
            <option value="Unavailable">Unavailable</option>
            <option value="On Leave">On Leave</option>
          </select>
          {canManage && (
            <button
              onClick={() => setCreating(true)}
              className="px-3.5 py-1.5 rounded-lg bg-[#14532D] text-white font-medium hover:bg-[#15803D] inline-flex items-center gap-1.5 shadow-sm"
            >
              <Plus className="w-4 h-4" /> Add Officer
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {filtered.map((o) => {
          const av = AVAIL_BADGE[o.availability] || AVAIL_BADGE.Available;
          const total = o.assignedCount || 0;
          const resRate = total > 0 ? Math.round(((o.resolvedCount || 0) / total) * 100) : 0;
          return (
            <div key={o._id} className={`bg-white rounded-xl border border-slate-200/90 p-5 shadow-sm hover:shadow-md transition-all space-y-3.5 ${!o.active ? "opacity-60" : ""}`}>
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-[#14532D]/10 text-[#14532D] font-display font-bold text-xs flex items-center justify-center shrink-0">
                    {o.name.split(" ").filter((w) => w.length > 1).slice(0, 2).map((w) => w[0]).join("")}
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold text-[#0F172A]">{o.name}</h3>
                    <div className="text-[11px] text-[#64748B]">{o.employeeId} • {o.designation}</div>
                  </div>
                </div>
                <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-medium border ${av.pill}`}>
                  <span className={`w-1.5 h-1.5 rounded-full ${av.dot}`} />
                  {o.availability}
                </span>
              </div>

              <div className="text-xs text-[#64748B] space-y-1">
                <div><strong className="text-[#0F172A]">District:</strong> {o.district}</div>
                <div className="truncate"><strong className="text-[#0F172A]">Department:</strong> {o.department}</div>
                <div className="truncate"><strong className="text-[#0F172A]">Villages:</strong> {o.assignedVillages?.join(", ") || "District-wide"}</div>
                <div className="flex items-center gap-1.5 tabular-nums"><Phone className="w-3.5 h-3.5 text-[#94A3B8]" /> {o.phone}</div>
              </div>

              <div className="space-y-1.5 pt-2 border-t border-slate-100">
                <div className="flex justify-between text-[11px] text-[#64748B]">
                  <span>Resolution Performance</span>
                  <span className="font-semibold text-[#0F172A] tabular-nums">{resRate}%</span>
                </div>
                <div className="h-1.5 w-full rounded-full bg-[#F1F5F9] overflow-hidden">
                  <div className="h-full bg-[#15803D] rounded-full" style={{ width: `${resRate}%` }} />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="p-2 rounded-lg bg-[#F8FAFC]">
                  <div className="text-sm font-bold text-[#0F172A] tabular-nums">{o.assignedCount || 0}</div>
                  <div className="text-[11px] text-[#64748B]">Assigned</div>
                </div>
                <div className="p-2 rounded-lg bg-emerald-50/70">
                  <div className="text-sm font-bold text-emerald-700 tabular-nums">{o.resolvedCount || 0}</div>
                  <div className="text-[11px] text-emerald-700">Resolved</div>
                </div>
                <div className="p-2 rounded-lg bg-amber-50/70">
                  <div className="text-sm font-bold text-amber-800 tabular-nums">{o.pendingCount || 0}</div>
                  <div className="text-[11px] text-amber-800">Pending</div>
                </div>
              </div>

              {canManage && (
                <div className="flex justify-end gap-2 pt-1">
                  <button
                    onClick={() => setEditing(o)}
                    className="px-2.5 py-1.5 rounded-lg border border-slate-200 text-xs font-medium text-[#0F172A] hover:bg-[#F8FAFC] inline-flex items-center gap-1"
                  >
                    <Edit2 className="w-3.5 h-3.5 text-[#64748B]" /> Edit
                  </button>
                  <button
                    onClick={() => toggleActive(o)}
                    className="px-2.5 py-1.5 rounded-lg border border-slate-200 text-xs font-medium text-[#0F172A] hover:bg-[#F8FAFC] inline-flex items-center gap-1"
                  >
                    <Power className="w-3.5 h-3.5 text-[#64748B]" /> {o.active ? "Deactivate" : "Activate"}
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {(creating || editing) && (
        <OfficerModal
          officer={editing}
          onClose={() => {
            setCreating(false);
            setEditing(null);
          }}
          onSaved={load}
        />
      )}
    </div>
  );
}
