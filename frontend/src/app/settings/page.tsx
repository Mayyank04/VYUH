"use client";

import React, { useState, useEffect, useCallback } from "react";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { ApplicationShell } from "@/components/ApplicationShell";
import { useAuth } from "@/context/AuthContext";
import { apiRequest } from "@/lib/api";
import { SessionInfo } from "@/lib/types";
import {
  User,
  Shield,
  Key,
  Laptop,
  Trash2,
  CheckCircle,
  AlertCircle,
  Loader2,
  RefreshCw,
} from "lucide-react";

export default function SettingsPage() {
  const { user, updateProfile } = useAuth();

  const [displayName, setDisplayName] = useState(user?.display_name || "");
  const [profileMessage, setProfileMessage] = useState<string | null>(null);
  const [profileError, setProfileError] = useState<string | null>(null);
  const [isUpdatingProfile, setIsUpdatingProfile] = useState(false);

  const [sessions, setSessions] = useState<SessionInfo[]>([]);
  const [loadingSessions, setLoadingSessions] = useState(true);
  const [sessionMessage, setSessionMessage] = useState<string | null>(null);
  const [sessionError, setSessionError] = useState<string | null>(null);

  const fetchSessions = useCallback(async () => {
    setLoadingSessions(true);
    setSessionError(null);
    try {
      const data = await apiRequest<SessionInfo[]>("/api/v1/auth/sessions");
      setSessions(data);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setSessionError(err.message);
      } else {
        setSessionError("Failed to load active sessions.");
      }
    } finally {
      setLoadingSessions(false);
    }
  }, []);

  useEffect(() => {
    if (user?.display_name) {
      setDisplayName(user.display_name);
    }
    fetchSessions();
  }, [user, fetchSessions]);

  const handleUpdateProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setProfileMessage(null);
    setProfileError(null);

    if (displayName.trim().length < 2) {
      setProfileError("Display name must be at least 2 characters.");
      return;
    }

    setIsUpdatingProfile(true);
    try {
      await updateProfile(displayName.trim());
      setProfileMessage("Profile successfully updated.");
    } catch (err: unknown) {
      if (err instanceof Error) {
        setProfileError(err.message);
      } else {
        setProfileError("Failed to update profile.");
      }
    } finally {
      setIsUpdatingProfile(false);
    }
  };

  const handleRevokeSingle = async (sessionId: string) => {
    try {
      await apiRequest(`/api/v1/auth/sessions/${sessionId}`, {
        method: "DELETE",
      });
      setSessionMessage("Session revoked successfully.");
      await fetchSessions();
    } catch (err: unknown) {
      if (err instanceof Error) {
        setSessionError(err.message);
      }
    }
  };

  const handleRevokeAllOther = async () => {
    try {
      await apiRequest("/api/v1/auth/sessions", {
        method: "DELETE",
      });
      setSessionMessage("All other concurrent sessions have been revoked.");
      await fetchSessions();
    } catch (err: unknown) {
      if (err instanceof Error) {
        setSessionError(err.message);
      }
    }
  };

  return (
    <ProtectedRoute>
      <ApplicationShell>
        <div className="space-y-6 max-w-5xl mx-auto">
          {/* Header */}
          <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-4 sm:p-5">
            <h1 className="text-lg sm:text-xl font-bold tracking-tight text-vyuh-text-primary">
              Account Governance &amp; Security Settings
            </h1>
            <p className="text-xs text-vyuh-text-secondary font-mono mt-1">
              Manage your personal identity attributes, active cryptographic sessions, and access credentials.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Identity Profile Card */}
            <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-5 space-y-4">
              <div className="flex items-center space-x-2 pb-3 border-b border-vyuh-border-subtle">
                <User className="h-4 w-4 text-vyuh-accent" />
                <h2 className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-primary">
                  Operator Identity Profile
                </h2>
              </div>

              {profileMessage && (
                <div className="p-2.5 rounded-sm bg-vyuh-evidence-verified-bg border border-vyuh-evidence-verified-border text-xs text-vyuh-evidence-verified flex items-center space-x-2">
                  <CheckCircle className="h-3.5 w-3.5 shrink-0" />
                  <span>{profileMessage}</span>
                </div>
              )}

              {profileError && (
                <div className="p-2.5 rounded-sm bg-vyuh-severity-critical-bg border border-vyuh-severity-critical-border text-xs text-vyuh-severity-critical flex items-center space-x-2">
                  <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                  <span>{profileError}</span>
                </div>
              )}

              <form onSubmit={handleUpdateProfile} className="space-y-3.5">
                <div className="space-y-1">
                  <label htmlFor="display_name" className="block text-xs font-mono text-vyuh-text-secondary">
                    Display Name / Operator Handle
                  </label>
                  <input
                    id="display_name"
                    type="text"
                    required
                    value={displayName}
                    onChange={(e) => setDisplayName(e.target.value)}
                    className="w-full px-3 py-2 text-xs font-mono rounded-sm bg-vyuh-canvas border border-vyuh-border-hairline focus:border-vyuh-accent focus:outline-none text-vyuh-text-primary transition-colors"
                  />
                </div>

                <div className="space-y-1">
                  <label className="block text-xs font-mono text-vyuh-text-secondary">
                    Registered Email
                  </label>
                  <input
                    type="text"
                    disabled
                    value={user?.email || ""}
                    className="w-full px-3 py-2 text-xs font-mono rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline text-vyuh-text-muted cursor-not-allowed"
                  />
                  <span className="text-[10px] font-mono text-vyuh-text-muted">
                    Email address modification requires administrative re-verification.
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-3 pt-1 text-xs font-mono">
                  <div className="p-2.5 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline space-y-0.5">
                    <span className="text-[10px] text-vyuh-text-muted uppercase">Role</span>
                    <div className="text-vyuh-text-code font-bold uppercase">[{user?.role}]</div>
                  </div>
                  <div className="p-2.5 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline space-y-0.5">
                    <span className="text-[10px] text-vyuh-text-muted uppercase">Status</span>
                    <div className="text-vyuh-evidence-verified font-bold uppercase">[{user?.account_status}]</div>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={isUpdatingProfile}
                  className="w-full py-2 px-3 rounded-sm bg-vyuh-accent text-vyuh-canvas font-mono font-semibold text-xs hover:bg-vyuh-accent-hover active:bg-vyuh-accent-active disabled:opacity-50 transition-colors shadow-tactile flex items-center justify-center space-x-1.5"
                >
                  {isUpdatingProfile ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      <span>UPDATING...</span>
                    </>
                  ) : (
                    <span>SAVE PROFILE ATTRIBUTES</span>
                  )}
                </button>
              </form>
            </div>

            {/* Active Sessions Card */}
            <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-5 space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-vyuh-border-subtle">
                <div className="flex items-center space-x-2">
                  <Key className="h-4 w-4 text-vyuh-accent" />
                  <h2 className="text-xs font-mono font-semibold uppercase tracking-wider text-vyuh-text-primary">
                    Active Sessions ({sessions.length})
                  </h2>
                </div>
                <button
                  onClick={fetchSessions}
                  disabled={loadingSessions}
                  className="p-1 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline text-vyuh-text-muted hover:text-vyuh-text-primary"
                  title="Refresh active sessions"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${loadingSessions ? "animate-spin" : ""}`} />
                </button>
              </div>

              {sessionMessage && (
                <div className="p-2 rounded-sm bg-vyuh-evidence-verified-bg border border-vyuh-evidence-verified-border text-xs text-vyuh-evidence-verified">
                  {sessionMessage}
                </div>
              )}

              {sessionError && (
                <div className="p-2 rounded-sm bg-vyuh-severity-critical-bg border border-vyuh-severity-critical-border text-xs text-vyuh-severity-critical">
                  {sessionError}
                </div>
              )}

              <div className="space-y-2.5 max-h-72 overflow-y-auto">
                {sessions.map((sess) => (
                  <div
                    key={sess.id}
                    className="p-3 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline flex items-center justify-between gap-3 text-xs font-mono"
                  >
                    <div className="space-y-0.5 overflow-hidden">
                      <div className="flex items-center space-x-2">
                        <Laptop className="h-3.5 w-3.5 text-vyuh-accent shrink-0" />
                        <span className="truncate text-vyuh-text-primary font-medium">
                          {sess.ip_address || "Localhost"}
                        </span>
                        {sess.is_current && (
                          <span className="text-[9px] px-1.5 py-0.2 rounded-sm bg-vyuh-evidence-verified-bg border border-vyuh-evidence-verified-border text-vyuh-evidence-verified font-bold">
                            CURRENT
                          </span>
                        )}
                      </div>
                      <div className="text-[10px] text-vyuh-text-muted truncate">
                        Last Active: {new Date(sess.last_seen_at).toLocaleString()}
                      </div>
                    </div>

                    {!sess.is_current && (
                      <button
                        onClick={() => handleRevokeSingle(sess.id)}
                        className="px-2 py-1 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline text-[10px] text-vyuh-severity-critical hover:bg-vyuh-severity-critical-bg transition-colors"
                        title="Revoke session"
                      >
                        <Trash2 className="h-3 w-3" />
                      </button>
                    )}
                  </div>
                ))}
              </div>

              {sessions.filter((s) => !s.is_current).length > 0 && (
                <button
                  onClick={handleRevokeAllOther}
                  className="w-full py-1.5 px-3 rounded-sm bg-vyuh-surface border border-vyuh-border-hairline hover:border-vyuh-severity-critical-border hover:text-vyuh-severity-critical text-xs font-mono text-vyuh-text-secondary transition-colors"
                >
                  Revoke All Other Sessions
                </button>
              )}
            </div>
          </div>
        </div>
      </ApplicationShell>
    </ProtectedRoute>
  );
}
