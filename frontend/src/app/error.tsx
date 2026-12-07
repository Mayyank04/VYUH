"use client";

import React from "react";
import Link from "next/link";
import { AlertCircle, RefreshCw } from "lucide-react";

export default function GlobalError({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="min-h-screen bg-vyuh-canvas text-vyuh-text-primary flex items-center justify-center p-6">
      <div className="max-w-md w-full border border-vyuh-border-subtle bg-vyuh-surface rounded-md p-6 space-y-4 shadow-card">
        <div className="flex items-center gap-2.5 text-vyuh-severity-critical">
          <AlertCircle className="h-5 w-5 shrink-0" aria-hidden="true" />
          <h1 className="font-serif text-xl font-medium text-vyuh-text-primary">
            Something went wrong
          </h1>
        </div>
        <p className="text-sm text-vyuh-text-secondary leading-relaxed">
          An unexpected interface error occurred. Your session and saved records remain intact.
        </p>
        <div className="flex flex-wrap items-center gap-3 pt-1">
          <button
            type="button"
            onClick={() => reset()}
            className="h-9 inline-flex items-center gap-1.5 px-4 rounded bg-vyuh-accent hover:bg-vyuh-accent-hover text-white text-xs font-medium transition-colors"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Try again</span>
          </button>
          <Link
            href="/"
            className="h-9 inline-flex items-center px-3.5 rounded border border-vyuh-border-hairline bg-vyuh-base text-xs font-medium text-vyuh-text-primary hover:bg-vyuh-surface-hover transition-colors"
          >
            Return to Home
          </Link>
        </div>
      </div>
    </div>
  );
}
