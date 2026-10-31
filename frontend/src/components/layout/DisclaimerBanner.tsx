import * as React from "react";
import { AlertTriangle, Info } from "lucide-react";
import { cn } from "@/lib/utils";

export interface DisclaimerBannerProps {
  variant?: "draft" | "statutory" | "info";
  message?: React.ReactNode;
  className?: string;
}

export const DisclaimerBanner: React.FC<DisclaimerBannerProps> = ({
  variant = "statutory",
  message,
  className,
}) => {
  const isDraft = variant === "draft";

  return (
    <aside
      role="note"
      aria-label="Statutory compliance notice"
      className={cn(
        "flex items-center gap-3 px-4 py-2.5 text-xs font-medium border-b select-none transition-colors",
        isDraft && "bg-amber-500/10 text-amber-900 border-amber-300",
        variant === "statutory" && "bg-surface-subtle text-text-muted border-border",
        variant === "info" && "bg-blue-500/10 text-blue-900 border-blue-200",
        className
      )}
    >
      {isDraft ? (
        <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
      ) : (
        <Info className="h-4 w-4 shrink-0 text-text-subtle" />
      )}
      <div className="flex-1 leading-normal">
        {message ||
          (isDraft ? (
            <span>
              <strong>DRAFT:</strong> Pending formal legal counsel review. Not final.
            </span>
          ) : (
            <span>
              <strong>Educational Tool:</strong> Automated prospectus extraction and analysis.
              Not SEBI-registered investment advice or a recommendation to subscribe.
            </span>
          ))}
      </div>
    </aside>
  );
};
