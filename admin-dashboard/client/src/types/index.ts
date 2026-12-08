export type Role = "state_admin" | "district_admin" | "officer";

export interface AdminUser {
  id: string;
  name: string;
  email: string;
  role: Role;
  designation: string;
  district: string;
  officerId?: string | null;
}

export type ComplaintStatus =
  | "New"
  | "Pending Review"
  | "Assigned"
  | "Under Investigation"
  | "Resolved"
  | "Rejected"
  | "Escalated";

export type PriorityLevel = "Critical" | "High" | "Medium" | "Low";

export interface Complaint {
  _id: string;
  complaintId: string;
  farmerName: string;
  phoneNumber: string;
  category: string;
  description: string;
  district: string;
  village: string;
  latitude: number | null;
  longitude: number | null;
  approxLatitude: number | null;
  approxLongitude: number | null;
  isExactGps: boolean;
  images: string[];
  priority: PriorityLevel;
  suggestedPriority: PriorityLevel;
  status: ComplaintStatus;
  assignedOfficerId: string | null;
  assignedOfficerName: string;
  departmentCode: string;
  adminNotes: string;
  investigationRemarks: string;
  resolutionDetails: string;
  rejectionReason: string;
  source: "whatsapp_live" | "demo_seed";
  submittedAt: string;
  dueAt: string;
  resolvedAt: string | null;
  isOverdue: boolean;
}

export interface HistoryItem {
  _id: string;
  complaintId: string;
  action: string;
  fromStatus: string;
  toStatus: string;
  actorName: string;
  actorRole: string;
  remarks: string;
  createdAt: string;
}

export interface Officer {
  _id: string;
  name: string;
  employeeId: string;
  designation: string;
  department: string;
  district: string;
  assignedVillages: string[];
  specializations: string[];
  phone: string;
  email: string;
  availability: "Available" | "Busy" | "Unavailable" | "On Leave";
  active: boolean;
  assignedCount?: number;
  resolvedCount?: number;
  pendingCount?: number;
  matchScore?: number;
  reasons?: string[];
  eligible?: boolean;
}

export interface NotificationItem {
  _id: string;
  type: string;
  title: string;
  message: string;
  complaintId: string;
  district: string;
  read: boolean;
  createdAt: string;
}
