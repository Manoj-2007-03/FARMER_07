import mongoose from "mongoose";

const menuItemSchema = new mongoose.Schema(
  {
    id: { type: String, required: true },
    en: { type: String, required: true },
    ta: { type: String, required: true },
    enabled: { type: Boolean, default: true },
  },
  { _id: false }
);

const botConfigSchema = new mongoose.Schema(
  {
    key: { type: String, default: "default", unique: true },
    categories: [menuItemSchema],
    features: [menuItemSchema],
  },
  { timestamps: true }
);

export const BotConfig = mongoose.model("BotConfig", botConfigSchema);
