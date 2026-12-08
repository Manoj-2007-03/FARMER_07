import { useEffect, useState } from "react";
import { ArrowUpDown, Download, Eye, Filter, Inbox, RotateCcw } from "lucide-react";
import { apiFetch, downloadExport } from "../api/client";
import { PriorityBadge, StatusBadge } from "../components/StatusBadge";
import { Complaint } from "../types";

interface Props {
  fixedStatus?: string;
  globalSearch: string;
  onOpenComplaint: (id: string) => void;
  refreshTick: number;
  onToast?: (title: string, message?: string) => void;
}

const QUEUE_DESCRIPTIONS: Record<string, string> = {
  New: "Newly submitted WhatsApp farmer grievances awaiting initial department triage and officer assignment.",
  Assigned: "Complaints assigned to field agriculture officers awaiting field inspection startup.",
  "Under Investigation": "Active field inspections with ongoing remarks, evidence review, and action tracking.",
  Resolved: "Completed grievances with verified resolution details and SLA closure timestamps.",
  Rejected: "Closed grievances with mandatory administrative rejection reasons recorded in audit history.",
};

export function ComplaintsPage({ fixedStatus, globalSearch, onOpenComplaint, refreshTick, onToast }: Props) {
  const [items, setItems] = useState<Complaint[]>([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [district, setDistrict] = useState("All");
  const [category, setCategory] = useState("All");
  const [priority, setPriority] = useState("All");
  const [status, setStatus] = useState(fixedStatus || "All");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [sort, setSort] = useState<"desc" | "asc">("desc");
  const [selected, setSelected] = useState<string[]>([]);
  const [bulkStatus, setBulkStatus] = useState("Under Investigation");

  useEffect(() => {
    setStatus(fixedStatus || "All");
    setPage(1);
  }, [fixedStatus]);

  async function load() {
    setLoading(true);
    try {
      const qs = new URLSearchParams({
        page: String(page),
        limit: "10",
        sort,
        search: globalSearch,
        district,
        category,
        priority,
        status: fixedStatus || status,
        fromDate,
        toDate,
      });
      const res = await apiFetch<{ items: Complaint[]; total: number; totalPages: number }>(`/api/complaints?${qs}`);
      setItems(res.items);
      setTotal(res.total);
      setTotalPages(res.totalPages);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load().catch(console.error);
  }, [page, sort, globalSearch, district, category, priority, status, fixedStatus, fromDate, toDate, refreshTick]);

  async function handleBulkApply() {
    if (selected.length === 0) return;
    await apiFetch("/api/complaints/bulk", {
      method: "POST",
      body: JSON.stringify({ complaintIds: selected, action: "status", status: bulkStatus }),
    });
    onToast?.("Bulk Action Applied", `${selected.length} complaint(s) updated to ${bulkStatus}.`);
    setSelected([]);
    load();
  }

  function resetFilters() {
    setDistrict("All");
    setCategory("All");
    setPriority("All");
    if (!fixedStatus) setStatus("All");
    setFromDate("");
    setToDate("");
    setPage(1);
  }

  function toggleOne(id: string) {
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  }

  const hasFilters = district !== "All" || category !== "All" || priority !== "All" || (!fixedStatus && status !== "All") || fromDate || toDate;

  return (
    <div className="space-y-4">
      {fixedStatus && QUEUE_DESCRIPTIONS[fixedStatus] && (
        <div className="bg-white rounded-xl border border-slate-200/90 px-5 py-3.5 flex items-center justify-between gap-4 shadow-sm">
          <div>
            <div className="font-display text-sm font-semibold text-[#0F172A]">{fixedStatus} Queue</div>
            <p className="text-xs text-[#64748B] mt-0.5">{QUEUE_DESCRIPTIONS[fixedStatus]}</p>
          </div>
          <span className="px-3 py-1 rounded-full bg-[#F1F5F9] text-xs font-semibold text-[#0F172A] tabular-nums shrink-0">
            {total} {total === 1 ? "record" : "records"}
          </span>
        </div>
      )}

      {/* Filters Bar */}
      <div className="bg-white rounded-xl border border-slate-200/90 p-4 shadow-sm space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-xs font-semibold text-[#0F172A] uppercase tracking-wider">
            <Filter className="w-4 h-4 text-[#15803D]" /> Filters & Export
            <span className="text-[#64748B] font-normal normal-case tabular-nums">({total} matching)</span>
          </div>
          <div className="flex items-center gap-2">
            {hasFilters && (
              <button
                onClick={resetFilters}
                className="px-2.5 py-1.5 rounded-lg text-xs font-medium text-[#64748B] hover:text-[#0F172A] hover:bg-[#F1F5F9] inline-flex items-center gap-1"
              >
                <RotateCcw className="w-3.5 h-3.5" /> Reset
              </button>
            )}
            <button
              onClick={() => {
                downloadExport("csv", { district, category, priority, status: fixedStatus || status, search: globalSearch });
                onToast?.("Export Started", "Downloading CSV report.");
              }}
              className="px-3 py-1.5 rounded-lg border border-slate-200 text-xs font-medium text-[#0F172A] hover:bg-[#F8FAFC] inline-flex items-center gap-1.5 transition-colors"
            >
              <Download className="w-3.5 h-3.5 text-[#64748B]" /> CSV
            </button>
            <button
              onClick={() => {
                downloadExport("xlsx", { district, category, priority, status: fixedStatus || status, search: globalSearch });
                onToast?.("Export Started", "Downloading Excel (.xlsx) report.");
              }}
              className="px-3 py-1.5 rounded-lg bg-[#14532D] text-white text-xs font-medium hover:bg-[#15803D] inline-flex items-center gap-1.5 transition-colors shadow-sm"
            >
              <Download className="w-3.5 h-3.5" /> Excel
            </button>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-2.5 text-xs">
          <select value={district} onChange={(e) => { setDistrict(e.target.value); setPage(1); }} className="px-2.5 py-2 border border-slate-200 rounded-lg bg-[#F8FAFC] focus:bg-white focus:outline-none focus:border-[#15803D]">
            {["All", "Tiruvallur", "Madurai", "Thanjavur", "Coimbatore", "Salem", "Erode", "Tenkasi"].map((d) => (
              <option key={d} value={d}>District: {d}</option>
            ))}
          </select>

          <select value={category} onChange={(e) => { setCategory(e.target.value); setPage(1); }} className="px-2.5 py-2 border border-slate-200 rounded-lg bg-[#F8FAFC] focus:bg-white focus:outline-none focus:border-[#15803D]">
            {["All", "Irrigation", "Crop Disease", "Fertilizer Shortage", "Fake Seed / Fertilizer", "Electricity", "Crop Insurance", "Government Schemes", "Other"].map((c) => (
              <option key={c} value={c}>Category: {c}</option>
            ))}
          </select>

          <select value={priority} onChange={(e) => { setPriority(e.target.value); setPage(1); }} className="px-2.5 py-2 border border-slate-200 rounded-lg bg-[#F8FAFC] focus:bg-white focus:outline-none focus:border-[#15803D]">
            {["All", "Critical", "High", "Medium", "Low"].map((p) => (
              <option key={p} value={p}>Priority: {p}</option>
            ))}
          </select>

          {!fixedStatus && (
            <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} className="px-2.5 py-2 border border-slate-200 rounded-lg bg-[#F8FAFC] focus:bg-white focus:outline-none focus:border-[#15803D]">
              {["All", "New", "Pending Review", "Assigned", "Under Investigation", "Resolved", "Rejected", "Escalated"].map((s) => (
                <option key={s} value={s}>Status: {s}</option>
              ))}
            </select>
          )}

          <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} className="px-2.5 py-2 border border-slate-200 rounded-lg bg-[#F8FAFC] focus:bg-white" title="From Date" />
          <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} className="px-2.5 py-2 border border-slate-200 rounded-lg bg-[#F8FAFC] focus:bg-white" title="To Date" />
        </div>

        {selected.length > 0 && (
          <div className="flex flex-wrap items-center gap-2 pt-2.5 border-t border-slate-100 text-xs">
            <span className="font-semibold text-[#14532D] tabular-nums">{selected.length} selected</span>
            <select value={bulkStatus} onChange={(e) => setBulkStatus(e.target.value)} className="px-2.5 py-1.5 border border-slate-200 rounded-lg bg-white">
              <option value="Pending Review">Mark Pending Review</option>
              <option value="Under Investigation">Mark Under Investigation</option>
              <option value="Escalated">Escalate</option>
              <option value="Resolved">Mark Resolved</option>
            </select>
            <button onClick={handleBulkApply} className="px-3 py-1.5 rounded-lg bg-[#14532D] text-white font-medium hover:bg-[#15803D]">
              Apply Bulk Action
            </button>
          </div>
        )}
      </div>

      {/* Data Table */}
      <div className="bg-white rounded-xl border border-slate-200/90 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#F8FAFC] text-[#64748B] uppercase tracking-wider text-[11px] border-b border-slate-200/80">
              <tr>
                <th className="px-3 py-3">
                  <input
                    type="checkbox"
                    checked={items.length > 0 && selected.length === items.length}
                    onChange={(e) => setSelected(e.target.checked ? items.map((i) => i.complaintId) : [])}
                  />
                </th>
                <th className="px-3 py-3 font-semibold">Complaint ID</th>
                <th className="px-3 py-3 font-semibold">Farmer Name</th>
                <th className="px-3 py-3 font-semibold">Mobile</th>
                <th className="px-3 py-3 font-semibold">Category</th>
                <th className="px-3 py-3 font-semibold">District</th>
                <th className="px-3 py-3 font-semibold">Village</th>
                <th className="px-3 py-3 font-semibold">
                  <button onClick={() => setSort((s) => (s === "desc" ? "asc" : "desc"))} className="inline-flex items-center gap-1 hover:text-[#0F172A]">
                    Submitted <ArrowUpDown className="w-3 h-3" />
                  </button>
                </th>
                <th className="px-3 py-3 font-semibold">Priority</th>
                <th className="px-3 py-3 font-semibold">Assigned Officer</th>
                <th className="px-3 py-3 font-semibold">Status</th>
                <th className="px-3 py-3 text-right font-semibold">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                Array.from({ length: 5 }).map((_, i) => (
                  <tr key={i}>
                    <td colSpan={12} className="px-4 py-3.5">
                      <div className="skeleton h-4 w-full rounded" />
                    </td>
                  </tr>
                ))
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={12} className="px-4 py-12 text-center">
                    <Inbox className="w-8 h-8 text-[#94A3B8] mx-auto mb-2" />
                    <div className="text-sm font-medium text-[#0F172A]">No matching complaints</div>
                    <p className="text-xs text-[#64748B] mt-0.5">Try clearing filters or searching with a different keyword.</p>
                  </td>
                </tr>
              ) : (
                items.map((c) => (
                  <tr key={c.complaintId} className="hover:bg-[#F8FAFC] transition-colors">
                    <td className="px-3 py-3">
                      <input type="checkbox" checked={selected.includes(c.complaintId)} onChange={() => toggleOne(c.complaintId)} />
                    </td>
                    <td className="px-3 py-3 font-semibold text-[#14532D] tabular-nums">{c.complaintId}</td>
                    <td className="px-3 py-3 font-medium text-[#0F172A]">{c.farmerName}</td>
                    <td className="px-3 py-3 text-[#64748B] tabular-nums">{c.phoneNumber}</td>
                    <td className="px-3 py-3 text-[#0F172A]">{c.category}</td>
                    <td className="px-3 py-3 text-[#64748B]">{c.district}</td>
                    <td className="px-3 py-3 text-[#64748B]">{c.village}</td>
                    <td className="px-3 py-3 text-[#64748B] tabular-nums">{new Date(c.submittedAt).toLocaleDateString("en-IN")}</td>
                    <td className="px-3 py-3"><PriorityBadge priority={c.priority} /></td>
                    <td className="px-3 py-3 text-[#0F172A]">{c.assignedOfficerName}</td>
                    <td className="px-3 py-3"><StatusBadge status={c.status} /></td>
                    <td className="px-3 py-3 text-right">
                      <button
                        onClick={() => onOpenComplaint(c.complaintId)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#14532D]/[0.07] text-[#14532D] font-semibold hover:bg-[#14532D]/15 transition-colors"
                      >
                        <Eye className="w-3.5 h-3.5" /> View
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="px-4 py-3 border-t border-slate-200/80 flex items-center justify-between text-xs text-[#64748B] bg-[#F8FAFC]/50">
          <span className="tabular-nums">Page {page} of {totalPages}</span>
          <div className="flex gap-2">
            <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-[#F8FAFC] disabled:opacity-40 font-medium">
              Previous
            </button>
            <button disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)} className="px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-[#F8FAFC] disabled:opacity-40 font-medium">
              Next
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
