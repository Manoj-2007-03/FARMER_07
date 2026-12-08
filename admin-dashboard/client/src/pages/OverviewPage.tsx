import { useEffect, useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  Clock,
  FileText,
  FolderPlus,
  Search,
  TrendingUp,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch } from "../api/client";
import { PriorityBadge, StatusBadge } from "../components/StatusBadge";
import { Complaint, Officer } from "../types";

const DONUT_COLORS = ["#14532D", "#15803D", "#10B981", "#0284C7", "#D97706", "#7C3AED", "#E11D48", "#64748B"];

interface OverviewData {
  kpis: {
    total: number;
    newCount: number;
    pendingCount: number;
    investigatingCount: number;
    resolvedCount: number;
    overdueCount: number;
    avgResolutionHours: number;
    resolutionRate: number;
  };
  charts: {
    trend: { date: string; incoming: number; resolved: number }[];
    byCategory: { name: string; value: number }[];
    byDistrict: { district: string; total: number; resolved: number; pending: number }[];
  };
  recentComplaints: Complaint[];
  alerts: {
    highPriority: Complaint[];
    unassigned: Complaint[];
    overdue: Complaint[];
    unavailableOfficers: Officer[];
  };
}

export function OverviewPage({ onOpenComplaint }: { onOpenComplaint: (id: string) => void }) {
  const [data, setData] = useState<OverviewData | null>(null);
  const [days, setDays] = useState<7 | 30 | 90>(7);

  useEffect(() => {
    apiFetch<OverviewData>(`/api/analytics/overview?days=${days}`).then(setData).catch(console.error);
  }, [days]);

  if (!data) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="bg-white rounded-xl border border-slate-200 p-4 h-28 space-y-3">
              <div className="skeleton h-3 w-24 rounded" />
              <div className="skeleton h-7 w-14 rounded" />
              <div className="skeleton h-3 w-28 rounded" />
            </div>
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 h-80 skeleton" />
          <div className="bg-white rounded-xl border border-slate-200 h-80 skeleton" />
        </div>
      </div>
    );
  }

  const { kpis, charts, recentComplaints, alerts } = data;
  const kpiCards = [
    {
      label: "Total Complaints",
      value: kpis.total,
      delta: "+12%",
      sub: "vs. prior period",
      icon: FileText,
      accent: "border-t-[#14532D]",
      iconTone: "bg-[#14532D]/10 text-[#14532D]",
      badgeTone: "bg-emerald-50 text-emerald-700",
    },
    {
      label: "New Complaints",
      value: kpis.newCount,
      delta: "Triage",
      sub: "Awaiting review",
      icon: FolderPlus,
      accent: "border-t-sky-600",
      iconTone: "bg-sky-50 text-sky-700",
      badgeTone: "bg-sky-50 text-sky-700",
    },
    {
      label: "Pending Complaints",
      value: kpis.pendingCount,
      delta: "Active",
      sub: "In department queue",
      icon: Clock,
      accent: "border-t-amber-500",
      iconTone: "bg-amber-50 text-amber-700",
      badgeTone: "bg-amber-50 text-amber-800",
    },
    {
      label: "Under Investigation",
      value: kpis.investigatingCount,
      delta: "Field",
      sub: "Officer inspection",
      icon: Search,
      accent: "border-t-blue-600",
      iconTone: "bg-blue-50 text-blue-700",
      badgeTone: "bg-blue-50 text-blue-700",
    },
    {
      label: "Resolved Complaints",
      value: kpis.resolvedCount,
      delta: `${kpis.resolutionRate}%`,
      sub: `Avg ${kpis.avgResolutionHours}h resolution`,
      icon: CheckCircle2,
      accent: "border-t-emerald-600",
      iconTone: "bg-emerald-50 text-emerald-700",
      badgeTone: "bg-emerald-50 text-emerald-700",
    },
    {
      label: "Overdue Complaints",
      value: kpis.overdueCount,
      delta: "SLA",
      sub: "Escalation required",
      icon: AlertOctagon,
      accent: "border-t-rose-600",
      iconTone: "bg-rose-50 text-rose-700",
      badgeTone: "bg-rose-50 text-rose-700",
    },
  ];

  return (
    <div className="space-y-6">
      {/* 6 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        {kpiCards.map((c) => {
          const Icon = c.icon;
          return (
            <div
              key={c.label}
              className={`bg-white rounded-xl border border-slate-200/90 border-t-2 ${c.accent} p-4 shadow-sm hover:shadow-md hover:-translate-y-0.5 transition-all duration-150`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-[#64748B] truncate">{c.label}</span>
                <div className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 ${c.iconTone}`}>
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <div className="flex items-baseline justify-between mt-3">
                <span className="font-display text-2xl font-bold text-[#0F172A] tabular-nums">{c.value}</span>
                <span className={`inline-flex items-center gap-0.5 px-2 py-0.5 rounded-full text-[10px] font-semibold tabular-nums ${c.badgeTone}`}>
                  <TrendingUp className="w-2.5 h-2.5" /> {c.delta}
                </span>
              </div>
              <div className="text-[11px] text-[#94A3B8] mt-1.5 truncate">{c.sub}</div>
            </div>
          );
        })}
      </div>

      {/* Trends + Category Donut */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200/90 p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div>
              <h2 className="font-display text-sm font-semibold text-[#0F172A]">Complaint Trends</h2>
              <p className="text-xs text-[#64748B]">Incoming WhatsApp grievances vs. resolved cases</p>
            </div>
            <div className="inline-flex rounded-lg bg-[#F1F5F9] p-0.5 border border-slate-200/70 text-xs">
              {([7, 30, 90] as const).map((d) => (
                <button
                  key={d}
                  onClick={() => setDays(d)}
                  className={`px-2.5 py-1 rounded-md font-medium transition-all ${
                    days === d ? "bg-white text-[#14532D] shadow-sm font-semibold" : "text-[#64748B] hover:text-[#0F172A]"
                  }`}
                >
                  {d}D
                </button>
              ))}
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={charts.trend}>
                <defs>
                  <linearGradient id="inGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0284C7" stopOpacity={0.18} />
                    <stop offset="95%" stopColor="#0284C7" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="resGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#15803D" stopOpacity={0.18} />
                    <stop offset="95%" stopColor="#15803D" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#64748B" }} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748B" }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ borderRadius: 10, borderColor: "#E2E8F0", fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Area type="monotone" dataKey="incoming" name="Incoming" stroke="#0284C7" fill="url(#inGrad)" strokeWidth={2.2} />
                <Area type="monotone" dataKey="resolved" name="Resolved" stroke="#15803D" fill="url(#resGrad)" strokeWidth={2.2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200/90 p-5 shadow-sm flex flex-col">
          <h2 className="font-display text-sm font-semibold text-[#0F172A]">Complaint Categories</h2>
          <p className="text-xs text-[#64748B] mb-2">Distribution across agricultural domains</p>
          <div className="h-64 flex-1">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts.byCategory}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={52}
                  outerRadius={82}
                  paddingAngle={2}
                >
                  {charts.byCategory.map((_entry, i) => (
                    <Cell key={i} fill={DONUT_COLORS[i % DONUT_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ borderRadius: 10, borderColor: "#E2E8F0", fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Horizontal District Bar + Critical Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200/90 p-5 shadow-sm">
          <h2 className="font-display text-sm font-semibold text-[#0F172A]">District-Wise Complaints</h2>
          <p className="text-xs text-[#64748B] mb-4">Resolved vs. pending grievance volume across districts</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.byDistrict} layout="vertical" margin={{ left: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal={false} />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: "#64748B" }} axisLine={false} tickLine={false} />
                <YAxis type="category" dataKey="district" width={88} tick={{ fontSize: 11, fill: "#0F172A" }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ borderRadius: 10, borderColor: "#E2E8F0", fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="pending" name="Pending" fill="#F59E0B" radius={[0, 4, 4, 0]} barSize={14} />
                <Bar dataKey="resolved" name="Resolved" fill="#15803D" radius={[0, 4, 4, 0]} barSize={14} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200/90 p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-display text-sm font-semibold text-[#0F172A]">
              <AlertTriangle className="w-4 h-4 text-rose-600" /> Critical Alerts
            </div>
            <span className="text-[11px] font-medium text-[#64748B] tabular-nums">
              {alerts.overdue.length + alerts.unassigned.length} active
            </span>
          </div>
          <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
            {alerts.overdue.map((c) => (
              <div key={c.complaintId} className="p-3 rounded-xl bg-rose-50/70 border border-rose-200/80 space-y-1.5">
                <div className="flex items-center justify-between text-xs font-semibold text-rose-800">
                  <span>OVERDUE • {c.complaintId}</span>
                  <span>{c.district}</span>
                </div>
                <p className="text-xs text-rose-700 line-clamp-1">{c.description}</p>
                <div className="flex items-center justify-between pt-0.5">
                  <span className="text-[10px] text-rose-600">{new Date(c.submittedAt).toLocaleDateString("en-IN")}</span>
                  <button
                    onClick={() => onOpenComplaint(c.complaintId)}
                    className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-rose-800 hover:underline"
                  >
                    Review <ArrowUpRight className="w-3 h-3" />
                  </button>
                </div>
              </div>
            ))}
            {alerts.unassigned.map((c) => (
              <div key={c.complaintId} className="p-3 rounded-xl bg-amber-50/70 border border-amber-200/80 space-y-1.5">
                <div className="flex items-center justify-between text-xs font-semibold text-amber-900">
                  <span>UNASSIGNED • {c.complaintId}</span>
                  <span>{c.priority}</span>
                </div>
                <p className="text-xs text-amber-800 line-clamp-1">{c.category} — {c.district}</p>
                <div className="flex items-center justify-between pt-0.5">
                  <span className="text-[10px] text-amber-700">{new Date(c.submittedAt).toLocaleDateString("en-IN")}</span>
                  <button
                    onClick={() => onOpenComplaint(c.complaintId)}
                    className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-amber-900 hover:underline"
                  >
                    Assign <ArrowUpRight className="w-3 h-3" />
                  </button>
                </div>
              </div>
            ))}
            {alerts.unavailableOfficers.map((o) => (
              <div key={o._id} className="p-2.5 rounded-xl bg-[#F8FAFC] border border-slate-200 text-xs text-[#64748B]">
                <strong className="text-[#0F172A]">{o.name}</strong> ({o.district}) is <strong>{o.availability}</strong>.
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Complaints */}
      <div className="bg-white rounded-xl border border-slate-200/90 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200/80 flex items-center justify-between">
          <div>
            <h2 className="font-display text-sm font-semibold text-[#0F172A]">Recent Complaints</h2>
            <p className="text-xs text-[#64748B]">Latest {recentComplaints.length} incoming farmer grievances</p>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#F8FAFC] text-[#64748B] uppercase tracking-wider text-[11px] border-b border-slate-200/80">
              <tr>
                <th className="px-4 py-3 font-semibold">Complaint ID</th>
                <th className="px-4 py-3 font-semibold">Farmer</th>
                <th className="px-4 py-3 font-semibold">Category</th>
                <th className="px-4 py-3 font-semibold">District</th>
                <th className="px-4 py-3 font-semibold">Priority</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold">Officer</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {recentComplaints.map((c) => (
                <tr
                  key={c.complaintId}
                  onClick={() => onOpenComplaint(c.complaintId)}
                  className="hover:bg-[#F8FAFC] cursor-pointer transition-colors"
                >
                  <td className="px-4 py-3 font-semibold text-[#14532D] tabular-nums">{c.complaintId}</td>
                  <td className="px-4 py-3 font-medium text-[#0F172A]">{c.farmerName}</td>
                  <td className="px-4 py-3 text-[#64748B]">{c.category}</td>
                  <td className="px-4 py-3 text-[#64748B]">{c.district}</td>
                  <td className="px-4 py-3"><PriorityBadge priority={c.priority} /></td>
                  <td className="px-4 py-3"><StatusBadge status={c.status} /></td>
                  <td className="px-4 py-3 text-[#64748B]">{c.assignedOfficerName}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
