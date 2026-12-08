import mongoose from "mongoose";

const officerSchema = new mongoose.Schema(
  {
    name: { type: String, required: true, trim: true },
    employeeId: { type: String, required: true, unique: true, trim: true },
    designation: { type: String, required: true },
    department: { type: String, required: true },
    district: { type: String, required: true, index: true },
    assignedVillages: [{ type: String }],
    specializations: [{ type: String }],
    phone: { type: String, required: true },
    email: { type: String, required: true },
    availability: {
      type: String,
      enum: ["Available", "Busy", "Unavailable", "On Leave"],
      default: "Available",
      index: true,
    },
    active: { type: Boolean, default: true },
  },
  { timestamps: true }
);

export const Officer = mongoose.model("Officer", officerSchema);
