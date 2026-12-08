import { ComplaintStatus, PriorityLevel } from "../types";

const STATUS_STYLES: Record<ComplaintStatus, { pill: string; dot: string }> = {
  New: { pill: "bg-sky-50 text-sky-700 border-sky-200/80", dot: "bg-sky-500" },
  "Pending Review": { pill: "bg-amber-50 text-amber-800 border-amber-200/80", dot: "bg-amber-500" },
  Assigned: { pill: "bg-indigo-50 text-indigo-700 border-indigo-200/80", dot: "bg-indigo-500" },
  "Under Investigation": { pill: "bg-blue-50 text-blue-700 border-blue-200/80", dot: "bg-blue-600" },
  Resolved: { pill: "bg-emerald-50 text-emerald-700 border-emerald-200/80", dot: "bg-emerald-500" },
  Rejected: { pill: "bg-red-50 text-red-700 border-red-200/80", dot: "bg-red-500" },
  Escalated: { pill: "bg-rose-50 text-rose-700 border-rose-200/80", dot: "bg-rose-600" },
};

const PRIORITY_STYLES: Record<PriorityLevel, string> = {
  Critical: "bg-rose-600 text-white shadow-sm",
  High: "bg-amber-50 text-amber-800 border border-amber-200/80",
  Medium: "bg-slate-100 text-slate-700 border border-slate-200",
  Low: "bg-slate-50 text-slate-500 border border-slate-200/70",
};

export function StatusBadge({ status }: { status: ComplaintStatus }) {
  const s = STATUS_STYLES[status] || STATUS_STYLES.New;
  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-medium border ${s.pill}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${s.dot}`} />
      {status}
    </span>
  );
}

export function PriorityBadge({ priority }: { priority: PriorityLevel }) {
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-semibold tracking-tight ${PRIORITY_STYLES[priority] || PRIORITY_STYLES.Medium}`}>
      {priority}
    </span>
  );
}
