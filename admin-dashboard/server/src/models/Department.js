import mongoose from "mongoose";

const departmentSchema = new mongoose.Schema(
  {
    code: { type: String, required: true, unique: true },
    name: { type: String, required: true },
    district: { type: String, required: true },
    officeAddress: { type: String, required: true },
    latitude: { type: Number, required: true },
    longitude: { type: Number, required: true },
    headName: { type: String, default: "" },
    contactPhone: { type: String, default: "" },
  },
  { timestamps: true }
);

export const Department = mongoose.model("Department", departmentSchema);

const jurisdictionSchema = new mongoose.Schema(
  {
    district: { type: String, required: true, index: true },
    block: { type: String, required: true },
    villages: [{ type: String }],
    departmentCode: { type: String, required: true },
    latitude: { type: Number, required: true },
    longitude: { type: Number, required: true },
  },
  { timestamps: true }
);

export const Jurisdiction = mongoose.model("Jurisdiction", jurisdictionSchema);
