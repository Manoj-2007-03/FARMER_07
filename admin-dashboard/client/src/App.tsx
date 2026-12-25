import { useEffect, useState } from "react";
import { io } from "socket.io-client";
import { apiFetch } from "./api/client";
import { ComplaintDetailModal } from "./components/ComplaintDetailModal";
import { Layout, NavKey } from "./components/Layout";
import { ToastContainer, ToastItem } from "./components/Toast";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { ComplaintsPage } from "./pages/ComplaintsPage";
import { CropGuidesPage } from "./pages/CropGuidesPage";
import { LoginPage } from "./pages/LoginPage";
import { MapPage } from "./pages/MapPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { OfficersPage } from "./pages/OfficersPage";
import { OverviewPage } from "./pages/OverviewPage";
import { SettingsPage } from "./pages/SettingsPage";
import { NotificationItem } from "./types";

const NAV_STATUS_MAP: Partial<Record<NavKey, string>> = {
  new: "New",
  assigned: "Assigned",
  investigating: "Under Investigation",
  resolved: "Resolved",
  rejected: "Rejected",
};

function DashboardShell() {
  const { user, loading } = useAuth();
  const [activeNav, setActiveNav] = useState<NavKey>("overview");
  const [globalSearch, setGlobalSearch] = useState("");
  const [openComplaintId, setOpenComplaintId] = useState<string | null>(null);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [refreshTick, setRefreshTick] = useState(0);
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  function pushToast(title: string, message?: string, tone: "success" | "info" = "success") {
    const id = `${Date.now()}-${Math.random()}`;
    setToasts((prev) => [...prev.slice(-3), { id, title, message, tone }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4500);
  }

  async function loadNotifications() {
    if (!user) return;
    try {
      const res = await apiFetch<{ items: NotificationItem[]; unreadCount: number }>("/api/notifications");
      setNotifications(res.items);
      setUnreadCount(res.unreadCount);
    } catch {
      // ignore
    }
  }

  useEffect(() => {
    if (!user) return;
    loadNotifications();
    const socketUrl = import.meta.env.VITE_API_BASE_URL || "/";
    const socket = io(socketUrl, { transports: ["websocket", "polling"] });
    socket.on("notification:new", (n: NotificationItem) => {
      loadNotifications();
      pushToast(n?.title || "New Alert", n?.message, "info");
    });
    socket.on("complaint:new", () => setRefreshTick((t) => t + 1));
    socket.on("complaint:updated", () => setRefreshTick((t) => t + 1));
    return () => {
      socket.disconnect();
    };
  }, [user]);

  if (loading) {
    return <div className="min-h-screen flex items-center justify-center text-sm text-[#64748B]">Loading AgriGrievance Portal...</div>;
  }
  if (!user) {
    return <LoginPage />;
  }

  return (
    <Layout
      activeNav={activeNav}
      onSelectNav={setActiveNav}
      globalSearch={globalSearch}
      onGlobalSearchChange={setGlobalSearch}
      unreadCount={unreadCount}
    >
      {activeNav === "overview" && <OverviewPage key={refreshTick} onOpenComplaint={setOpenComplaintId} />}
      {(activeNav === "all" || NAV_STATUS_MAP[activeNav]) && (
        <ComplaintsPage
          fixedStatus={NAV_STATUS_MAP[activeNav]}
          globalSearch={globalSearch}
          onOpenComplaint={setOpenComplaintId}
          refreshTick={refreshTick}
          onToast={(title, msg) => pushToast(title, msg)}
        />
      )}
      {activeNav === "map" && <MapPage onOpenComplaint={setOpenComplaintId} />}
      {activeNav === "officers" && <OfficersPage />}
      {activeNav === "analytics" && <AnalyticsPage />}
      {activeNav === "crop_guides" && <CropGuidesPage />}
      {activeNav === "notifications" && (
        <NotificationsPage
          notifications={notifications}
          onRefresh={loadNotifications}
          onOpenComplaint={setOpenComplaintId}
        />
      )}
      {activeNav === "settings" && <SettingsPage />}

      {openComplaintId && (
        <ComplaintDetailModal
          complaintId={openComplaintId}
          onClose={() => setOpenComplaintId(null)}
          onUpdated={() => {
            setRefreshTick((t) => t + 1);
            loadNotifications();
            pushToast("Complaint Updated", `${openComplaintId} changes persisted to database.`);
          }}
        />
      )}

      <ToastContainer toasts={toasts} onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))} />
    </Layout>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <DashboardShell />
    </AuthProvider>
  );
}
