import bcrypt from "bcryptjs";
import express from "express";
import { Admin } from "../models/Admin.js";
import { requireAuth, signToken } from "../middleware/auth.js";

const router = express.Router();

router.post("/login", async (req, res) => {
  try {
    const { email, password } = req.body || {};
    if (!email || !password) {
      return res.status(400).json({ error: "Email and password are required" });
    }
    const admin = await Admin.findOne({ email: String(email).toLowerCase().trim(), active: true });
    if (!admin) {
      return res.status(401).json({ error: "Invalid credentials" });
    }
    const ok = await bcrypt.compare(String(password), admin.passwordHash);
    if (!ok) {
      return res.status(401).json({ error: "Invalid credentials" });
    }
    const token = signToken(admin);
    return res.json({
      token,
      user: {
        id: admin._id.toString(),
        name: admin.name,
        email: admin.email,
        role: admin.role,
        designation: admin.designation,
        district: admin.district,
        officerId: admin.officerId ? admin.officerId.toString() : null,
      },
    });
  } catch (err) {
    return res.status(500).json({ error: "Login failed" });
  }
});

router.get("/me", requireAuth, (req, res) => {
  return res.json({ user: req.user });
});

router.post("/logout", requireAuth, (_req, res) => {
  return res.json({ ok: true });
});

export default router;
