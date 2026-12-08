import express from "express";
import { applyJurisdictionFilter, requireAuth } from "../middleware/auth.js";
import { Complaint } from "../models/Complaint.js";
import { Department } from "../models/Department.js";
import { Officer } from "../models/Officer.js";

const router = express.Router();

router.get("/overview", requireAuth, async (req, res) => {
  const baseFilter = applyJurisdictionFilter(req.user, {});
  const now = new Date();

  // Refresh overdue flags for open complaints
  await Complaint.updateMany(
    { status: { $nin: ["Resolved", "Rejected"] }, dueAt: { $lt: now }, isOverdue: false },
    { $set: { isOverdue: true } }
  );

  const [allComplaints, officers, departments] = await Promise.all([
    Complaint.find(baseFilter).sort({ submittedAt: -1 }).lean(),
    Officer.find(req.user.role === "district_admin" ? { district: req.user.district } : {}).lean(),
    Department.find().lean(),
  ]);

  const total = allComplaints.length;
  const newCount = allComplaints.filter((c) => c.status === "New").length;
  const pendingCount = allComplaints.filter((c) => ["New", "Pending Review", "Assigned", "Escalated"].includes(c.status)).length;
  const investigatingCount = allComplaints.filter((c) => c.status === "Under Investigation").length;
  const resolvedCount = allComplaints.filter((c) => c.status === "Resolved").length;
  const overdueCount = allComplaints.filter((c) => c.isOverdue).length;

  const resolvedWithTime = allComplaints.filter((c) => c.status === "Resolved" && c.resolvedAt);
  const avgResolutionHours = resolvedWithTime.length
    ? Math.round(
        resolvedWithTime.reduce((acc, c) => acc + (new Date(c.resolvedAt) - new Date(c.submittedAt)) / 3600000, 0) /
          resolvedWithTime.length
      )
    : 0;
  const resolutionRate = total ? Math.round((resolvedCount / total) * 100) : 0;

  // Category distribution
  const catMap = new Map();
  for (const c of allComplaints) {
    catMap.set(c.category, (catMap.get(c.category) || 0) + 1);
  }
  const byCategory = Array.from(catMap.entries()).map(([name, value]) => ({ name, value }));

  // District distribution
  const distMap = new Map();
  for (const c of allComplaints) {
    const entry = distMap.get(c.district) || { district: c.district, total: 0, resolved: 0, pending: 0 };
    entry.total += 1;
    if (c.status === "Resolved") entry.resolved += 1;
    else if (c.status !== "Rejected") entry.pending += 1;
    distMap.set(c.district, entry);
  }
  const byDistrict = Array.from(distMap.values()).sort((a, b) => b.total - a.total);

  // Configurable trend window (7, 30, or 90 days) from real DB timestamps
  const daysWindow = [7, 30, 90].includes(Number(req.query.days)) ? Number(req.query.days) : 7;
  const trend = [];
  for (let i = daysWindow - 1; i >= 0; i--) {
    const d = new Date(now.getTime() - i * 86400000);
    const key = d.toISOString().slice(0, 10);
    const label = d.toLocaleDateString("en-IN", { day: "2-digit", month: "short" });
    const incoming = allComplaints.filter((c) => new Date(c.submittedAt).toISOString().slice(0, 10) === key).length;
    const resolved = allComplaints.filter((c) => c.resolvedAt && new Date(c.resolvedAt).toISOString().slice(0, 10) === key).length;
    trend.push({ date: label, incoming, resolved });
  }

  // Critical Alerts
  const highPriority = allComplaints.filter((c) => ["Critical", "High"].includes(c.priority) && !["Resolved", "Rejected"].includes(c.status)).slice(0, 5);
  const unassigned = allComplaints.filter((c) => !c.assignedOfficerId && !["Resolved", "Rejected"].includes(c.status)).slice(0, 5);
  const overdueList = allComplaints.filter((c) => c.isOverdue).slice(0, 5);

  return res.json({
    kpis: {
      total,
      newCount,
      pendingCount,
      investigatingCount,
      resolvedCount,
      overdueCount,
      avgResolutionHours,
      resolutionRate,
    },
    charts: {
      trend,
      byCategory,
      byDistrict,
    },
    recentComplaints: allComplaints.slice(0, 8),
    alerts: {
      highPriority,
      unassigned,
      overdue: overdueList,
      unavailableOfficers: officers.filter((o) => o.availability !== "Available"),
    },
    departments,
  });
});

export default router;
