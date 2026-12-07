import React from "react";
import Link from "next/link";
import { Shield } from "lucide-react";

export default function NotFound() {
  return (
    <div className="min-h-screen bg-vyuh-canvas text-vyuh-text-primary flex items-center justify-center p-6">
      <div className="max-w-md w-full border border-vyuh-border-subtle bg-vyuh-surface rounded-md p-6 space-y-4 shadow-card text-center">
        <div className="inline-flex h-10 w-10 rounded bg-vyuh-accent-subtle text-vyuh-accent items-center justify-center mx-auto">
          <Shield className="h-5 w-5" aria-hidden="true" />
        </div>
        <div className="space-y-1">
          <div className="text-xs font-mono text-vyuh-text-muted">404 NOT FOUND</div>
          <h1 className="font-serif text-2xl font-medium text-vyuh-text-primary">
            Page not found
          </h1>
          <p className="text-sm text-vyuh-text-secondary">
            The requested route does not exist or may have moved.
          </p>
        </div>
        <div className="flex items-center justify-center gap-3 pt-2">
          <Link
            href="/"
            className="h-9 inline-flex items-center px-4 rounded bg-vyuh-accent hover:bg-vyuh-accent-hover text-white text-xs font-medium transition-colors"
          >
            Go to Home
          </Link>
          <Link
            href="/scanner"
            className="h-9 inline-flex items-center px-3.5 rounded border border-vyuh-border-hairline bg-vyuh-base text-xs font-medium text-vyuh-text-primary hover:bg-vyuh-surface-hover transition-colors"
          >
            Open Threat Scanner
          </Link>
        </div>
      </div>
    </div>
  );
}
