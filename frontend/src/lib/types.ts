export type UserRole = "citizen" | "analyst" | "administrator";
export type AccountStatus = "active" | "suspended" | "deactivated";

export interface User {
  id: string;
  email: string;
  display_name: string;
  role: UserRole;
  account_status: AccountStatus;
  created_at: string;
  last_login_at: string | null;
}

export interface SessionInfo {
  id: string;
  created_at: string;
  expires_at: string;
  last_seen_at: string;
  ip_address: string | null;
  user_agent: string | null;
  is_current: boolean;
}

export interface AuthSuccessResponse {
  user: User;
  message: string;
}

export interface ApiError {
  detail: string;
}
