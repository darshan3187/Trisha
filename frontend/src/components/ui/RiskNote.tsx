import * as React from "react";
import { ShieldAlert } from "lucide-react";
import { cn } from "@/lib/utils";

export interface RiskNoteProps {
  children?: React.ReactNode;
  className?: string;
}

export const RiskNote: React.FC<RiskNoteProps> = ({
  children,
  className,
}) => {
  return (
    <div
      role="note"
      className={cn(
        "flex items-start gap-3 rounded-lg border border-border bg-surface-subtle/70 p-3.5 text-xs text-text-muted leading-relaxed",
        className
      )}
    >
      <ShieldAlert className="h-4 w-4 text-text-muted shrink-0 mt-0.5" />
      <div>
        <span className="font-semibold text-text uppercase tracking-wide mr-1.5">
          Statutory Risk Notice:
        </span>
        {children || (
          <span>
            Equity market investments involve operational, regulatory, and financial risks.
            Past financial results do not indicate future valuation or returns.
            Information is provided for educational and analytical purposes only.
          </span>
        )}
      </div>
    </div>
  );
};
