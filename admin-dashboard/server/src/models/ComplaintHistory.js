import mongoose from "mongoose";

const complaintHistorySchema = new mongoose.Schema(
  {
    complaintId: { type: String, required: true, index: true },
    action: { type: String, required: true },
    fromStatus: { type: String, default: "" },
    toStatus: { type: String, default: "" },
    actorName: { type: String, required: true },
    actorRole: { type: String, required: true },
    remarks: { type: String, default: "" },
  },
  { timestamps: true }
);

// Enforce immutable audit log semantics in application layer (append-only)
export const ComplaintHistory = mongoose.model("ComplaintHistory", complaintHistorySchema);
