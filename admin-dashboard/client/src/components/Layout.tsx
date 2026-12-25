import React, { useState } from "react";
import {
  BarChart3,
  Bell,
  CheckCircle2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  FileText,
  FolderPlus,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Search,
  Settings,
  ShieldCheck,
  Sprout,
  UserCheck,
  Users,
  X,
  XCircle,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export type NavKey =
  | "overview"
  | "all"
  | "new"
  | "assigned"
  | "investigating"
  | "resolved"
  | "rejected"
  | "map"
  | "officers"
  | "analytics"
  | "crop_guides"
  | "notifications"
  | "settings";

interface NavItem {
  key: NavKey;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const NAV_GROUPS: { title: string; items: NavItem[] }[] = [
  {
    title: "Command",
    items: [{ key: "overview", label: "Dashboard Overview", icon: LayoutDashboard }],
  },
  {
    title: "Grievance Queue",
    items: [
      { key: "all", label: "All Complaints", icon: FileText },
      { key: "new", label: "New Complaints", icon: FolderPlus },
      { key: "assigned", label: "Assigned Complaints", icon: UserCheck },
      { key: "investigating", label: "Under Investigation", icon: Search },
      { key: "resolved", label: "Resolved Complaints", icon: CheckCircle2 },
      { key: "rejected", label: "Rejected Complaints", icon: XCircle },
    ],
  },
  {
    title: "Operations & Field",
    items: [
      { key: "map", label: "Geographic Complaint Map", icon: MapPin },
      { key: "officers", label: "Agriculture Officers", icon: Users },
      { key: "analytics", label: "Reports & Analytics", icon: BarChart3 },
      { key: "crop_guides", label: "Crop Guides (SCCGS)", icon: Sprout },
    ],
  },
  {
    title: "System",
    items: [
      { key: "notifications", label: "Notifications", icon: Bell },
      { key: "settings", label: "Settings", icon: Settings },
    ],
  },
];

const ALL_NAV_ITEMS = NAV_GROUPS.flatMap((g) => g.items);

interface LayoutProps {
  activeNav: NavKey;
  onSelectNav: (key: NavKey) => void;
  globalSearch: string;
  onGlobalSearchChange: (val: string) => void;
  unreadCount: number;
  children: React.ReactNode;
}

export function Layout({
  activeNav,
  onSelectNav,
  globalSearch,
  onGlobalSearchChange,
  unreadCount,
  children,
}: LayoutProps) {
  const { user, logout } = useAuth();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  const activeTitle = ALL_NAV_ITEMS.find((i) => i.key === activeNav)?.label || "Dashboard Overview";
  const initials = (user?.name || "AD")
    .split(" ")
    .filter((w) => w.length > 0 && w[0] === w[0].toUpperCase())
    .slice(0, 2)
    .map((w) => w[0])
    .join("") || "AG";

  const sidebarContent = (
    <div className="flex flex-col h-full bg-white border-r border-slate-200/90 select-none">
      {/* Brand Header */}
      <div className="h-16 flex items-center justify-between px-4 border-b border-slate-200/80">
        <div className="flex items-center gap-3 overflow-hidden">
          <div className="w-9 h-9 rounded-xl bg-[#14532D] text-white flex items-center justify-center shrink-0 shadow-sm ring-1 ring-emerald-900/10">
            <Sprout className="w-5 h-5 text-emerald-300" />
          </div>
          {!collapsed && (
            <div className="leading-tight truncate">
              <div className="font-display text-sm font-bold text-[#0F172A] tracking-tight truncate">
                AgriGrievance
              </div>
              <div className="text-[11px] font-medium text-[#64748B] truncate">
                Dept. of Agriculture
              </div>
            </div>
          )}
        </div>
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="hidden lg:flex p-1.5 rounded-lg text-[#94A3B8] hover:text-[#0F172A] hover:bg-[#F1F5F9] transition-colors"
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden p-1.5 rounded-lg text-[#64748B] hover:bg-[#F1F5F9]"
          aria-label="Close navigation"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Grouped Navigation */}
      <nav className="flex-1 overflow-y-auto py-4 px-3 space-y-5" aria-label="Primary Navigation">
        {NAV_GROUPS.map((group) => (
          <div key={group.title} className="space-y-1">
            {!collapsed && (
              <div className="px-2.5 pb-1 text-[10px] font-semibold uppercase tracking-wider text-[#94A3B8]">
                {group.title}
              </div>
            )}
            {group.items.map((item) => {
              const Icon = item.icon;
              const active = activeNav === item.key;
              return (
                <button
                  key={item.key}
                  onClick={() => {
                    onSelectNav(item.key);
                    setMobileOpen(false);
                  }}
                  className={`group relative w-full flex items-center gap-3 px-2.5 py-2 rounded-lg text-[13px] font-medium transition-all duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500/40 ${
                    active
                      ? "bg-[#14532D]/[0.07] text-[#14532D] font-semibold"
                      : "text-[#64748B] hover:bg-[#F1F5F9] hover:text-[#0F172A]"
                  }`}
                  title={collapsed ? item.label : undefined}
                >
                  {active && (
                    <span className="absolute left-0 top-1.5 bottom-1.5 w-1 rounded-r-full bg-[#14532D]" />
                  )}
                  <Icon
                    className={`w-4 h-4 shrink-0 transition-colors ${
                      active ? "text-[#15803D]" : "text-[#94A3B8] group-hover:text-[#64748B]"
                    }`}
                  />
                  {!collapsed && <span className="truncate">{item.label}</span>}
                  {!collapsed && item.key === "notifications" && unreadCount > 0 && (
                    <span className="ml-auto bg-rose-600 text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full tabular-nums">
                      {unreadCount}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        ))}
      </nav>

      {/* Jurisdiction Footer */}
      {!collapsed && (
        <div className="p-3.5 border-t border-slate-200/80 bg-[#F8FAFC]">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-[#15803D] shrink-0" />
            <div className="min-w-0">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#94A3B8]">
                Active Jurisdiction
              </div>
              <div className="text-xs font-semibold text-[#0F172A] truncate">
                {user?.district === "All" ? "Statewide (All Districts)" : `${user?.district} District`}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F8FAFC] text-[#0F172A]">
      {/* Desktop Sidebar */}
      <aside className={`hidden lg:block shrink-0 transition-all duration-200 ${collapsed ? "w-[72px]" : "w-64"}`}>
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-[1px]" onClick={() => setMobileOpen(false)} />
          <div className="relative w-64 max-w-full h-full z-10 shadow-xl">{sidebarContent}</div>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 h-16 bg-white/90 backdrop-blur-md border-b border-slate-200/80 px-4 lg:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg text-[#64748B] hover:bg-[#F1F5F9]"
              aria-label="Open navigation"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <div className="text-[11px] font-medium text-[#94A3B8] hidden sm:flex items-center gap-1.5">
                <span>Agriculture Department</span>
                <span>/</span>
                <span>Grievance Portal</span>
                <span>/</span>
                <span className="text-[#64748B]">{activeTitle}</span>
              </div>
              <h1 className="font-display text-base sm:text-lg font-bold text-[#0F172A] tracking-tight truncate">
                {activeTitle}
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-2.5 sm:gap-3">
            {/* Global Search */}
            <div className="relative hidden md:block w-64 lg:w-72">
              <Search className="w-4 h-4 text-[#94A3B8] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={globalSearch}
                onChange={(e) => {
                  onGlobalSearchChange(e.target.value);
                  if (e.target.value && activeNav === "overview") onSelectNav("all");
                }}
                placeholder="Search complaint ID, farmer, mobile..."
                className="w-full pl-9 pr-8 py-1.5 text-xs bg-[#F1F5F9]/70 border border-slate-200 rounded-lg text-[#0F172A] placeholder:text-[#94A3B8] focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/25 focus:border-[#15803D] transition-all"
              />
              {globalSearch && (
                <button
                  onClick={() => onGlobalSearchChange("")}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#94A3B8] hover:text-[#0F172A]"
                  aria-label="Clear search"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              )}
            </div>

            {/* Notification Bell */}
            <button
              onClick={() => onSelectNav("notifications")}
              className="relative p-2 rounded-lg text-[#64748B] hover:text-[#0F172A] hover:bg-[#F1F5F9] transition-colors"
              title="Notifications"
              aria-label="Notifications"
            >
              <Bell className="w-[18px] h-[18px]" />
              {unreadCount > 0 && (
                <span className="absolute top-1 right-1 min-w-[16px] h-[16px] px-1 bg-rose-600 text-white text-[10px] font-bold rounded-full flex items-center justify-center tabular-nums ring-2 ring-white">
                  {unreadCount}
                </span>
              )}
            </button>

            {/* Profile Dropdown */}
            <div className="relative">
              <button
                onClick={() => setProfileOpen((o) => !o)}
                className="flex items-center gap-2.5 pl-1.5 pr-2.5 py-1 rounded-xl hover:bg-[#F1F5F9] border border-transparent hover:border-slate-200/80 transition-all"
              >
                <div className="w-8 h-8 rounded-lg bg-[#14532D] text-white flex items-center justify-center text-xs font-semibold tracking-wide">
                  {initials}
                </div>
                <div className="hidden sm:block text-left leading-tight">
                  <div className="text-xs font-semibold text-[#0F172A]">{user?.name}</div>
                  <div className="text-[11px] text-[#64748B]">{user?.designation}</div>
                </div>
                <ChevronDown className="w-3.5 h-3.5 text-[#94A3B8]" />
              </button>

              {profileOpen && (
                <div className="absolute right-0 mt-2 w-60 bg-white border border-slate-200 rounded-xl shadow-lg py-1.5 z-40">
                  <div className="px-3.5 py-2.5 border-b border-slate-100">
                    <div className="text-xs font-semibold text-[#0F172A]">{user?.name}</div>
                    <div className="text-[11px] text-[#64748B] truncate">{user?.email}</div>
                    <div className="inline-flex items-center gap-1 mt-1.5 px-2 py-0.5 rounded bg-emerald-50 text-[#14532D] text-[10px] font-semibold uppercase tracking-wide">
                      {user?.role?.replace("_", " ")} • {user?.district}
                    </div>
                  </div>
                  <button
                    onClick={() => {
                      setProfileOpen(false);
                      onSelectNav("settings");
                    }}
                    className="w-full flex items-center gap-2 px-3.5 py-2 text-xs font-medium text-[#64748B] hover:bg-[#F8FAFC] hover:text-[#0F172A]"
                  >
                    <Settings className="w-3.5 h-3.5" />
                    Portal Settings
                  </button>
                  <button
                    onClick={() => {
                      setProfileOpen(false);
                      logout();
                    }}
                    className="w-full flex items-center gap-2 px-3.5 py-2 text-xs font-medium text-rose-600 hover:bg-rose-50"
                  >
                    <LogOut className="w-3.5 h-3.5" />
                    Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
