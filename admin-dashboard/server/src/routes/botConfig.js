import express from "express";
import { requireAuth, requireRole } from "../middleware/auth.js";
import { BotConfig } from "../models/BotConfig.js";

const router = express.Router();

const DEFAULT_CATEGORIES = [
  { id: "cat_disease", en: "Crop Disease / Infection", ta: "பயிர் நோய் / தொற்று", enabled: true },
  { id: "cat_pest", en: "Pest Attack", ta: "பூச்சி தாக்குதல்", enabled: true },
  { id: "cat_fertilizer", en: "Fertilizer / Nutrient", ta: "உரம் / சத்து குறைபாடு", enabled: true },
  { id: "cat_seed", en: "Seed Quality Issues", ta: "விதை தரம் பிரச்சினை", enabled: true },
  { id: "cat_irrigation", en: "Irrigation / Water", ta: "பாசனம் / தண்ணீர் பிரச்சினை", enabled: true },
  { id: "cat_market", en: "Market / Selling", ta: "சந்தை / விற்பனை பிரச்சினை", enabled: true },
  { id: "cat_scheme", en: "Schemes / Subsidy", ta: "அரசு திட்டம் / மானியம்", enabled: true },
  { id: "cat_other", en: "Other / Custom", ta: "மற்றவை / தனிப்பயன் புகார்", enabled: true },
];

const DEFAULT_FEATURES = [
  { id: "feat_1", en: "Plant Disease Analysis", ta: "பயிர் நோய் பகுப்பாய்வு", enabled: true },
  { id: "feat_2", en: "Crop Encyclopedia", ta: "பயிர் களஞ்சியம்", enabled: true },
  { id: "feat_3", en: "Market Price & Predict", ta: "சந்தை விலை & கணிப்பு", enabled: true },
  { id: "feat_4", en: "Weather Forecast", ta: "வானிலை முன்னறிவிப்பு", enabled: true },
  { id: "feat_5", en: "Farmer Community", ta: "விவசாயிகள் சமூகம்", enabled: true },
  { id: "feat_6", en: "Govt Schemes & Subsidy", ta: "அரசு திட்டங்கள் & மானியம்", enabled: true },
  { id: "feat_7", en: "IoT Soil Analysis", ta: "IoT மண் பரிசோதனை", enabled: true },
  { id: "feat_8", en: "Fuel Price Info", ta: "எரிபொருள் விலை தகவல்", enabled: true },
];

async function ensureConfig() {
  let doc = await BotConfig.findOne({ key: "default" });
  if (!doc) {
    doc = await BotConfig.create({
      key: "default",
      categories: DEFAULT_CATEGORIES,
      features: DEFAULT_FEATURES,
    });
  }
  return doc;
}

// Public read for the local Python WhatsApp bot
router.get("/", async (_req, res) => {
  const doc = await ensureConfig();
  return res.json({ categories: doc.categories, features: doc.features });
});

router.put("/", requireAuth, requireRole("state_admin", "district_admin"), async (req, res) => {
  const { categories, features } = req.body || {};
  const doc = await ensureConfig();
  if (Array.isArray(categories)) doc.categories = categories;
  if (Array.isArray(features)) doc.features = features;
  await doc.save();
  return res.json({ categories: doc.categories, features: doc.features });
});

export default router;
