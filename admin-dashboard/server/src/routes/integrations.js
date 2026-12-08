import crypto from "node:crypto";
import express from "express";
import { Complaint } from "../models/Complaint.js";
import { ComplaintHistory } from "../models/ComplaintHistory.js";
import { Notification } from "../models/Notification.js";
import {
  computeDueDate,
  inferDepartmentCode,
  resolveCoordinates,
  suggestPriority,
} from "../services/assignment.js";

const router = express.Router();

function verifyWebhookSignature(req) {
  const secret = process.env.WHATSAPP_WEBHOOK_SECRET || "";
  if (!secret) return true;
  const sig = req.headers["x-webhook-signature"] || "";
  if (!sig) return false;
  const raw = req.rawBody ? req.rawBody : Buffer.from(JSON.stringify(req.body || {}));
  const expected = crypto
    .createHmac("sha256", secret)
    .update(raw)
    .digest("hex");
  try {
    return crypto.timingSafeEqual(Buffer.from(String(sig)), Buffer.from(expected));
  } catch {
    return false;
  }
}

const VALID_CATEGORIES = new Set([
  "Irrigation",
  "Crop Disease",
  "Fertilizer Shortage",
  "Electricity",
  "Crop Insurance",
  "Government Schemes",
  "Fake Seed / Fertilizer",
  "Other",
]);

function normalizeCategory(raw) {
  if (VALID_CATEGORIES.has(raw)) return raw;
  const l = String(raw || "").toLowerCase();
  if (l.includes("irrig") || l.includes("water")) return "Irrigation";
  if (l.includes("disease") || l.includes("pest") || l.includes("leaf")) return "Crop Disease";
  if (l.includes("fake") || l.includes("seed")) return "Fake Seed / Fertilizer";
  if (l.includes("fertil")) return "Fertilizer Shortage";
  if (l.includes("electr") || l.includes("power")) return "Electricity";
  if (l.includes("insur") || l.includes("pmfby")) return "Crop Insurance";
  if (l.includes("scheme") || l.includes("kisan")) return "Government Schemes";
  return "Other";
}

router.post("/whatsapp/complaints", async (req, res) => {
  try {
    if (!verifyWebhookSignature(req)) {
      return res.status(403).json({ error: "Invalid webhook signature" });
    }

    const body = req.body || {};
    const complaintId = String(body.complaint_id || "").trim();
    const phoneNumber = String(body.phone_number || "").trim();
    const description = String(body.description || "").trim();
    const district = String(body.district || "Madurai").trim();

    if (!complaintId || !phoneNumber || !description) {
      return res.status(400).json({ error: "complaint_id, phone_number, and description are required" });
    }

    // Duplicate submission protection
    const existing = await Complaint.findOne({ complaintId }).lean();
    if (existing) {
      return res.status(200).json({ status: "duplicate_ignored", complaint: existing });
    }

    const category = normalizeCategory(body.category);
    const submittedAt = body.submitted_at ? new Date(body.submitted_at) : new Date();
    const suggested = suggestPriority(category, description);
    const priority = ["Critical", "High", "Medium", "Low"].includes(body.priority)
      ? body.priority
      : suggested;
    const coords = resolveCoordinates(district, body.latitude, body.longitude);

    const doc = await Complaint.create({
      complaintId,
      farmerName: String(body.farmer_name || "WhatsApp Farmer").trim(),
      phoneNumber,
      category,
      description,
      district,
      village: String(body.village || "Not Specified").trim(),
      ...coords,
      images: Array.isArray(body.images) ? body.images : [],
      priority,
      suggestedPriority: suggested,
      status: "New",
      departmentCode: inferDepartmentCode(category),
      source: "whatsapp_live",
      submittedAt,
      dueAt: computeDueDate(priority, submittedAt),
      isOverdue: false,
    });

    await ComplaintHistory.create({
      complaintId,
      action: "Complaint Registered via WhatsApp",
      fromStatus: "",
      toStatus: "New",
      actorName: "WhatsApp Farmer Helpline Bot",
      actorRole: "system",
      remarks: `Received live WhatsApp submission from ${district}`,
    });

    const notif = await Notification.create({
      type: priority === "Critical" ? "critical_complaint" : "new_complaint",
      title: `${priority === "Critical" ? "Critical" : "New"} WhatsApp Complaint: ${complaintId}`,
      message: `${category} issue reported in ${district}: ${description.slice(0, 90)}`,
      complaintId,
      district,
      read: false,
    });

    const io = req.app.get("io");
    if (io) {
      io.emit("complaint:new", doc);
      io.emit("notification:new", notif);
    }

    return res.status(201).json({ status: "created", complaint: doc });
  } catch (err) {
    return res.status(500).json({ error: "Failed to ingest WhatsApp complaint" });
  }
});

export default router;
