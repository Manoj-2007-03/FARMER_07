import { useState } from "react";
import { Bell, CheckCheck } from "lucide-react";
import { apiFetch } from "../api/client";
import { NotificationItem } from "../types";

interface Props {
  notifications: NotificationItem[];
  onRefresh: () => void;
  onOpenComplaint: (id: string) => void;
}

export function NotificationsPage({ notifications, onRefresh, onOpenComplaint }: Props) {
  const [filterType, setFilterType] = useState("All");

  const filtered = notifications.filter((n) => filterType === "All" || n.type === filterType);

  async function markRead(id: string) {
    await apiFetch(`/api/notifications/${id}/read`, { method: "PATCH" });
    onRefresh();
  }

  async function markAll() {
    await apiFetch("/api/notifications/read-all", { method: "POST" });
    onRefresh();
  }

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <Bell className="w-4 h-4 text-agri-700" /> Notification Center
        </div>
        <div className="flex items-center gap-2 text-xs">
          <select value={filterType} onChange={(e) => setFilterType(e.target.value)} className="px-2.5 py-1.5 border border-slate-200 rounded-lg bg-white">
            <option value="All">All Types</option>
            <option value="new_complaint">New Complaint</option>
            <option value="critical_complaint">Critical Complaint</option>
            <option value="complaint_assigned">Assigned</option>
            <option value="complaint_escalated">Escalated</option>
            <option value="complaint_overdue">Overdue</option>
            <option value="complaint_resolved">Resolved</option>
          </select>
          <button onClick={markAll} className="px-3 py-1.5 rounded-lg bg-agri-700 text-white font-medium hover:bg-agri-800 inline-flex items-center gap-1.5">
            <CheckCheck className="w-4 h-4" /> Mark All Read
          </button>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 divide-y divide-slate-100">
        {filtered.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">No notifications.</div>
        ) : (
          filtered.map((n) => (
            <div key={n._id} className={`p-4 flex items-start justify-between gap-4 ${!n.read ? "bg-agri-50/40" : ""}`}>
              <div>
                <div className="flex items-center gap-2">
                  {!n.read && <span className="w-2 h-2 rounded-full bg-agri-600" />}
                  <span className="text-sm font-semibold text-slate-900">{n.title}</span>
                  <span className="text-[11px] text-slate-400">{new Date(n.createdAt).toLocaleString("en-IN")}</span>
                </div>
                <p className="text-xs text-slate-600 mt-1">{n.message}</p>
              </div>
              <div className="flex items-center gap-2 shrink-0 text-xs">
                {n.complaintId && (
                  <button
                    onClick={() => {
                      markRead(n._id);
                      onOpenComplaint(n.complaintId);
                    }}
                    className="px-2.5 py-1 rounded bg-agri-50 text-agri-700 font-medium hover:bg-agri-100"
                  >
                    Open {n.complaintId}
                  </button>
                )}
                {!n.read && (
                  <button onClick={() => markRead(n._id)} className="px-2.5 py-1 rounded border border-slate-200 text-slate-600 hover:bg-slate-50">
                    Mark Read
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
