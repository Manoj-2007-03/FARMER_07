import mongoose from "mongoose";

const adminSchema = new mongoose.Schema(
  {
    name: { type: String, required: true, trim: true },
    email: { type: String, required: true, unique: true, lowercase: true, trim: true },
    passwordHash: { type: String, required: true },
    role: {
      type: String,
      enum: ["state_admin", "district_admin", "officer"],
      required: true,
    },
    designation: { type: String, required: true },
    district: { type: String, default: "All" },
    officerId: { type: mongoose.Schema.Types.ObjectId, ref: "Officer", default: null },
    active: { type: Boolean, default: true },
  },
  { timestamps: true }
);

export const Admin = mongoose.model("Admin", adminSchema);
