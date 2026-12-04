"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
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
} from "lucide-react";

interface NavItem {
  label: string;
  path: string;
  icon: React.ElementType;
  isImplemented: boolean;
  phaseBadge?: string;
}

export function ApplicationShell({ children }: { children: React.ReactNode }) {
  const { user, logout, isAuthenticated } = useAuth();
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const navigationItems: NavItem[] = [
    {
      label: "Command Overview",
      path: "/",
      icon: Shield,
      isImplemented: true,
    },
    {
      label: "Operational Dashboard",
      path: "/dashboard",
      icon: LayoutDashboard,
      isImplemented: true,
    },
    {
      label: "Account & Settings",
      path: "/settings",
      icon: Settings,
      isImplemented: true,
    },
    {
      label: "Privacy & Data Policy",
      path: "/privacy",
      icon: Lock,
      isImplemented: true,
    },
    // Future platform modules (honestly marked and accessibly disabled per Phase 2 specifications)
    {
      label: "Threat IOC Scanner",
      path: "/scanner",
      icon: Search,
      isImplemented: true,
    },
    {
      label: "Incident Reporting Desk",
      path: "/reports",
      icon: FileSpreadsheet,
      isImplemented: true,
    },
    ...(user?.role === "analyst" || user?.role === "administrator"
      ? [
          {
            label: "Analyst Triage Queue",
            path: "/analyst/reports",
            icon: ShieldAlert,
            isImplemented: true,
          },
          {
            label: "Global Evidence Vault",
            path: "/analyst/evidence",
            icon: FileCheck2,
            isImplemented: true,
          },
          {
            label: "ThreatGraph Canvas",
            path: "/analyst/threatgraph",
            icon: Share2,
            isImplemented: true,
          },
          {
            label: "Campaign Analysis",
            path: "/analyst/campaigns",
            icon: Workflow,
            isImplemented: true,
          },
          {
            label: "Risk Intelligence",
            path: "/analyst/risk",
            icon: Gauge,
            isImplemented: true,
          },
          {
            label: "External Intelligence",
            path: "/analyst/intelligence",
            icon: Globe,
            isImplemented: true,
          },
          {
            label: "Response Desk",
            path: "/analyst/response",
            icon: Radio,
            isImplemented: true,
          },
        ]
      : [
          {
            label: "Evidence Vault",
            path: "/reports",
            icon: FileCheck2,
            isImplemented: true,
          },
        ]),
  ];

  return (
    <div className="min-h-screen bg-vyuh-canvas text-vyuh-text-primary flex flex-col">
      {/* Top Telemetry Header */}
      <header className="border-b border-vyuh-border-hairline bg-vyuh-elevated px-4 py-2.5 flex items-center justify-between sticky top-0 z-30">
        <div className="flex items-center space-x-3">
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="md:hidden p-1.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-secondary hover:text-vyuh-text-primary"
            aria-label="Toggle Navigation Menu"
          >
            {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>

          <Link href="/" className="flex items-center space-x-2">
            <div className="h-6 w-6 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline flex items-center justify-center text-vyuh-accent">
              <Shield className="h-3.5 w-3.5" aria-hidden="true" />
            </div>
            <span className="font-mono text-sm font-bold tracking-wider text-vyuh-text-primary">
              VYUH
            </span>
          </Link>
          <span className="text-vyuh-border-strong hidden sm:inline" aria-hidden="true">|</span>
          <span className="text-xs font-mono text-vyuh-text-secondary hidden sm:inline">
            THREAT INTELLIGENCE &amp; EVIDENCE COMMAND
          </span>
        </div>

        {/* Right Header Controls */}
        <div className="flex items-center space-x-3 text-xs font-mono">
          {isAuthenticated && user ? (
            <div className="flex items-center space-x-2 sm:space-x-3">
              <div className="hidden sm:flex flex-col text-right">
                <span className="text-[11px] font-semibold text-vyuh-text-primary leading-tight">
                  {user.display_name}
                </span>
                <span className="text-[10px] text-vyuh-text-code uppercase">
                  [{user.role}]
                </span>
              </div>
              <button
                onClick={() => logout()}
                className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline hover:border-vyuh-severity-critical-border hover:bg-vyuh-severity-critical-bg hover:text-vyuh-severity-critical text-vyuh-text-secondary transition-colors"
                title="End current authenticated session"
              >
                <LogOut className="h-3 w-3" aria-hidden="true" />
                <span className="hidden sm:inline text-[11px]">Logout</span>
              </button>
            </div>
          ) : (
            <div className="flex items-center space-x-2">
              <Link
                href="/login"
                className="px-2.5 py-1 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline hover:border-vyuh-border-strong text-vyuh-text-primary text-[11px] transition-colors"
              >
                Login
              </Link>
              <Link
                href="/register"
                className="px-2.5 py-1 rounded-sm bg-vyuh-accent text-vyuh-canvas font-semibold text-[11px] hover:bg-vyuh-accent-hover transition-colors"
              >
                Register
              </Link>
            </div>
          )}
        </div>
      </header>

      <div className="flex-1 flex">
        {/* Desktop Sidebar Navigation */}
        <aside className="w-64 border-r border-vyuh-border-hairline bg-vyuh-elevated hidden md:flex flex-col justify-between p-3 shrink-0">
          <nav className="space-y-1">
            <div className="px-2 py-1 text-[10px] font-mono uppercase tracking-wider text-vyuh-text-muted">
              Core Workspaces
            </div>

            {navigationItems.map((item) => {
              const Icon = item.icon;
              const isActive = pathname === item.path;

              if (!item.isImplemented) {
                return (
                  <div
                    key={item.label}
                    className="flex items-center justify-between px-2.5 py-1.5 rounded-sm text-xs font-mono text-vyuh-text-muted opacity-50 cursor-not-allowed select-none"
                    title={`Scheduled for implementation in ${item.phaseBadge}`}
                  >
                    <div className="flex items-center space-x-2">
                      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>{item.label}</span>
                    </div>
                    {item.phaseBadge && (
                      <span className="text-[9px] px-1 py-0.5 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline">
                        {item.phaseBadge}
                      </span>
                    )}
                  </div>
                );
              }

              return (
                <Link
                  key={item.label}
                  href={item.path}
                  className={`flex items-center space-x-2 px-2.5 py-1.5 rounded-sm text-xs font-mono transition-colors ${
                    isActive
                      ? "bg-vyuh-surface border border-vyuh-border-strong text-vyuh-accent font-semibold"
                      : "text-vyuh-text-secondary hover:text-vyuh-text-primary hover:bg-vyuh-surface/50"
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>

          {/* User profile footer inside sidebar */}
          {isAuthenticated && user && (
            <div className="border-t border-vyuh-border-subtle pt-3 px-2 flex items-center space-x-2 text-xs font-mono">
              <div className="h-7 w-7 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline flex items-center justify-center text-vyuh-text-secondary">
                <UserIcon className="h-3.5 w-3.5" aria-hidden="true" />
              </div>
              <div className="overflow-hidden">
                <div className="truncate text-vyuh-text-primary font-medium text-[11px]">
                  {user.display_name}
                </div>
                <div className="truncate text-[10px] text-vyuh-text-muted">
                  {user.email}
                </div>
              </div>
            </div>
          )}
        </aside>

        {/* Mobile Navigation Drawer */}
        {mobileMenuOpen && (
          <div className="md:hidden fixed inset-0 z-40 bg-vyuh-canvas/90 flex">
            <div className="w-64 bg-vyuh-elevated border-r border-vyuh-border-hairline p-4 flex flex-col justify-between h-full">
              <nav className="space-y-1">
                <div className="flex items-center justify-between pb-3 mb-2 border-b border-vyuh-border-subtle">
                  <span className="text-xs font-mono font-bold text-vyuh-text-primary">
                    NAVIGATION
                  </span>
                  <button
                    onClick={() => setMobileMenuOpen(false)}
                    aria-label="Close navigation menu"
                    className="p-1 rounded-sm text-vyuh-text-secondary hover:text-vyuh-text-primary"
                  >
                    <X className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>

                {navigationItems.map((item) => {
                  const Icon = item.icon;
                  const isActive = pathname === item.path;

                  if (!item.isImplemented) {
                    return (
                      <div
                        key={item.label}
                        className="flex items-center justify-between px-2.5 py-2 rounded-sm text-xs font-mono text-vyuh-text-muted opacity-40 cursor-not-allowed"
                      >
                        <div className="flex items-center space-x-2">
                          <Icon className="h-4 w-4" aria-hidden="true" />
                          <span>{item.label}</span>
                        </div>
                        <span className="text-[9px]">{item.phaseBadge}</span>
                      </div>
                    );
                  }

                  return (
                    <Link
                      key={item.label}
                      href={item.path}
                      onClick={() => setMobileMenuOpen(false)}
                      className={`flex items-center space-x-2 px-2.5 py-2 rounded-sm text-xs font-mono ${
                        isActive
                          ? "bg-vyuh-surface border border-vyuh-border-strong text-vyuh-accent font-semibold"
                          : "text-vyuh-text-secondary hover:text-vyuh-text-primary"
                      }`}
                    >
                      <Icon className="h-4 w-4" aria-hidden="true" />
                      <span>{item.label}</span>
                    </Link>
                  );
                })}
              </nav>

              {isAuthenticated && user && (
                <div className="pt-3 border-t border-vyuh-border-subtle">
                  <button
                    onClick={() => {
                      logout();
                      setMobileMenuOpen(false);
                    }}
                    className="w-full py-2 flex items-center justify-center space-x-2 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-xs font-mono text-vyuh-severity-critical"
                  >
                    <LogOut className="h-3.5 w-3.5" />
                    <span>Logout</span>
                  </button>
                </div>
              )}
            </div>
            <div className="flex-1" onClick={() => setMobileMenuOpen(false)} />
          </div>
        )}

        {/* Main Content Pane */}
        <main className="flex-1 p-4 md:p-6 overflow-y-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
