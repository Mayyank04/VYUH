"use client";

import React, { createContext, useCallback, useContext, useState } from "react";
import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";

type ToastTone = "success" | "error" | "info";

interface ToastItem {
  id: string;
  message: string;
  tone: ToastTone;
}

interface ToastContextValue {
  pushToast: (message: string, tone?: ToastTone) => void;
}

const ToastContext = createContext<ToastContextValue>({
  pushToast: () => undefined,
});

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const removeToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const pushToast = useCallback(
    (message: string, tone: ToastTone = "info") => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setToasts((prev) => [...prev.slice(-3), { id, message, tone }]);
      window.setTimeout(() => removeToast(id), 4500);
    },
    [removeToast]
  );

  return (
    <ToastContext.Provider value={{ pushToast }}>
      {children}
      <div
        aria-live="polite"
        className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm w-[calc(100vw-2rem)] pointer-events-none"
      >
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className="pointer-events-auto border border-vyuh-border-hairline bg-vyuh-elevated text-vyuh-text-primary rounded-md px-3.5 py-2.5 shadow-elevated flex items-start justify-between gap-2.5 text-xs"
          >
            <div className="flex items-start gap-2">
              {toast.tone === "success" && (
                <CheckCircle2 className="h-4 w-4 text-vyuh-evidence-verified shrink-0 mt-0.5" aria-hidden="true" />
              )}
              {toast.tone === "error" && (
                <AlertCircle className="h-4 w-4 text-vyuh-severity-critical shrink-0 mt-0.5" aria-hidden="true" />
              )}
              {toast.tone === "info" && (
                <Info className="h-4 w-4 text-vyuh-accent shrink-0 mt-0.5" aria-hidden="true" />
              )}
              <span className="leading-snug">{toast.message}</span>
            </div>
            <button
              type="button"
              onClick={() => removeToast(toast.id)}
              aria-label="Dismiss notification"
              className="text-vyuh-text-muted hover:text-vyuh-text-primary p-0.5"
            >
              <X className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  return useContext(ToastContext);
}
