"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import {
  Shield,
  LayoutDashboard,
  Settings,
  Lock,
  LogOut,
  Menu,
  X,
  User as UserIcon,
  Search,
  FileSpreadsheet,
  FileCheck2,
  Share2,
  Workflow,
  Radio,
  ShieldAlert,
  Gauge,
  Globe,
  Sun,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Sliders,
} from "lucide-react";

interface NavItem {
  label: string;
  path: string;
  icon: React.ElementType;
}

interface NavGroup {
  heading: string;
  items: NavItem[];
}

export function ApplicationShell({ children }: { children: React.ReactNode }) {
  const { user, logout, isAuthenticated } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const isAnalyst = user?.role === "analyst" || user?.role === "administrator";

  const navGroups: NavGroup[] = [
    {
      heading: "OVERVIEW",
      items: [
        { label: "Home", path: "/", icon: Shield },
        { label: "Dashboard", path: "/dashboard", icon: LayoutDashboard },
        { label: "Threat Scanner", path: "/scanner", icon: Search },
        { label: "My Reports", path: "/reports", icon: FileSpreadsheet },
      ],
    },
    ...(isAnalyst
      ? [
          {
            heading: "INVESTIGATE",
            items: [
              { label: "Incidents", path: "/analyst/reports", icon: ShieldAlert },
              { label: "Evidence Vault", path: "/analyst/evidence", icon: FileCheck2 },
              { label: "ThreatGraph", path: "/analyst/threatgraph", icon: Share2 },
              { label: "Campaigns", path: "/analyst/campaigns", icon: Workflow },
              { label: "Risk Intelligence", path: "/analyst/risk", icon: Gauge },
            ],
          },
          {
            heading: "INTELLIGENCE",
            items: [
              { label: "External Intelligence", path: "/analyst/intelligence", icon: Globe },
            ],
          },
          {
            heading: "RESPOND",
            items: [{ label: "Response Desk", path: "/analyst/response", icon: Radio }],
          },
        ]
      : []),
    {
      heading: "SETTINGS",
      items: [
        { label: "Preferences", path: "/settings", icon: Settings },
        ...(isAnalyst
          ? [{ label: "Intel Providers", path: "/settings/intelligence", icon: Sliders }]
          : []),
        { label: "Privacy & Security", path: "/privacy", icon: Lock },
      ],
    },
  ];

  const isRouteActive = (itemPath: string) => {
    if (itemPath === "/") return pathname === "/";
    return pathname === itemPath || pathname.startsWith(`${itemPath}/`);
  };

  return (
    <div className="min-h-screen bg-vyuh-canvas text-vyuh-text-primary flex flex-col">
      {/* Top Bar */}
      <header className="h-14 border-b border-vyuh-border-subtle bg-vyuh-elevated px-4 sm:px-6 flex items-center justify-between sticky top-0 z-30 shadow-tactile">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="md:hidden h-9 w-9 inline-flex items-center justify-center rounded-md border border-vyuh-border-hairline bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary"
            aria-label="Toggle navigation menu"
          >
            {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>

          <Link href="/" className="flex items-center gap-2.5">
            <div className="h-8 w-8 rounded-md bg-vyuh-accent text-white flex items-center justify-center shadow-tactile">
              <Shield className="h-4 w-4" aria-hidden="true" />
            </div>
            <div className="flex items-baseline gap-2">
              <span className="font-semibold text-base tracking-tight text-vyuh-text-primary">
                VYUH
              </span>
              <span className="hidden sm:inline text-xs text-vyuh-text-muted">
                Threat Intelligence &amp; Protection
              </span>
            </div>
          </Link>
        </div>

        {/* Right Controls */}
        <div className="flex items-center gap-2 sm:gap-3">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === "light" ? "dark" : "light"} mode`}
            title={`Switch to ${theme === "light" ? "dark" : "light"} mode`}
            className="h-9 w-9 inline-flex items-center justify-center rounded-md border border-vyuh-border-hairline bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary hover:bg-vyuh-surface-hover transition-colors"
          >
            {theme === "light" ? (
              <Moon className="h-4 w-4" aria-hidden="true" />
            ) : (
              <Sun className="h-4 w-4" aria-hidden="true" />
            )}
          </button>

          {isAuthenticated && user ? (
            <div className="flex items-center gap-2.5">
              <div className="hidden sm:flex flex-col text-right">
                <span className="text-xs font-medium text-vyuh-text-primary leading-tight">
                  {user.display_name}
                </span>
                <span className="text-[11px] font-mono text-vyuh-accent uppercase">
                  {user.role}
                </span>
              </div>
              <button
                type="button"
                onClick={() => logout()}
                className="h-9 inline-flex items-center gap-1.5 px-3 rounded-md border border-vyuh-border-hairline bg-vyuh-surface hover:border-vyuh-severity-critical-border hover:bg-vyuh-severity-critical-bg hover:text-vyuh-severity-critical text-xs font-medium text-vyuh-text-secondary transition-colors"
                title="Sign out of current session"
              >
                <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
                <span className="hidden sm:inline">Sign out</span>
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                href="/login"
                className="h-9 inline-flex items-center px-3 rounded-md border border-vyuh-border-hairline bg-vyuh-surface hover:bg-vyuh-surface-hover text-xs font-medium text-vyuh-text-primary transition-colors"
              >
                Sign in
              </Link>
              <Link
                href="/register"
                className="h-9 inline-flex items-center px-3 rounded-md bg-vyuh-accent hover:bg-vyuh-accent-hover text-white text-xs font-medium transition-colors shadow-tactile"
              >
                Get started
              </Link>
            </div>
          )}
        </div>
      </header>

      <div className="flex-1 flex min-w-0">
        {/* Collapsible Desktop Sidebar */}
        <aside
          className={`${
            sidebarCollapsed ? "w-16" : "w-60"
          } border-r border-vyuh-border-subtle bg-vyuh-elevated hidden md:flex flex-col justify-between py-4 px-2.5 shrink-0 transition-[width] duration-150`}
        >
          <div className="space-y-5 overflow-y-auto">
            <div className="flex items-center justify-between px-2">
              {!sidebarCollapsed && (
                <span className="text-[11px] font-semibold uppercase tracking-wider text-vyuh-text-muted">
                  Workspace
                </span>
              )}
              <button
                type="button"
                onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
                aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
                className="p-1 rounded hover:bg-vyuh-surface-hover text-vyuh-text-muted hover:text-vyuh-text-primary ml-auto"
              >
                {sidebarCollapsed ? (
                  <PanelLeftOpen className="h-4 w-4" aria-hidden="true" />
                ) : (
                  <PanelLeftClose className="h-4 w-4" aria-hidden="true" />
                )}
              </button>
            </div>

            <nav aria-label="Workspace navigation" className="space-y-5">
              {navGroups.map((group) => (
                <div key={group.heading} className="space-y-1">
                  {!sidebarCollapsed && (
                    <div className="px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-vyuh-text-muted">
                      {group.heading}
                    </div>
                  )}
                  {group.items.map((item) => {
                    const Icon = item.icon;
                    const active = isRouteActive(item.path);
                    return (
                      <Link
                        key={item.path}
                        href={item.path}
                        title={sidebarCollapsed ? item.label : undefined}
                        aria-current={active ? "page" : undefined}
                        className={`flex items-center ${
                          sidebarCollapsed ? "justify-center px-2" : "gap-2.5 px-2.5"
                        } py-2 rounded-md text-xs font-medium transition-colors ${
                          active
                            ? "bg-vyuh-accent-subtle text-vyuh-accent font-semibold"
                            : "text-vyuh-text-secondary hover:text-vyuh-text-primary hover:bg-vyuh-surface-hover"
                        }`}
                      >
                        <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                        {!sidebarCollapsed && <span className="truncate">{item.label}</span>}
                      </Link>
                    );
                  })}
                </div>
              ))}
            </nav>
          </div>

          {isAuthenticated && user && (
            <div className="border-t border-vyuh-border-subtle pt-3 px-1.5 flex items-center gap-2.5">
              <div className="h-8 w-8 rounded-md bg-vyuh-base border border-vyuh-border-subtle flex items-center justify-center text-vyuh-text-secondary shrink-0">
                <UserIcon className="h-4 w-4" aria-hidden="true" />
              </div>
              {!sidebarCollapsed && (
                <div className="overflow-hidden min-w-0">
                  <div className="truncate text-xs font-medium text-vyuh-text-primary">
                    {user.display_name}
                  </div>
                  <div className="truncate text-[11px] text-vyuh-text-muted">{user.email}</div>
                </div>
              )}
            </div>
          )}
        </aside>

        {/* Mobile Navigation Drawer */}
        {mobileMenuOpen && (
          <div className="md:hidden fixed inset-0 z-40 bg-slate-950/50 flex">
            <div className="w-72 max-w-[85vw] bg-vyuh-elevated border-r border-vyuh-border-subtle p-4 flex flex-col justify-between h-full overflow-y-auto shadow-elevated">
              <div className="space-y-4">
                <div className="flex items-center justify-between pb-3 border-b border-vyuh-border-subtle">
                  <span className="text-sm font-semibold text-vyuh-text-primary">Navigation</span>
                  <button
                    type="button"
                    onClick={() => setMobileMenuOpen(false)}
                    aria-label="Close navigation menu"
                    className="p-2 rounded-md text-vyuh-text-secondary hover:text-vyuh-text-primary hover:bg-vyuh-surface-hover"
                  >
                    <X className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>

                <nav aria-label="Mobile navigation" className="space-y-4">
                  {navGroups.map((group) => (
                    <div key={group.heading} className="space-y-1">
                      <div className="px-2 text-[10px] font-semibold uppercase tracking-wider text-vyuh-text-muted">
                        {group.heading}
                      </div>
                      {group.items.map((item) => {
                        const Icon = item.icon;
                        const active = isRouteActive(item.path);
                        return (
                          <Link
                            key={item.path}
                            href={item.path}
                            onClick={() => setMobileMenuOpen(false)}
                            aria-current={active ? "page" : undefined}
                            className={`flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium ${
                              active
                                ? "bg-vyuh-accent-subtle text-vyuh-accent font-semibold"
                                : "text-vyuh-text-secondary hover:text-vyuh-text-primary hover:bg-vyuh-surface-hover"
                            }`}
                          >
                            <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                            <span>{item.label}</span>
                          </Link>
                        );
                      })}
                    </div>
                  ))}
                </nav>
              </div>

              {isAuthenticated && user && (
                <div className="pt-4 border-t border-vyuh-border-subtle">
                  <button
                    type="button"
                    onClick={() => {
                      logout();
                      setMobileMenuOpen(false);
                    }}
                    className="w-full h-10 flex items-center justify-center gap-2 rounded-md bg-vyuh-severity-critical-bg border border-vyuh-severity-critical-border text-sm font-medium text-vyuh-severity-critical"
                  >
                    <LogOut className="h-4 w-4" aria-hidden="true" />
                    <span>Sign out</span>
                  </button>
                </div>
              )}
            </div>
            <div className="flex-1" onClick={() => setMobileMenuOpen(false)} />
          </div>
        )}

        {/* Main Content */}
        <main className="flex-1 min-w-0 p-4 sm:p-6 lg:p-8 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
}
