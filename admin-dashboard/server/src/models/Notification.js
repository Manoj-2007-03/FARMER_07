import mongoose from "mongoose";

const notificationSchema = new mongoose.Schema(
  {
    type: {
      type: String,
      enum: [
        "new_complaint",
        "critical_complaint",
        "complaint_assigned",
        "complaint_escalated",
        "complaint_overdue",
        "complaint_resolved",
        "officer_unavailable",
      ],
      required: true,
    },
    title: { type: String, required: true },
    message: { type: String, required: true },
    complaintId: { type: String, default: "" },
    district: { type: String, default: "All" },
    read: { type: Boolean, default: false, index: true },
  },
  { timestamps: true }
);

export const Notification = mongoose.model("Notification", notificationSchema);
