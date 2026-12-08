import React, { useState } from "react";
import { X } from "lucide-react";
import { apiFetch } from "../api/client";
import { Officer } from "../types";

interface Props {
  officer: Officer | null;
  onClose: () => void;
  onSaved: () => void;
}

export function OfficerModal({ officer, onClose, onSaved }: Props) {
  const [name, setName] = useState(officer?.name || "");
  const [employeeId, setEmployeeId] = useState(officer?.employeeId || "");
  const [designation, setDesignation] = useState(officer?.designation || "Agricultural Officer");
  const [department, setDepartment] = useState(officer?.department || "Directorate of Agriculture");
  const [district, setDistrict] = useState(officer?.district || "Madurai");
  const [villages, setVillages] = useState(officer?.assignedVillages?.join(", ") || "");
  const [phone, setPhone] = useState(officer?.phone || "");
  const [email, setEmail] = useState(officer?.email || "");
  const [availability, setAvailability] = useState<Officer["availability"]>(officer?.availability || "Available");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      const payload = {
        name,
        employeeId,
        designation,
        department,
        district,
        assignedVillages: villages.split(",").map((s) => s.trim()).filter(Boolean),
        phone,
        email,
        availability,
      };
      if (officer) {
        await apiFetch(`/api/officers/${officer._id}`, { method: "PATCH", body: JSON.stringify(payload) });
      } else {
        await apiFetch("/api/officers", { method: "POST", body: JSON.stringify(payload) });
      }
      onSaved();
      onClose();
    } catch (err: any) {
      setError(err.message || "Failed to save officer");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/45 p-4">
      <div className="bg-white rounded-xl border border-slate-200 shadow-xl w-full max-w-lg overflow-hidden">
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-200">
          <h3 className="text-base font-semibold text-slate-900">
            {officer ? "Edit Agriculture Officer" : "Add Agriculture Officer"}
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:bg-slate-100">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-5 space-y-3.5 text-sm">
          {error && <div className="p-2.5 rounded-lg bg-rose-50 text-rose-700 text-xs">{error}</div>}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Full Name</label>
              <input required value={name} onChange={(e) => setName(e.target.value)} className="w-full px-3 py-2 border border-slate-200 rounded-lg" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Employee ID</label>
              <input required disabled={Boolean(officer)} value={employeeId} onChange={(e) => setEmployeeId(e.target.value)} placeholder="AO-TN-1300" className="w-full px-3 py-2 border border-slate-200 rounded-lg disabled:bg-slate-100" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Designation</label>
              <input required value={designation} onChange={(e) => setDesignation(e.target.value)} className="w-full px-3 py-2 border border-slate-200 rounded-lg" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">District</label>
              <input required value={district} onChange={(e) => setDistrict(e.target.value)} className="w-full px-3 py-2 border border-slate-200 rounded-lg" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Phone</label>
              <input required value={phone} onChange={(e) => setPhone(e.target.value)} className="w-full px-3 py-2 border border-slate-200 rounded-lg" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Email</label>
              <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full px-3 py-2 border border-slate-200 rounded-lg" />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Department</label>
            <input required value={department} onChange={(e) => setDepartment(e.target.value)} className="w-full px-3 py-2 border border-slate-200 rounded-lg" />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Assigned Villages (comma separated)</label>
              <input value={villages} onChange={(e) => setVillages(e.target.value)} className="w-full px-3 py-2 border border-slate-200 rounded-lg" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Availability</label>
              <select value={availability} onChange={(e) => setAvailability(e.target.value as any)} className="w-full px-3 py-2 border border-slate-200 rounded-lg bg-white">
                <option value="Available">Available</option>
                <option value="Busy">Busy</option>
                <option value="Unavailable">Unavailable</option>
                <option value="On Leave">On Leave</option>
              </select>
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="px-4 py-2 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="px-4 py-2 rounded-lg bg-agri-700 text-white font-medium hover:bg-agri-800 disabled:opacity-60">
              {saving ? "Saving..." : "Save Officer"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
