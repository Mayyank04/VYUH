"use client";

import React from "react";

export function Skeleton({ className = "h-4 w-full" }: { className?: string }) {
  return (
    <div
      aria-hidden="true"
      className={`rounded bg-vyuh-border-subtle/80 ${className}`}
    />
  );
}

export function CardSkeleton() {
  return (
    <div
      role="status"
      aria-label="Loading section"
      className="border border-vyuh-border-subtle bg-vyuh-surface rounded-md p-5 space-y-3"
    >
      <Skeleton className="h-4 w-1/3" />
      <Skeleton className="h-3 w-2/3" />
      <Skeleton className="h-3 w-1/2" />
    </div>
  );
}

export function TableSkeleton({ rows = 5 }: { rows?: number }) {
  return (
    <div
      role="status"
      aria-label="Loading table rows"
      className="border border-vyuh-border-subtle bg-vyuh-surface rounded-md overflow-hidden"
    >
      <div className="border-b border-vyuh-border-subtle bg-vyuh-base px-4 py-3 flex gap-4">
        <Skeleton className="h-3 w-24" />
        <Skeleton className="h-3 w-32" />
        <Skeleton className="h-3 w-20" />
        <Skeleton className="h-3 w-24 ml-auto" />
      </div>
      <div className="divide-y divide-vyuh-border-subtle">
        {Array.from({ length: rows }).map((_, idx) => (
          <div key={idx} className="px-4 py-3.5 flex items-center gap-4">
            <Skeleton className="h-3.5 w-28" />
            <Skeleton className="h-3.5 w-40" />
            <Skeleton className="h-5 w-20" />
            <Skeleton className="h-3.5 w-20 ml-auto" />
          </div>
        ))}
      </div>
    </div>
  );
}

export function DetailSkeleton() {
  return (
    <div role="status" aria-label="Loading detail panel" className="space-y-4">
      <CardSkeleton />
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <CardSkeleton />
        <CardSkeleton />
      </div>
    </div>
  );
}

export function GraphSkeleton() {
  return (
    <div
      role="status"
      aria-label="Loading ThreatGraph"
      className="border border-vyuh-border-subtle bg-vyuh-surface rounded-md h-[420px] flex flex-col items-center justify-center p-6 space-y-3"
    >
      <Skeleton className="h-10 w-10 rounded-full" />
      <Skeleton className="h-3.5 w-48" />
      <span className="text-xs text-vyuh-text-muted">Preparing ThreatGraph layout...</span>
    </div>
  );
}
