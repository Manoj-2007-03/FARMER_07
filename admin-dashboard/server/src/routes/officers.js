import express from "express";
import { requireAuth, requireRole } from "../middleware/auth.js";
import { Complaint } from "../models/Complaint.js";
import { Officer } from "../models/Officer.js";

const router = express.Router();

router.get("/", requireAuth, async (req, res) => {
  const filter = {};
  if (req.user.role === "district_admin" && req.user.district !== "All") {
    filter.district = req.user.district;
  }
  if (req.query.district && req.query.district !== "All" && req.user.role === "state_admin") {
    filter.district = String(req.query.district);
  }
  if (req.query.availability && req.query.availability !== "All") {
    filter.availability = String(req.query.availability);
  }

  const officers = await Officer.find(filter).sort({ district: 1, name: 1 }).lean();
  const stats = await Complaint.aggregate([
    { $match: { assignedOfficerId: { $ne: null } } },
    {
      $group: {
        _id: "$assignedOfficerId",
        assignedCount: { $sum: 1 },
        resolvedCount: { $sum: { $cond: [{ $eq: ["$status", "Resolved"] }, 1, 0] } },
        pendingCount: {
          $sum: {
            $cond: [{ $in: ["$status", ["Assigned", "Under Investigation", "Escalated"]] }, 1, 0],
          },
        },
      },
    },
  ]);

  const statMap = new Map(stats.map((s) => [String(s._id), s]));
  const enriched = officers.map((o) => {
    const s = statMap.get(String(o._id)) || { assignedCount: 0, resolvedCount: 0, pendingCount: 0 };
    return { ...o, ...s };
  });

  return res.json({ items: enriched });
});

router.post("/", requireAuth, requireRole("state_admin", "district_admin"), async (req, res) => {
  try {
    const body = req.body || {};
    const district = req.user.role === "district_admin" ? req.user.district : body.district;
    const officer = await Officer.create({
      name: body.name,
      employeeId: body.employeeId,
      designation: body.designation,
      department: body.department,
      district,
      assignedVillages: Array.isArray(body.assignedVillages)
        ? body.assignedVillages
        : String(body.assignedVillages || "").split(",").map((s) => s.trim()).filter(Boolean),
      specializations: Array.isArray(body.specializations) ? body.specializations : [],
      phone: body.phone,
      email: body.email,
      availability: body.availability || "Available",
      active: true,
    });
    return res.status(201).json(officer);
  } catch (err) {
    return res.status(400).json({ error: err.message || "Failed to add officer" });
  }
});

router.patch("/:id", requireAuth, requireRole("state_admin", "district_admin"), async (req, res) => {
  const officer = await Officer.findById(req.params.id);
  if (!officer) return res.status(404).json({ error: "Officer not found" });
  if (req.user.role === "district_admin" && officer.district !== req.user.district) {
    return res.status(403).json({ error: "Out of jurisdiction" });
  }

  const allowed = ["name", "designation", "department", "district", "phone", "email", "availability", "active", "assignedVillages", "specializations"];
  for (const k of allowed) {
    if (req.body[k] !== undefined) {
      officer[k] = req.body[k];
    }
  }
  await officer.save();
  return res.json(officer);
});

router.get("/:id/history", requireAuth, async (req, res) => {
  const items = await Complaint.find({ assignedOfficerId: req.params.id })
    .sort({ submittedAt: -1 })
    .limit(50)
    .lean();
  return res.json({ items });
});

export default router;
