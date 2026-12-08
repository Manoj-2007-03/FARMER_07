import mongoose from "mongoose";

const complaintSchema = new mongoose.Schema(
  {
    complaintId: { type: String, required: true, unique: true, index: true },
    farmerName: { type: String, required: true, trim: true },
    phoneNumber: { type: String, required: true, index: true },
    category: {
      type: String,
      enum: [
        "Irrigation",
        "Crop Disease",
        "Fertilizer Shortage",
        "Electricity",
        "Crop Insurance",
        "Government Schemes",
        "Fake Seed / Fertilizer",
        "Other",
      ],
      required: true,
      index: true,
    },
    description: { type: String, required: true },
    district: { type: String, required: true, index: true },
    village: { type: String, default: "Not Specified" },
    latitude: { type: Number, default: null },
    longitude: { type: Number, default: null },
    approxLatitude: { type: Number, default: null },
    approxLongitude: { type: Number, default: null },
    isExactGps: { type: Boolean, default: false },
    images: [{ type: String }],
    priority: {
      type: String,
      enum: ["Critical", "High", "Medium", "Low"],
      default: "Medium",
      index: true,
    },
    suggestedPriority: {
      type: String,
      enum: ["Critical", "High", "Medium", "Low"],
      default: "Medium",
    },
    status: {
      type: String,
      enum: [
        "New",
        "Pending Review",
        "Assigned",
        "Under Investigation",
        "Resolved",
        "Rejected",
        "Escalated",
      ],
      default: "New",
      index: true,
    },
    assignedOfficerId: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Officer",
      default: null,
      index: true,
    },
    assignedOfficerName: { type: String, default: "Unassigned" },
    departmentCode: { type: String, default: "AGR-GEN" },
    adminNotes: { type: String, default: "" },
    investigationRemarks: { type: String, default: "" },
    resolutionDetails: { type: String, default: "" },
    rejectionReason: { type: String, default: "" },
    source: {
      type: String,
      enum: ["whatsapp_live", "demo_seed"],
      default: "whatsapp_live",
    },
    submittedAt: { type: Date, default: Date.now, index: true },
    dueAt: { type: Date, required: true },
    resolvedAt: { type: Date, default: null },
    isOverdue: { type: Boolean, default: false, index: true },
  },
  { timestamps: true }
);

export const Complaint = mongoose.model("Complaint", complaintSchema);
