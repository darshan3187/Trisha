"use client";

import * as React from "react";
import { cn } from "@/lib/utils";

export interface TabItem {
  id: string;
  label: string;
  content: React.ReactNode;
}

export interface TabsProps {
  tabs: TabItem[];
  defaultTab?: string;
  className?: string;
}

export const Tabs: React.FC<TabsProps> = ({
  tabs,
  defaultTab,
  className,
}) => {
  const [activeTab, setActiveTab] = React.useState(defaultTab || tabs[0]?.id);

  if (tabs.length === 0) return null;

  return (
    <div className={cn("w-full space-y-4", className)}>
      <div className="flex border-b border-border overflow-x-auto scroll-smooth" role="tablist">
        {tabs.map((tab) => {
          const isActive = tab.id === activeTab;
          return (
            <button
              key={tab.id}
              role="tab"
              aria-selected={isActive}
              onClick={() => setActiveTab(tab.id)}
              className={cn(
                "relative py-2.5 px-4 text-xs sm:text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded-t-sm select-none whitespace-nowrap shrink-0",
                isActive
                  ? "text-primary border-b-2 border-primary font-semibold"
                  : "text-text-muted hover:text-text hover:bg-surface-subtle"
              )}
            >
              {tab.label}
            </button>
          );
        })}
      </div>
      <div role="tabpanel">
        {tabs.find((t) => t.id === activeTab)?.content}
      </div>
    </div>
  );
};
