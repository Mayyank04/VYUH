"use client";

import React from "react";
import { Loader2 } from "lucide-react";

export type ButtonVariant = "primary" | "secondary" | "outline" | "ghost" | "danger";
export type ButtonSize = "sm" | "md" | "lg";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  icon?: React.ReactNode;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    "bg-vyuh-accent text-white hover:bg-vyuh-accent-hover active:bg-vyuh-accent-active border border-transparent shadow-tactile",
  secondary:
    "bg-vyuh-surface text-vyuh-text-primary border border-vyuh-border-hairline hover:border-vyuh-border-strong hover:bg-vyuh-surface-hover shadow-tactile",
  outline:
    "bg-transparent text-vyuh-text-primary border border-vyuh-border-hairline hover:bg-vyuh-surface-hover hover:border-vyuh-border-strong",
  ghost:
    "bg-transparent text-vyuh-text-secondary hover:text-vyuh-text-primary hover:bg-vyuh-surface-hover border border-transparent",
  danger:
    "bg-vyuh-severity-critical-bg text-vyuh-severity-critical border border-vyuh-severity-critical-border hover:opacity-90",
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: "h-8 px-3 text-xs gap-1.5",
  md: "h-9 px-4 text-sm gap-2",
  lg: "h-11 px-5 text-sm gap-2",
};

export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  disabled,
  icon,
  children,
  className = "",
  ...rest
}: ButtonProps) {
  return (
    <button
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center font-medium rounded-md transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-vyuh-border-focus disabled:opacity-50 disabled:cursor-not-allowed ${VARIANT_CLASSES[variant]} ${SIZE_CLASSES[size]} ${className}`}
      {...rest}
    >
      {loading ? (
        <Loader2 className="h-4 w-4 animate-spin shrink-0" aria-hidden="true" />
      ) : (
        icon && <span className="shrink-0">{icon}</span>
      )}
      {children}
    </button>
  );
}
