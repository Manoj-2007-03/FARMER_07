import bcrypt from "bcryptjs";
import { Admin } from "../models/Admin.js";
import { Complaint } from "../models/Complaint.js";
import { ComplaintHistory } from "../models/ComplaintHistory.js";
import { Department, Jurisdiction } from "../models/Department.js";
import { Notification } from "../models/Notification.js";
import { Officer } from "../models/Officer.js";
import { computeDueDate, DISTRICT_COORDS, inferDepartmentCode } from "./assignment.js";

export async function seedDatabaseIfEmpty() {
  const adminCount = await Admin.countDocuments();
  if (adminCount > 0) return;

  const passwordHash = await bcrypt.hash("Admin@2026", 10);

  const departments = await Department.insertMany([
    {
      code: "AGR-IRR",
      name: "Directorate of Agricultural Engineering & Irrigation",
      district: "Tiruvallur",
      officeAddress: "Collectorate Campus, Tiruvallur 602001",
      latitude: 13.1438,
      longitude: 79.9089,
      headName: "Dr. R. Subramanian",
      contactPhone: "044-27661234",
    },
    {
      code: "AGR-PATH",
      name: "Plant Protection & Crop Disease Wing",
      district: "Madurai",
      officeAddress: "Tallakulam Agri Complex, Madurai 625002",
      latitude: 9.9352,
      longitude: 78.1328,
      headName: "K. Meenakshi",
      contactPhone: "0452-2531122",
    },
    {
      code: "AGR-INP",
      name: "Fertilizer & Seed Quality Control Division",
      district: "Thanjavur",
      officeAddress: "Court Road, Thanjavur 613001",
      latitude: 10.787,
      longitude: 79.1378,
      headName: "S. Rajendran",
      contactPhone: "04362-230455",
    },
    {
      code: "AGR-INS",
      name: "Crop Insurance & PMFBY Cell",
      district: "Coimbatore",
      officeAddress: "TNAU Lawley Road, Coimbatore 641003",
      latitude: 11.0122,
      longitude: 76.9355,
      headName: "V. Priya",
      contactPhone: "0422-2431888",
    },
  ]);

  await Jurisdiction.insertMany([
    {
      district: "Tiruvallur",
      block: "Poonamallee",
      villages: ["Nemam", "Kuthambakkam", "Soranjeri"],
      departmentCode: "AGR-IRR",
      latitude: 13.0473,
      longitude: 80.0945,
    },
    {
      district: "Madurai",
      block: "Melur",
      villages: ["Keelavalavu", "Karungalakudi", "Vellalur"],
      departmentCode: "AGR-PATH",
      latitude: 10.0315,
      longitude: 78.3396,
    },
    {
      district: "Thanjavur",
      block: "Orathanadu",
      villages: ["Pappanadu", "Kannanthangudi", "Thekkur"],
      departmentCode: "AGR-INP",
      latitude: 10.6209,
      longitude: 79.2547,
    },
  ]);

  const officers = await Officer.insertMany([
    {
      name: "Dr. Aravind Kumar",
      employeeId: "AO-TN-1042",
      designation: "Assistant Director of Agriculture",
      department: "Plant Protection & Crop Disease Wing",
      district: "Madurai",
      assignedVillages: ["Keelavalavu", "Karungalakudi", "Vellalur", "Alanganallur"],
      specializations: ["Crop Disease", "Fake Seed / Fertilizer"],
      phone: "+91-9842101042",
      email: "aravind.ao@tnagri.gov.in",
      availability: "Available",
      active: true,
    },
    {
      name: "S. Kavitha",
      employeeId: "AO-TN-1088",
      designation: "Agricultural Officer (Irrigation)",
      department: "Agricultural Engineering & Irrigation",
      district: "Tiruvallur",
      assignedVillages: ["Nemam", "Kuthambakkam", "Avadi", "Gummidipoondi"],
      specializations: ["Irrigation", "Electricity"],
      phone: "+91-9840201088",
      email: "kavitha.ao@tnagri.gov.in",
      availability: "Available",
      active: true,
    },
    {
      name: "M. Senthil Nathan",
      employeeId: "AO-TN-1105",
      designation: "Seed & Fertilizer Inspector",
      department: "Fertilizer & Seed Quality Control",
      district: "Thanjavur",
      assignedVillages: ["Pappanadu", "Orathanadu", "Kumbakonam"],
      specializations: ["Fertilizer Shortage", "Fake Seed / Fertilizer"],
      phone: "+91-9443101105",
      email: "senthil.ao@tnagri.gov.in",
      availability: "Busy",
      active: true,
    },
    {
      name: "R. Divya Bharathi",
      employeeId: "AO-TN-1131",
      designation: "Agricultural Officer (Schemes)",
      department: "Crop Insurance & PMFBY Cell",
      district: "Coimbatore",
      assignedVillages: ["Pollachi", "Kinathukadavu", "Sulur"],
      specializations: ["Crop Insurance", "Government Schemes"],
      phone: "+91-9894001131",
      email: "divya.ao@tnagri.gov.in",
      availability: "Available",
      active: true,
    },
    {
      name: "P. Muruganandam",
      employeeId: "AO-TN-1174",
      designation: "Block Agriculture Officer",
      department: "Directorate of Agriculture",
      district: "Salem",
      assignedVillages: ["Attur", "Omalur", "Mettur"],
      specializations: ["Irrigation", "Crop Disease", "Other"],
      phone: "+91-9442501174",
      email: "murugan.ao@tnagri.gov.in",
      availability: "Available",
      active: true,
    },
    {
      name: "K. Lakshmi Narayanan",
      employeeId: "AO-TN-1199",
      designation: "Agricultural Officer",
      department: "Directorate of Agriculture",
      district: "Erode",
      assignedVillages: ["Gobichettipalayam", "Bhavani", "Sathyamangalam"],
      specializations: ["Irrigation", "Fertilizer Shortage"],
      phone: "+91-9842701199",
      email: "lakshmi.ao@tnagri.gov.in",
      availability: "On Leave",
      active: true,
    },
    {
      name: "T. Vigneshwaran",
      employeeId: "AO-TN-1215",
      designation: "Assistant Agricultural Officer",
      department: "Directorate of Agriculture",
      district: "Tenkasi",
      assignedVillages: ["Alangulam", "Sankarankovil", "Shencottai"],
      specializations: ["Crop Disease", "Electricity"],
      phone: "+91-9486101215",
      email: "vignesh.ao@tnagri.gov.in",
      availability: "Available",
      active: true,
    },
  ]);

  await Admin.insertMany([
    {
      name: "Dr. K. Anandraj, IAS",
      email: "state.admin@tnagri.gov.in",
      passwordHash,
      role: "state_admin",
      designation: "State Grievance Commissioner",
      district: "All",
    },
    {
      name: "N. Selvaganapathy",
      email: "madurai.admin@tnagri.gov.in",
      passwordHash,
      role: "district_admin",
      designation: "Joint Director of Agriculture (Madurai)",
      district: "Madurai",
    },
    {
      name: "Dr. Aravind Kumar",
      email: "aravind.ao@tnagri.gov.in",
      passwordHash,
      role: "officer",
      designation: "Assistant Director of Agriculture",
      district: "Madurai",
      officerId: officers[0]._id,
    },
  ]);

  const now = new Date();
  const daysAgo = (d) => new Date(now.getTime() - d * 86400 * 1000);

  const demoComplaints = [
    {
      complaintId: "AGR-2026-00125",
      farmerName: "Karthikeyan M",
      phoneNumber: "+91-9876543210",
      category: "Irrigation",
      description: "Canal water supply has not reached tail-end paddy fields in Nemam for 9 days.",
      district: "Tiruvallur",
      village: "Nemam",
      latitude: 13.0672,
      longitude: 80.0431,
      isExactGps: true,
      priority: "High",
      suggestedPriority: "High",
      status: "New",
      submittedAt: daysAgo(0.2),
    },
    {
      complaintId: "AGR-2026-00124",
      farmerName: "Meenakshi Sundaram",
      phoneNumber: "+91-9443219876",
      category: "Crop Disease",
      description: "Severe bacterial leaf blight spreading across 4 acres of Samba paddy in Keelavalavu.",
      district: "Madurai",
      village: "Keelavalavu",
      latitude: 10.0561,
      longitude: 78.3688,
      isExactGps: true,
      priority: "Critical",
      suggestedPriority: "Critical",
      status: "Assigned",
      assignedOfficerId: officers[0]._id,
      assignedOfficerName: officers[0].name,
      submittedAt: daysAgo(1.2),
    },
    {
      complaintId: "AGR-2026-00123",
      farmerName: "Ramasamy P",
      phoneNumber: "+91-9789012345",
      category: "Fake Seed / Fertilizer",
      description: "Suspected counterfeit urea bags sold near Orathanadu cooperative depot; low germination.",
      district: "Thanjavur",
      village: "Pappanadu",
      priority: "Critical",
      suggestedPriority: "Critical",
      status: "Escalated",
      assignedOfficerId: officers[2]._id,
      assignedOfficerName: officers[2].name,
      submittedAt: daysAgo(3.1),
      isOverdue: true,
    },
    {
      complaintId: "AGR-2026-00122",
      farmerName: "Velmurugan K",
      phoneNumber: "+91-9842211223",
      category: "Fertilizer Shortage",
      description: "DAP fertilizer stock unavailable at Pollachi PACCS for 2 weeks during sowing.",
      district: "Coimbatore",
      village: "Pollachi",
      priority: "High",
      suggestedPriority: "High",
      status: "Under Investigation",
      assignedOfficerId: officers[3]._id,
      assignedOfficerName: officers[3].name,
      investigationRemarks: "Stock verification initiated with District Cooperative Registrar.",
      submittedAt: daysAgo(2.0),
    },
    {
      complaintId: "AGR-2026-00121",
      farmerName: "Selvi Natarajan",
      phoneNumber: "+91-9442012399",
      category: "Electricity",
      description: "Three-phase agricultural feeder tripping every 2 hours in Attur block.",
      district: "Salem",
      village: "Attur",
      priority: "High",
      suggestedPriority: "High",
      status: "Pending Review",
      submittedAt: daysAgo(2.5),
      isOverdue: true,
    },
    {
      complaintId: "AGR-2026-00120",
      farmerName: "Balasubramanian R",
      phoneNumber: "+91-9865432100",
      category: "Crop Insurance",
      description: "PMFBY claim settlement pending for Kharif maize drought loss despite CCE report.",
      district: "Coimbatore",
      village: "Sulur",
      priority: "Medium",
      suggestedPriority: "Medium",
      status: "Resolved",
      assignedOfficerId: officers[3]._id,
      assignedOfficerName: officers[3].name,
      resolutionDetails: "Verified CCE data with insurance nodal officer; ₹28,400 claim approved.",
      submittedAt: daysAgo(6),
      resolvedAt: daysAgo(1.5),
    },
    {
      complaintId: "AGR-2026-00119",
      farmerName: "Ponnusamy G",
      phoneNumber: "+91-9486554433",
      category: "Government Schemes",
      description: "PM-KISAN e-KYC verified in taluk office but 18th installment not credited.",
      district: "Tenkasi",
      village: "Alangulam",
      priority: "Medium",
      suggestedPriority: "Medium",
      status: "Resolved",
      assignedOfficerId: officers[6]._id,
      assignedOfficerName: officers[6].name,
      resolutionDetails: "NPCI Aadhaar mapper refreshed; installment queued for DBT batch.",
      submittedAt: daysAgo(8),
      resolvedAt: daysAgo(4),
    },
    {
      complaintId: "AGR-2026-00118",
      farmerName: "Anbazhagan S",
      phoneNumber: "+91-9843112200",
      category: "Irrigation",
      description: "Drip lateral subsidy inspection completed 40 days ago, subsidy release awaited.",
      district: "Erode",
      village: "Gobichettipalayam",
      priority: "Medium",
      suggestedPriority: "Medium",
      status: "Resolved",
      assignedOfficerId: officers[5]._id,
      assignedOfficerName: officers[5].name,
      resolutionDetails: "Geo-tagged inspection uploaded to PMKSY portal and subsidy disbursed.",
      submittedAt: daysAgo(11),
      resolvedAt: daysAgo(5),
    },
    {
      complaintId: "AGR-2026-00117",
      farmerName: "Thangavel V",
      phoneNumber: "+91-9788001122",
      category: "Other",
      description: "Duplicate subsidy application submitted for non-agricultural residential plot.",
      district: "Madurai",
      village: "Vellalur",
      priority: "Low",
      suggestedPriority: "Low",
      status: "Rejected",
      assignedOfficerId: officers[0]._id,
      assignedOfficerName: officers[0].name,
      rejectionReason: "Land parcel classified as residential patta; ineligible under agricultural scheme.",
      submittedAt: daysAgo(9),
      resolvedAt: daysAgo(7),
    },
    {
      complaintId: "AGR-2026-00116",
      farmerName: "Marimuthu C",
      phoneNumber: "+91-9443998877",
      category: "Crop Disease",
      description: "Coconut rugose spiraling whitefly infestation reported across 12 groves.",
      district: "Thanjavur",
      village: "Kannanthangudi",
      priority: "High",
      suggestedPriority: "High",
      status: "New",
      submittedAt: daysAgo(0.5),
    },
  ];

  const complaintDocs = demoComplaints.map((c) => {
    const base = DISTRICT_COORDS[c.district] || { lat: 11.1271, lng: 78.6569 };
    const dueAt = computeDueDate(c.priority, c.submittedAt);
    const overdue = c.isOverdue || (!["Resolved", "Rejected"].includes(c.status) && dueAt < now);
    return {
      ...c,
      approxLatitude: c.latitude ?? Number((base.lat + (Math.random() - 0.5) * 0.025).toFixed(5)),
      approxLongitude: c.longitude ?? Number((base.lng + (Math.random() - 0.5) * 0.025).toFixed(5)),
      isExactGps: Boolean(c.isExactGps),
      departmentCode: inferDepartmentCode(c.category),
      source: "demo_seed",
      dueAt,
      isOverdue: overdue,
    };
  });

  await Complaint.insertMany(complaintDocs);

  const historyDocs = [];
  for (const c of complaintDocs) {
    historyDocs.push({
      complaintId: c.complaintId,
      action: "Complaint Registered",
      fromStatus: "",
      toStatus: "New",
      actorName: "WhatsApp Farmer Helpline Bot (Demo Seed)",
      actorRole: "system",
      remarks: `Submitted via WhatsApp (${c.district} / ${c.village})`,
      createdAt: c.submittedAt,
    });
    if (c.assignedOfficerName && c.assignedOfficerName !== "Unassigned") {
      historyDocs.push({
        complaintId: c.complaintId,
        action: "Officer Assigned",
        fromStatus: "New",
        toStatus: "Assigned",
        actorName: "Dr. K. Anandraj, IAS",
        actorRole: "state_admin",
        remarks: `Assigned to ${c.assignedOfficerName}`,
        createdAt: new Date(c.submittedAt.getTime() + 3600 * 1000),
      });
    }
    if (c.status === "Resolved" && c.resolvedAt) {
      historyDocs.push({
        complaintId: c.complaintId,
        action: "Complaint Resolved",
        fromStatus: "Under Investigation",
        toStatus: "Resolved",
        actorName: c.assignedOfficerName,
        actorRole: "officer",
        remarks: c.resolutionDetails,
        createdAt: c.resolvedAt,
      });
    }
  }
  await ComplaintHistory.insertMany(historyDocs);

  await Notification.insertMany([
    {
      type: "critical_complaint",
      title: "Critical Complaint: AGR-2026-00124",
      message: "Severe bacterial leaf blight reported in Keelavalavu, Madurai.",
      complaintId: "AGR-2026-00124",
      district: "Madurai",
      read: false,
    },
    {
      type: "complaint_overdue",
      title: "SLA Overdue: AGR-2026-00123",
      message: "Fake fertilizer complaint in Thanjavur exceeded 48h SLA and was escalated.",
      complaintId: "AGR-2026-00123",
      district: "Thanjavur",
      read: false,
    },
    {
      type: "new_complaint",
      title: "New Irrigation Complaint: AGR-2026-00125",
      message: "Canal supply disruption reported in Nemam, Tiruvallur.",
      complaintId: "AGR-2026-00125",
      district: "Tiruvallur",
      read: false,
    },
    {
      type: "officer_unavailable",
      title: "Officer On Leave: K. Lakshmi Narayanan",
      message: "Erode district officer is marked On Leave; route new cases to supervisor.",
      district: "Erode",
      read: true,
    },
  ]);

  console.log(`Seeded demo database (${departments.length} depts, ${officers.length} officers, ${complaintDocs.length} complaints)`);
}
