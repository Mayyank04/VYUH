"use client";

import React from "react";

export function Skeleton({ className = "h-4 w-full" }: { className?: string }) {
  return (
    <div
      aria-hidden="true"
      className={`animate-pulse rounded bg-vyuh-border-subtle/70 ${className}`}
    />
  );
}

export function CardSkeleton() {
  return (
    <div className="border border-vyuh-border-subtle bg-vyuh-surface rounded-lg p-5 space-y-3">
      <Skeleton className="h-4 w-1/3" />
      <Skeleton className="h-3 w-2/3" />
      <Skeleton className="h-3 w-1/2" />
    </div>
  );
}
