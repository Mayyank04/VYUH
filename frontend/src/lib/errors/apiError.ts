export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId?: string;

  constructor(
    message: string,
    status: number,
    code: string = "API_ERROR",
    requestId?: string
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }

  get isAuthExpired(): boolean {
    return this.status === 401;
  }

  get isPermissionDenied(): boolean {
    return this.status === 403;
  }

  get isNotFound(): boolean {
    return this.status === 404;
  }

  get isRateLimited(): boolean {
    return this.status === 429;
  }
}

export function getUserFriendlyErrorMessage(err: unknown, fallback = "An unexpected error occurred."): string {
  if (err instanceof ApiError) {
    if (err.isAuthExpired) return "Your session has expired. Please sign in again.";
    if (err.isPermissionDenied) return "You do not have permission to perform this action.";
    if (err.isRateLimited) return "Too many requests. Please wait a moment and try again.";
    return err.message || fallback;
  }
  if (err instanceof Error) return err.message || fallback;
  return fallback;
}
