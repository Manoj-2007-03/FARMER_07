import http from "node:http";
import cors from "cors";
import dotenv from "dotenv";
import express from "express";
import rateLimit from "express-rate-limit";
import helmet from "helmet";
import mongoose from "mongoose";
import { Server as SocketIOServer } from "socket.io";

import analyticsRoutes from "./routes/analytics.js";
import authRoutes from "./routes/auth.js";
import botConfigRoutes from "./routes/botConfig.js";
import complaintRoutes from "./routes/complaints.js";
import integrationRoutes from "./routes/integrations.js";
import notificationRoutes from "./routes/notifications.js";
import officerRoutes from "./routes/officers.js";
import { seedDatabaseIfEmpty } from "./services/seed.js";

dotenv.config();

const app = express();
const server = http.createServer(app);
const io = new SocketIOServer(server, {
  cors: {
    origin: process.env.CLIENT_ORIGIN || "http://localhost:5173",
    methods: ["GET", "POST", "PATCH"],
  },
});
app.set("io", io);

app.use(helmet({ crossOriginResourcePolicy: false }));
app.use(cors({ origin: process.env.CLIENT_ORIGIN || "http://localhost:5173", credentials: true }));
app.use(
  express.json({
    limit: "5mb",
    verify: (req, _res, buf) => {
      req.rawBody = buf;
    },
  })
);

const apiLimiter = rateLimit({
  windowMs: 60 * 1000,
  max: 300,
  standardHeaders: true,
  legacyHeaders: false,
});
app.use("/api", apiLimiter);

app.get("/api/health", (_req, res) => {
  res.json({
    status: "healthy",
    service: "Agriculture Department Admin Grievance Server",
    mongoConnected: mongoose.connection.readyState === 1,
    demoMode: process.env.DEMO_MODE === "true",
  });
});

app.use("/api/auth", authRoutes);
app.use("/api/complaints", complaintRoutes);
app.use("/api/officers", officerRoutes);
app.use("/api/analytics", analyticsRoutes);
app.use("/api/notifications", notificationRoutes);
app.use("/api/integrations", integrationRoutes);
app.use("/api/bot-config", botConfigRoutes);

const PORT = Number(process.env.PORT) || 5000;
const MONGO_URI = process.env.MONGODB_URI || "mongodb://127.0.0.1:27017/agriculture_grievance_db";

async function start() {
  await mongoose.connect(MONGO_URI);
  await seedDatabaseIfEmpty();
  server.listen(PORT, () => {
    console.log(`Agriculture Admin Server running on http://127.0.0.1:${PORT}`);
  });
}

start().catch((err) => {
  console.error("Failed to start server:", err);
  process.exit(1);
});
