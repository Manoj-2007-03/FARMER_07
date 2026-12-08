import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { Building2, MapPin } from "lucide-react";
import { apiFetch } from "../api/client";
import { Complaint } from "../types";

export function MapPage({ onOpenComplaint }: { onOpenComplaint: (id: string) => void }) {
  const mapEl = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerRef = useRef<L.LayerGroup | null>(null);
  const [complaints, setComplaints] = useState<Complaint[]>([]);
  const [departments, setDepartments] = useState<any[]>([]);
  const [district, setDistrict] = useState("All");
  const [priority, setPriority] = useState("All");

  useEffect(() => {
    Promise.all([
      apiFetch<{ items: Complaint[] }>("/api/complaints?limit=100"),
      apiFetch<{ departments: any[] }>("/api/analytics/overview"),
    ]).then(([cRes, aRes]) => {
      setComplaints(cRes.items);
      setDepartments(aRes.departments || []);
    });
  }, []);

  useEffect(() => {
    if (!mapEl.current || mapRef.current) return;
    const m = L.map(mapEl.current).setView([11.0, 78.5], 7);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(m);
    layerRef.current = L.layerGroup().addTo(m);
    mapRef.current = m;
    return () => {
      m.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!layerRef.current) return;
    layerRef.current.clearLayers();

    const filtered = complaints.filter(
      (c) => (district === "All" || c.district === district) && (priority === "All" || c.priority === priority)
    );

    for (const c of filtered) {
      const lat = c.latitude ?? c.approxLatitude;
      const lng = c.longitude ?? c.approxLongitude;
      if (lat == null || lng == null) continue;
      const color = c.priority === "Critical" ? "#e11d48" : c.priority === "High" ? "#ea580c" : "#15803d";
      const marker = L.circleMarker([lat, lng], {
        radius: c.priority === "Critical" ? 10 : 8,
        color,
        fillColor: color,
        fillOpacity: 0.75,
        weight: 2,
      });
      marker.bindPopup(
        `<div style="font-size:12px">
          <strong>${c.complaintId}</strong> (${c.priority})<br/>
          ${c.category} — ${c.village}, ${c.district}<br/>
          <em>${c.isExactGps ? "Verified GPS" : "Approx. Village/District Location"}</em><br/>
          <button id="open-${c.complaintId}" style="margin-top:4px;color:#14532d;font-weight:600;text-decoration:underline;cursor:pointer">Open Details</button>
        </div>`
      );
      marker.on("popupopen", () => {
        const btn = document.getElementById(`open-${c.complaintId}`);
        if (btn) btn.onclick = () => onOpenComplaint(c.complaintId);
      });
      marker.addTo(layerRef.current);
    }

    for (const d of departments) {
      const marker = L.circleMarker([d.latitude, d.longitude], {
        radius: 7,
        color: "#1e3a8a",
        fillColor: "#2563eb",
        fillOpacity: 0.85,
        weight: 2,
      });
      marker.bindPopup(`<div style="font-size:12px"><strong>Dept Office: ${d.name}</strong><br/>${d.officeAddress}</div>`);
      marker.addTo(layerRef.current);
    }
  }, [complaints, departments, district, priority]);

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-4 text-xs">
          <span className="inline-flex items-center gap-1.5 font-medium text-rose-700"><MapPin className="w-3.5 h-3.5" /> Critical</span>
          <span className="inline-flex items-center gap-1.5 font-medium text-orange-700"><MapPin className="w-3.5 h-3.5" /> High</span>
          <span className="inline-flex items-center gap-1.5 font-medium text-agri-700"><MapPin className="w-3.5 h-3.5" /> Medium/Low</span>
          <span className="inline-flex items-center gap-1.5 font-medium text-blue-700"><Building2 className="w-3.5 h-3.5" /> Dept Offices</span>
        </div>
        <div className="flex gap-2 text-xs">
          <select value={district} onChange={(e) => setDistrict(e.target.value)} className="px-2.5 py-1.5 border border-slate-200 rounded-lg bg-white">
            {["All", "Tiruvallur", "Madurai", "Thanjavur", "Coimbatore", "Salem", "Erode", "Tenkasi"].map((d) => (
              <option key={d} value={d}>District: {d}</option>
            ))}
          </select>
          <select value={priority} onChange={(e) => setPriority(e.target.value)} className="px-2.5 py-1.5 border border-slate-200 rounded-lg bg-white">
            {["All", "Critical", "High", "Medium", "Low"].map((p) => (
              <option key={p} value={p}>Priority: {p}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
        <div ref={mapEl} className="w-full h-[540px]" />
      </div>
    </div>
  );
}
