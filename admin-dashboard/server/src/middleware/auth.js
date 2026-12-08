import jwt from "jsonwebtoken";

const JWT_SECRET = () => process.env.JWT_SECRET || "agri-dept-admin-jwt-secret-2026-change-in-prod";

export function signToken(admin) {
  return jwt.sign(
    {
      sub: admin._id.toString(),
      name: admin.name,
      email: admin.email,
      role: admin.role,
      designation: admin.designation,
      district: admin.district,
      officerId: admin.officerId ? admin.officerId.toString() : null,
    },
    JWT_SECRET(),
    { expiresIn: "12h" }
  );
}

export function requireAuth(req, res, next) {
  const auth = req.headers.authorization || "";
  const token = auth.startsWith("Bearer ") ? auth.slice(7) : null;
  if (!token) {
    return res.status(401).json({ error: "Authentication required" });
  }
  try {
    req.user = jwt.verify(token, JWT_SECRET());
    return next();
  } catch {
    return res.status(401).json({ error: "Invalid or expired session" });
  }
}

export function requireRole(...roles) {
  return (req, res, next) => {
    if (!req.user || !roles.includes(req.user.role)) {
      return res.status(403).json({ error: "Insufficient administrative privileges" });
    }
    return next();
  };
}

export function applyJurisdictionFilter(user, baseFilter = {}) {
  const filter = { ...baseFilter };
  if (user.role === "district_admin" && user.district && user.district !== "All") {
    filter.district = user.district;
  } else if (user.role === "officer" && user.officerId) {
    filter.assignedOfficerId = user.officerId;
  }
  return filter;
}
