import { Complaint } from "../models/Complaint.js";
import { Officer } from "../models/Officer.js";

export const DISTRICT_COORDS = {
  Chennai: { lat: 13.0827, lng: 80.2707 },
  Tiruvallur: { lat: 13.1438, lng: 79.9089 },
  Madurai: { lat: 9.9252, lng: 78.1198 },
  Coimbatore: { lat: 11.0168, lng: 76.9558 },
  Thanjavur: { lat: 10.787, lng: 79.1378 },
  Salem: { lat: 11.6643, lng: 78.146 },
  Erode: { lat: 11.341, lng: 77.7172 },
  Tirunelveli: { lat: 8.7139, lng: 77.7567 },
  Dindigul: { lat: 10.3624, lng: 77.9695 },
  Tenkasi: { lat: 8.9594, lng: 77.3161 },
  Tiruchirappalli: { lat: 10.7905, lng: 78.7047 },
  Vellore: { lat: 12.9165, lng: 79.1325 },
  Villupuram: { lat: 11.9401, lng: 79.4861 },
};

const CATEGORY_DEPARTMENT_MAP = {
  Irrigation: "AGR-IRR",
  "Crop Disease": "AGR-PATH",
  "Fertilizer Shortage": "AGR-INP",
  "Fake Seed / Fertilizer": "AGR-ENF",
  Electricity: "AGR-PWR",
  "Crop Insurance": "AGR-INS",
  "Government Schemes": "AGR-SCH",
  Other: "AGR-GEN",
};

export function inferDepartmentCode(category) {
  return CATEGORY_DEPARTMENT_MAP[category] || "AGR-GEN";
}

export function suggestPriority(category, description = "") {
  const lower = description.toLowerCase();
  if (
    lower.includes("urgent") ||
    lower.includes("crop loss") ||
    lower.includes("flood") ||
    lower.includes("fake") ||
    lower.includes("wilt") ||
    category === "Fake Seed / Fertilizer"
  ) {
    return "Critical";
  }
  if (["Irrigation", "Crop Disease", "Electricity", "Fertilizer Shortage"].includes(category)) {
    return "High";
  }
  if (["Crop Insurance", "Government Schemes"].includes(category)) {
    return "Medium";
  }
  return "Low";
}

export function computeDueDate(priority, submittedAt = new Date()) {
  const hoursMap = { Critical: 24, High: 48, Medium: 72, Low: 120 };
  const hours = hoursMap[priority] || 72;
  return new Date(submittedAt.getTime() + hours * 3600 * 1000);
}

export function resolveCoordinates(district, latitude, longitude) {
  if (typeof latitude === "number" && typeof longitude === "number") {
    return {
      latitude,
      longitude,
      approxLatitude: latitude,
      approxLongitude: longitude,
      isExactGps: true,
    };
  }
  const base = DISTRICT_COORDS[district] || { lat: 11.1271, lng: 78.6569 };
  // Slight deterministic jitter (~1-2km) so multiple district complaints don't stack identically
  const jitterLat = ((Math.random() - 0.5) * 0.03);
  const jitterLng = ((Math.random() - 0.5) * 0.03);
  return {
    latitude: null,
    longitude: null,
    approxLatitude: Number((base.lat + jitterLat).toFixed(5)),
    approxLongitude: Number((base.lng + jitterLng).toFixed(5)),
    isExactGps: false,
  };
}

export async function recommendOfficers(complaint) {
  const activeOfficers = await Officer.find({ active: true }).lean();
  const pendingCounts = await Complaint.aggregate([
    { $match: { status: { $in: ["Assigned", "Under Investigation", "Escalated"] } } },
    { $group: { _id: "$assignedOfficerId", count: { $sum: 1 } } },
  ]);
  const loadMap = new Map(pendingCounts.map((p) => [String(p._id), p.count]));

  const scored = activeOfficers.map((off) => {
    let score = 0;
    const reasons = [];
    if (off.district.toLowerCase() === complaint.district.toLowerCase()) {
      score += 50;
      reasons.push("District match");
    }
    if (
      complaint.village &&
      off.assignedVillages?.some((v) => v.toLowerCase() === complaint.village.toLowerCase())
    ) {
      score += 30;
      reasons.push("Village jurisdiction");
    }
    if (off.specializations?.includes(complaint.category)) {
      score += 20;
      reasons.push("Category specialist");
    }
    if (off.availability === "Available") {
      score += 25;
      reasons.push("Available");
    } else if (off.availability === "Busy") {
      score += 5;
      reasons.push("Busy");
    } else {
      score -= 40;
      reasons.push(off.availability);
    }
    const pending = loadMap.get(String(off._id)) || 0;
    score -= pending * 5;

    return {
      ...off,
      pendingCount: pending,
      matchScore: score,
      reasons,
      eligible: off.availability === "Available" || off.availability === "Busy",
    };
  });

  scored.sort((a, b) => b.matchScore - a.matchScore);
  return scored;
}
