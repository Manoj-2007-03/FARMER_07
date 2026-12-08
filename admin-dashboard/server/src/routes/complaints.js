import express from "express";
import XLSX from "xlsx";
import { applyJurisdictionFilter, requireAuth, requireRole } from "../middleware/auth.js";
import { Complaint } from "../models/Complaint.js";
import { ComplaintHistory } from "../models/ComplaintHistory.js";
import { Notification } from "../models/Notification.js";
import { Officer } from "../models/Officer.js";
import { computeDueDate, recommendOfficers } from "../services/assignment.js";

const router = express.Router();

function buildComplaintQuery(req) {
  const filter = applyJurisdictionFilter(req.user, {});
  const { search, district, village, category, priority, status, overdue, fromDate, toDate } = req.query;

  if (search) {
    const rx = new RegExp(String(search).trim(), "i");
    filter.$or = [{ complaintId: rx }, { farmerName: rx }, { phoneNumber: rx }, { village: rx }];
  }
  if (district && district !== "All" && req.user.role === "state_admin") {
    filter.district = String(district);
  }
  if (village && village !== "All") {
    filter.village = new RegExp(String(village).trim(), "i");
  }
  if (category && category !== "All") filter.category = String(category);
  if (priority && priority !== "All") filter.priority = String(priority);
  if (status && status !== "All") filter.status = String(status);
  if (overdue === "true") filter.isOverdue = true;
  if (fromDate || toDate) {
    filter.submittedAt = {};
    if (fromDate) filter.submittedAt.$gte = new Date(String(fromDate));
    if (toDate) {
      const end = new Date(String(toDate));
      end.setHours(23, 59, 59, 999);
      filter.submittedAt.$lte = end;
    }
  }
  return filter;
}

router.get("/", requireAuth, async (req, res) => {
  const filter = buildComplaintQuery(req);
  const page = Math.max(1, Number(req.query.page) || 1);
  const limit = Math.min(100, Math.max(1, Number(req.query.limit) || 15));
  const sortOrder = req.query.sort === "asc" ? 1 : -1;

  const [items, total] = await Promise.all([
    Complaint.find(filter)
      .sort({ submittedAt: sortOrder })
      .skip((page - 1) * limit)
      .limit(limit)
      .lean(),
    Complaint.countDocuments(filter),
  ]);

  return res.json({
    items,
    total,
    page,
    limit,
    totalPages: Math.max(1, Math.ceil(total / limit)),
  });
});

router.get("/export", requireAuth, async (req, res) => {
  const filter = buildComplaintQuery(req);
  const items = await Complaint.find(filter).sort({ submittedAt: -1 }).limit(2000).lean();
  const rows = items.map((c) => ({
    "Complaint ID": c.complaintId,
    "Farmer Name": c.farmerName,
    "Mobile Number": c.phoneNumber,
    Category: c.category,
    District: c.district,
    Village: c.village,
    Priority: c.priority,
    Status: c.status,
    "Assigned Officer": c.assignedOfficerName || "Unassigned",
    Overdue: c.isOverdue ? "Yes" : "No",
    "Submitted At": new Date(c.submittedAt).toISOString(),
    Description: c.description,
  }));

  const format = String(req.query.format || "csv").toLowerCase();
  const wb = XLSX.utils.book_new();
  const ws = XLSX.utils.json_to_sheet(rows);
  XLSX.utils.book_append_sheet(wb, ws, "Complaints");

  if (format === "xlsx") {
    const buf = XLSX.write(wb, { type: "buffer", bookType: "xlsx" });
    res.setHeader("Content-Disposition", 'attachment; filename="agriculture-complaints.xlsx"');
    res.setHeader("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");
    return res.send(buf);
  }

  const csv = XLSX.utils.sheet_to_csv(ws);
  res.setHeader("Content-Disposition", 'attachment; filename="agriculture-complaints.csv"');
  res.setHeader("Content-Type", "text/csv; charset=utf-8");
  return res.send(csv);
});

router.post("/bulk", requireAuth, requireRole("state_admin", "district_admin"), async (req, res) => {
  const { complaintIds, action, status, priority } = req.body || {};
  if (!Array.isArray(complaintIds) || complaintIds.length === 0) {
    return res.status(400).json({ error: "Select at least one complaint" });
  }
  const filter = applyJurisdictionFilter(req.user, { complaintId: { $in: complaintIds } });
  const targets = await Complaint.find(filter);

  for (const c of targets) {
    const prev = c.status;
    if (action === "status" && status) {
      c.status = status;
      if (status === "Resolved") {
        c.resolvedAt = new Date();
        c.isOverdue = false;
      }
      await c.save();
      await ComplaintHistory.create({
        complaintId: c.complaintId,
        action: `Bulk Status Update (${status})`,
        fromStatus: prev,
        toStatus: status,
        actorName: req.user.name,
        actorRole: req.user.role,
        remarks: "Bulk administrative action",
      });
    } else if (action === "priority" && priority) {
      c.priority = priority;
      await c.save();
      await ComplaintHistory.create({
        complaintId: c.complaintId,
        action: `Bulk Priority Changed to ${priority}`,
        fromStatus: prev,
        toStatus: prev,
        actorName: req.user.name,
        actorRole: req.user.role,
        remarks: "Bulk priority update",
      });
    }
  }
  return res.json({ updated: targets.length });
});

router.get("/:complaintId", requireAuth, async (req, res) => {
  const filter = applyJurisdictionFilter(req.user, { complaintId: req.params.complaintId });
  const complaint = await Complaint.findOne(filter).lean();
  if (!complaint) return res.status(404).json({ error: "Complaint not found or unauthorized" });

  const [history, recommended] = await Promise.all([
    ComplaintHistory.find({ complaintId: complaint.complaintId }).sort({ createdAt: 1 }).lean(),
    recommendOfficers(complaint),
  ]);
  return res.json({ complaint, history, recommendedOfficers: recommended });
});

router.patch("/:complaintId/assign", requireAuth, requireRole("state_admin", "district_admin"), async (req, res) => {
  const { officerId, remarks } = req.body || {};
  const filter = applyJurisdictionFilter(req.user, { complaintId: req.params.complaintId });
  const complaint = await Complaint.findOne(filter);
  if (!complaint) return res.status(404).json({ error: "Complaint not found" });

  const officer = await Officer.findById(officerId);
  if (!officer || !officer.active) return res.status(404).json({ error: "Officer not found or inactive" });

  const prevStatus = complaint.status;
  complaint.assignedOfficerId = officer._id;
  complaint.assignedOfficerName = officer.name;
  if (["New", "Pending Review"].includes(complaint.status)) {
    complaint.status = "Assigned";
  }
  await complaint.save();

  await ComplaintHistory.create({
    complaintId: complaint.complaintId,
    action: "Officer Assigned",
    fromStatus: prevStatus,
    toStatus: complaint.status,
    actorName: req.user.name,
    actorRole: req.user.role,
    remarks: remarks || `Assigned to ${officer.name} (${officer.employeeId})`,
  });

  const notif = await Notification.create({
    type: "complaint_assigned",
    title: `Assigned ${complaint.complaintId}`,
    message: `Assigned to ${officer.name} (${officer.district}).`,
    complaintId: complaint.complaintId,
    district: complaint.district,
  });

  const io = req.app.get("io");
  if (io) {
    io.emit("complaint:updated", complaint);
    io.emit("notification:new", notif);
  }
  return res.json({ complaint });
});

router.patch("/:complaintId/status", requireAuth, async (req, res) => {
  const { status, remarks, resolutionDetails, rejectionReason } = req.body || {};
  const validStatuses = ["New", "Pending Review", "Assigned", "Under Investigation", "Resolved", "Rejected", "Escalated"];
  if (!validStatuses.includes(status)) {
    return res.status(400).json({ error: "Invalid complaint status" });
  }
  if (status === "Rejected" && !String(rejectionReason || "").trim()) {
    return res.status(400).json({ error: "Rejection reason is mandatory" });
  }

  const filter = applyJurisdictionFilter(req.user, { complaintId: req.params.complaintId });
  const complaint = await Complaint.findOne(filter);
  if (!complaint) return res.status(404).json({ error: "Complaint not found" });

  const prevStatus = complaint.status;
  complaint.status = status;
  if (status === "Resolved") {
    complaint.resolvedAt = new Date();
    complaint.isOverdue = false;
    if (resolutionDetails) complaint.resolutionDetails = resolutionDetails;
  }
  if (status === "Rejected") {
    complaint.resolvedAt = new Date();
    complaint.isOverdue = false;
    complaint.rejectionReason = rejectionReason;
  }
  if (remarks) complaint.investigationRemarks = remarks;
  await complaint.save();

  await ComplaintHistory.create({
    complaintId: complaint.complaintId,
    action: `Status Changed to ${status}`,
    fromStatus: prevStatus,
    toStatus: status,
    actorName: req.user.name,
    actorRole: req.user.role,
    remarks: rejectionReason || resolutionDetails || remarks || `Updated to ${status}`,
  });

  if (["Resolved", "Escalated"].includes(status)) {
    const notif = await Notification.create({
      type: status === "Resolved" ? "complaint_resolved" : "complaint_escalated",
      title: `Complaint ${status}: ${complaint.complaintId}`,
      message: `${complaint.category} in ${complaint.district} marked ${status} by ${req.user.name}.`,
      complaintId: complaint.complaintId,
      district: complaint.district,
    });
    const io = req.app.get("io");
    if (io) io.emit("notification:new", notif);
  }

  const io = req.app.get("io");
  if (io) io.emit("complaint:updated", complaint);
  return res.json({ complaint });
});

router.patch("/:complaintId/priority", requireAuth, requireRole("state_admin", "district_admin"), async (req, res) => {
  const { priority } = req.body || {};
  if (!["Critical", "High", "Medium", "Low"].includes(priority)) {
    return res.status(400).json({ error: "Invalid priority" });
  }
  const filter = applyJurisdictionFilter(req.user, { complaintId: req.params.complaintId });
  const complaint = await Complaint.findOne(filter);
  if (!complaint) return res.status(404).json({ error: "Complaint not found" });

  const prev = complaint.priority;
  complaint.priority = priority;
  complaint.dueAt = computeDueDate(priority, complaint.submittedAt);
  await complaint.save();

  await ComplaintHistory.create({
    complaintId: complaint.complaintId,
    action: `Priority Updated (${prev} → ${priority})`,
    fromStatus: complaint.status,
    toStatus: complaint.status,
    actorName: req.user.name,
    actorRole: req.user.role,
    remarks: `SLA due date recalculated`,
  });
  return res.json({ complaint });
});

router.post("/:complaintId/remarks", requireAuth, async (req, res) => {
  const { adminNotes, investigationRemarks } = req.body || {};
  const filter = applyJurisdictionFilter(req.user, { complaintId: req.params.complaintId });
  const complaint = await Complaint.findOne(filter);
  if (!complaint) return res.status(404).json({ error: "Complaint not found" });

  if (adminNotes !== undefined) complaint.adminNotes = adminNotes;
  if (investigationRemarks !== undefined) complaint.investigationRemarks = investigationRemarks;
  await complaint.save();

  await ComplaintHistory.create({
    complaintId: complaint.complaintId,
    action: "Remarks Added",
    fromStatus: complaint.status,
    toStatus: complaint.status,
    actorName: req.user.name,
    actorRole: req.user.role,
    remarks: investigationRemarks || adminNotes || "Administrative note recorded",
  });
  return res.json({ complaint });
});

export default router;
