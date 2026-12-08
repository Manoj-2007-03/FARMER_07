import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiFetch, downloadExport } from "../api/client";
import { Officer } from "../types";

export function AnalyticsPage() {
  const [overview, setOverview] = useState<any>(null);
  const [officers, setOfficers] = useState<Officer[]>([]);

  useEffect(() => {
    Promise.all([apiFetch("/api/analytics/overview"), apiFetch<{ items: Officer[] }>("/api/officers")]).then(
      ([o, off]) => {
        setOverview(o);
        setOfficers(off.items);
      }
    );
  }, []);

  if (!overview) return <div className="p-8 text-center text-sm text-slate-500">Loading reports...</div>;

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl border border-slate-200 p-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">Department Performance & Compliance Reports</h2>
          <p className="text-xs text-slate-500">
            Resolution Rate: <strong>{overview.kpis.resolutionRate}%</strong> • Avg Resolution Time:{" "}
            <strong>{overview.kpis.avgResolutionHours} hours</strong> • Overdue: <strong>{overview.kpis.overdueCount}</strong>
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => downloadExport("csv", {})}
            className="px-3.5 py-2 rounded-lg border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50 inline-flex items-center gap-1.5"
          >
            <Download className="w-4 h-4" /> Download CSV
          </button>
          <button
            onClick={() => downloadExport("xlsx", {})}
            className="px-3.5 py-2 rounded-lg bg-agri-700 text-white text-xs font-medium hover:bg-agri-800 inline-flex items-center gap-1.5"
          >
            <Download className="w-4 h-4" /> Download Excel (.xlsx)
          </button>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-900 mb-3">Officer-Wise Workload & Resolution Performance</h3>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={officers}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="assignedCount" name="Total Assigned" fill="#0284c7" radius={[4, 4, 0, 0]} />
              <Bar dataKey="resolvedCount" name="Resolved" fill="#15803d" radius={[4, 4, 0, 0]} />
              <Bar dataKey="pendingCount" name="Pending" fill="#f59e0b" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
