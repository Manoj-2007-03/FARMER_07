import { useEffect, useState } from "react";
import {
  AlertTriangle,
  Calendar,
  CheckCircle,
  Clock,
  Image as ImageIcon,
  MapPin,
  Phone,
  ShieldAlert,
  User,
  UserCheck,
  X,
} from "lucide-react";
import { apiFetch } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { Complaint, ComplaintStatus, HistoryItem, Officer, PriorityLevel } from "../types";
import { PriorityBadge, StatusBadge } from "./StatusBadge";

interface Props {
  complaintId: string;
  onClose: () => void;
  onUpdated: () => void;
}

export function ComplaintDetailModal({ complaintId, onClose, onUpdated }: Props) {
  const { user } = useAuth();
  const [complaint, setComplaint] = useState<Complaint | null>(null);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [recommended, setRecommended] = useState<Officer[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedOfficerId, setSelectedOfficerId] = useState("");
  const [newStatus, setNewStatus] = useState<ComplaintStatus>("New");
  const [newPriority, setNewPriority] = useState<PriorityLevel>("Medium");
  const [adminNotes, setAdminNotes] = useState("");
  const [remarks, setRemarks] = useState("");
  const [resolutionDetails, setResolutionDetails] = useState("");
  const [rejectionReason, setRejectionReason] = useState("");
  const [lightboxImg, setLightboxImg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  const canAssign = user?.role === "state_admin" || user?.role === "district_admin";

  async function load() {
    setLoading(true);
    try {
      const data = await apiFetch<{ complaint: Complaint; history: HistoryItem[]; recommendedOfficers: Officer[] }>(
        `/api/complaints/${complaintId}`
      );
      setComplaint(data.complaint);
      setHistory(data.history);
      setRecommended(data.recommendedOfficers);
      setNewStatus(data.complaint.status);
      setNewPriority(data.complaint.priority);
      setAdminNotes(data.complaint.adminNotes || "");
      setRemarks(data.complaint.investigationRemarks || "");
      setResolutionDetails(data.complaint.resolutionDetails || "");
      setRejectionReason(data.complaint.rejectionReason || "");
      const topEligible = data.recommendedOfficers.find((o) => o.eligible);
      if (data.complaint.assignedOfficerId) setSelectedOfficerId(data.complaint.assignedOfficerId);
      else if (topEligible) setSelectedOfficerId(topEligible._id);
    } catch (err: any) {
      setMsg({ type: "err", text: err.message || "Failed to load complaint" });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [complaintId]);

  async function handleAssign() {
    if (!selectedOfficerId) return;
    setBusy(true);
    setMsg(null);
    try {
      await apiFetch(`/api/complaints/${complaintId}/assign`, {
        method: "PATCH",
        body: JSON.stringify({ officerId: selectedOfficerId }),
      });
      setMsg({ type: "ok", text: "Officer assigned successfully." });
      await load();
      onUpdated();
    } catch (err: any) {
      setMsg({ type: "err", text: err.message });
    } finally {
      setBusy(false);
    }
  }

  async function handleStatusSave() {
    setBusy(true);
    setMsg(null);
    try {
      await apiFetch(`/api/complaints/${complaintId}/status`, {
        method: "PATCH",
        body: JSON.stringify({
          status: newStatus,
          remarks,
          resolutionDetails,
          rejectionReason,
        }),
      });
      setMsg({ type: "ok", text: `Status updated to ${newStatus}.` });
      await load();
      onUpdated();
    } catch (err: any) {
      setMsg({ type: "err", text: err.message });
    } finally {
      setBusy(false);
    }
  }

  async function handlePriorityChange(p: PriorityLevel) {
    setNewPriority(p);
    setBusy(true);
    setMsg(null);
    try {
      await apiFetch(`/api/complaints/${complaintId}/priority`, {
        method: "PATCH",
        body: JSON.stringify({ priority: p }),
      });
      setMsg({ type: "ok", text: `Priority set to ${p}.` });
      await load();
      onUpdated();
    } catch (err: any) {
      setMsg({ type: "err", text: err.message });
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveNotes() {
    setBusy(true);
    setMsg(null);
    try {
      await apiFetch(`/api/complaints/${complaintId}/remarks`, {
        method: "POST",
        body: JSON.stringify({ adminNotes, investigationRemarks: remarks }),
      });
      setMsg({ type: "ok", text: "Notes & investigation remarks saved." });
      await load();
      onUpdated();
    } catch (err: any) {
      setMsg({ type: "err", text: err.message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/45">
      <div className="bg-white w-full max-w-3xl h-full overflow-y-auto shadow-2xl border-l border-slate-200 flex flex-col">
        <div className="sticky top-0 z-10 bg-white border-b border-slate-200 px-6 py-4 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2.5">
              <h2 className="text-lg font-semibold text-slate-900">{complaintId}</h2>
              {complaint && <StatusBadge status={complaint.status} />}
              {complaint && <PriorityBadge priority={complaint.priority} />}
              {complaint?.isOverdue && (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-rose-100 text-rose-800 text-xs font-semibold">
                  <AlertTriangle className="w-3 h-3" /> Overdue
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Source: {complaint?.source === "whatsapp_live" ? "Live WhatsApp Submission" : "Demo Environment Record"}
            </p>
          </div>
          <button onClick={onClose} className="p-2 rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700">
            <X className="w-5 h-5" />
          </button>
        </div>

        {loading || !complaint ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading complaint details...</div>
        ) : (
          <div className="p-6 space-y-6 text-sm">
            {msg && (
              <div
                className={`p-3 rounded-lg text-xs font-medium border ${
                  msg.type === "ok"
                    ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                    : "bg-rose-50 text-rose-700 border-rose-200"
                }`}
              >
                {msg.text}
              </div>
            )}

            {/* Farmer + Complaint Summary */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/60 space-y-2">
                <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Farmer Information</div>
                <div className="flex items-center gap-2 font-medium text-slate-900">
                  <User className="w-4 h-4 text-agri-700" /> {complaint.farmerName}
                </div>
                <div className="flex items-center gap-2 text-slate-700">
                  <Phone className="w-4 h-4 text-slate-400" /> {complaint.phoneNumber}
                </div>
                <div className="flex items-center gap-2 text-slate-700">
                  <MapPin className="w-4 h-4 text-slate-400" /> {complaint.village}, {complaint.district}
                </div>
                <div className="text-xs text-slate-500">
                  {complaint.isExactGps
                    ? `Verified GPS: ${complaint.latitude}, ${complaint.longitude}`
                    : `Approx. District/Village Coordinates: ${complaint.approxLatitude}, ${complaint.approxLongitude}`}
                </div>
              </div>

              <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/60 space-y-2">
                <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Complaint Metadata</div>
                <div className="text-slate-800">
                  <span className="text-slate-500">Category:</span> <strong>{complaint.category}</strong>
                </div>
                <div className="text-slate-800">
                  <span className="text-slate-500">Department:</span> {complaint.departmentCode}
                </div>
                <div className="flex items-center gap-2 text-slate-700">
                  <Calendar className="w-4 h-4 text-slate-400" /> Submitted: {new Date(complaint.submittedAt).toLocaleString("en-IN")}
                </div>
                <div className="flex items-center gap-2 text-slate-700">
                  <Clock className="w-4 h-4 text-slate-400" /> SLA Due: {new Date(complaint.dueAt).toLocaleString("en-IN")}
                </div>
              </div>
            </div>

            <div className="p-4 rounded-xl border border-slate-200">
              <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1.5">Description</div>
              <p className="text-slate-800 leading-relaxed">{complaint.description}</p>
            </div>

            {/* Evidence Photos */}
            <div className="p-4 rounded-xl border border-slate-200">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
                <ImageIcon className="w-4 h-4" /> Photographic Evidence ({complaint.images?.length || 0})
              </div>
              {complaint.images && complaint.images.length > 0 ? (
                <div className="grid grid-cols-3 gap-3">
                  {complaint.images.map((img, i) => (
                    <button
                      key={i}
                      onClick={() => setLightboxImg(img)}
                      className="border border-slate-200 rounded-lg overflow-hidden hover:opacity-90"
                    >
                      <img src={img} alt={`Evidence ${i + 1}`} className="w-full h-24 object-cover" />
                    </button>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-500">No photographs attached by the farmer.</p>
              )}
            </div>

            {/* Intelligent Officer Assignment */}
            {canAssign && (
              <div className="p-4 rounded-xl border border-slate-200 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-xs font-semibold text-slate-700 uppercase tracking-wider">
                    <UserCheck className="w-4 h-4 text-agri-700" /> Intelligent Officer Assignment
                  </div>
                  <span className="text-xs text-slate-500">Current: {complaint.assignedOfficerName}</span>
                </div>

                <div className="flex flex-col sm:flex-row gap-2">
                  <select
                    value={selectedOfficerId}
                    onChange={(e) => setSelectedOfficerId(e.target.value)}
                    className="flex-1 px-3 py-2 border border-slate-200 rounded-lg bg-white text-sm"
                  >
                    <option value="">-- Select Agriculture Officer --</option>
                    {recommended.map((o) => (
                      <option key={o._id} value={o._id}>
                        {o.name} ({o.district}) — {o.availability} | Load: {o.pendingCount} | {o.reasons?.slice(0, 2).join(", ")}
                      </option>
                    ))}
                  </select>
                  <button
                    disabled={busy || !selectedOfficerId}
                    onClick={handleAssign}
                    className="px-4 py-2 rounded-lg bg-agri-700 text-white font-medium hover:bg-agri-800 disabled:opacity-50"
                  >
                    Assign Officer
                  </button>
                </div>
              </div>
            )}

            {/* Status, Priority & Remarks */}
            <div className="p-4 rounded-xl border border-slate-200 space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Update Status</label>
                  <select
                    value={newStatus}
                    onChange={(e) => setNewStatus(e.target.value as ComplaintStatus)}
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg bg-white"
                  >
                    {["New", "Pending Review", "Assigned", "Under Investigation", "Resolved", "Rejected", "Escalated"].map(
                      (s) => (
                        <option key={s} value={s}>
                          {s}
                        </option>
                      )
                    )}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">
                    Priority (Suggested: {complaint.suggestedPriority})
                  </label>
                  <select
                    disabled={!canAssign || busy}
                    value={newPriority}
                    onChange={(e) => handlePriorityChange(e.target.value as PriorityLevel)}
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg bg-white disabled:bg-slate-100"
                  >
                    {["Critical", "High", "Medium", "Low"].map((p) => (
                      <option key={p} value={p}>
                        {p}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {newStatus === "Resolved" && (
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Resolution Details</label>
                  <textarea
                    rows={2}
                    value={resolutionDetails}
                    onChange={(e) => setResolutionDetails(e.target.value)}
                    placeholder="Record official resolution action taken..."
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                  />
                </div>
              )}

              {newStatus === "Rejected" && (
                <div>
                  <label className="block text-xs font-semibold text-rose-700 mb-1">Rejection Reason (Mandatory)</label>
                  <textarea
                    rows={2}
                    value={rejectionReason}
                    onChange={(e) => setRejectionReason(e.target.value)}
                    placeholder="State clear reason for rejecting complaint..."
                    className="w-full px-3 py-2 border border-rose-200 rounded-lg"
                  />
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Investigation Remarks</label>
                  <textarea
                    rows={2}
                    value={remarks}
                    onChange={(e) => setRemarks(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Internal Admin Notes</label>
                  <textarea
                    rows={2}
                    value={adminNotes}
                    onChange={(e) => setAdminNotes(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                  />
                </div>
              </div>

              <div className="flex flex-wrap gap-2 justify-end">
                <button
                  disabled={busy}
                  onClick={handleSaveNotes}
                  className="px-3.5 py-2 rounded-lg border border-slate-200 text-slate-700 font-medium hover:bg-slate-50"
                >
                  Save Notes
                </button>
                {newStatus !== "Escalated" && (
                  <button
                    disabled={busy}
                    onClick={async () => {
                      setNewStatus("Escalated");
                      await apiFetch(`/api/complaints/${complaintId}/status`, {
                        method: "PATCH",
                        body: JSON.stringify({ status: "Escalated", remarks: remarks || "Escalated by administrator" }),
                      });
                      await load();
                      onUpdated();
                    }}
                    className="px-3.5 py-2 rounded-lg border border-rose-200 text-rose-700 font-medium hover:bg-rose-50 inline-flex items-center gap-1.5"
                  >
                    <ShieldAlert className="w-4 h-4" /> Escalate
                  </button>
                )}
                <button
                  disabled={busy}
                  onClick={handleStatusSave}
                  className="px-4 py-2 rounded-lg bg-agri-700 text-white font-medium hover:bg-agri-800 inline-flex items-center gap-1.5"
                >
                  <CheckCircle className="w-4 h-4" /> Update Status
                </button>
              </div>
            </div>

            {/* Chronological Audit Timeline */}
            <div className="p-4 rounded-xl border border-slate-200">
              <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3">
                Chronological Audit Timeline
              </div>
              <div className="space-y-3 border-l-2 border-agri-100 pl-4">
                {history.map((h) => (
                  <div key={h._id} className="relative">
                    <span className="w-2.5 h-2.5 rounded-full bg-agri-600 absolute -left-[21px] top-1.5" />
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-slate-900">{h.action}</span>
                      <span className="text-slate-400">{new Date(h.createdAt).toLocaleString("en-IN")}</span>
                    </div>
                    <div className="text-xs text-slate-600 mt-0.5">{h.remarks}</div>
                    <div className="text-[11px] text-slate-400 mt-0.5">
                      By {h.actorName} ({h.actorRole})
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {lightboxImg && (
        <div
          className="fixed inset-0 z-[60] bg-black/80 flex items-center justify-center p-6"
          onClick={() => setLightboxImg(null)}
        >
          <img src={lightboxImg} alt="Full Evidence" className="max-w-full max-h-full rounded-lg shadow-2xl" />
        </div>
      )}
    </div>
  );
}
