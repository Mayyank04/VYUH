"use client";

import React from "react";

interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}

export function EmptyState({ icon, title, description, action }: EmptyStateProps) {
  return (
    <div className="border border-dashed border-vyuh-border-hairline bg-vyuh-surface rounded-lg p-8 text-center flex flex-col items-center justify-center space-y-3">
      {icon && (
        <div className="h-10 w-10 rounded-full bg-vyuh-base border border-vyuh-border-subtle flex items-center justify-center text-vyuh-text-muted">
          {icon}
        </div>
      )}
      <div className="space-y-1 max-w-md">
        <h3 className="text-sm font-semibold text-vyuh-text-primary">{title}</h3>
        <p className="text-xs sm:text-sm text-vyuh-text-secondary leading-relaxed">{description}</p>
      </div>
      {action && <div className="pt-1">{action}</div>}
    </div>
  );
}
