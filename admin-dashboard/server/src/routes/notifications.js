import express from "express";
import { Notification } from "../models/Notification.js";
import { requireAuth } from "../middleware/auth.js";

const router = express.Router();

router.get("/", requireAuth, async (req, res) => {
  const filter = {};
  if (req.user.role === "district_admin" && req.user.district !== "All") {
    filter.$or = [{ district: req.user.district }, { district: "All" }];
  }
  if (req.query.type) filter.type = req.query.type;
  if (req.query.unread === "true") filter.read = false;

  const items = await Notification.find(filter).sort({ createdAt: -1 }).limit(50).lean();
  const unreadCount = await Notification.countDocuments({ ...filter, read: false });
  return res.json({ items, unreadCount });
});

router.patch("/:id/read", requireAuth, async (req, res) => {
  const updated = await Notification.findByIdAndUpdate(req.params.id, { read: true }, { new: true });
  if (!updated) return res.status(404).json({ error: "Notification not found" });
  return res.json(updated);
});

router.post("/read-all", requireAuth, async (req, res) => {
  const filter = { read: false };
  if (req.user.role === "district_admin" && req.user.district !== "All") {
    filter.$or = [{ district: req.user.district }, { district: "All" }];
  }
  await Notification.updateMany(filter, { read: true });
  return res.json({ ok: true });
});

export default router;
