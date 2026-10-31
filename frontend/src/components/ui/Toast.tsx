import * as React from "react";
import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";
import { cn } from "@/lib/utils";

export interface ToastProps {
  type?: "info" | "success" | "warning" | "error";
  title: string;
  message?: string;
  onClose?: () => void;
  className?: string;
}

export const Toast: React.FC<ToastProps> = ({
  type = "info",
  title,
  message,
  onClose,
  className,
}) => {
  const icons = {
    info: <Info className="h-5 w-5 text-accent shrink-0" />,
    success: <CheckCircle2 className="h-5 w-5 text-concern-low shrink-0" />,
    warning: <AlertCircle className="h-5 w-5 text-concern-mod shrink-0" />,
    error: <AlertCircle className="h-5 w-5 text-concern-high shrink-0" />,
  };

  const borders = {
    info: "border-accent/40 bg-surface",
    success: "border-concern-low-border bg-concern-low-surface",
    warning: "border-concern-mod-border bg-concern-mod-surface",
    error: "border-concern-high-border bg-concern-high-surface",
  };

  return (
    <div
      role="alert"
      className={cn(
        "flex items-start gap-3 rounded-lg border p-4 shadow-elevated",
        borders[type],
        className
      )}
    >
      {icons[type]}
      <div className="flex-1 min-w-0">
        <h5 className="text-sm font-semibold text-text">{title}</h5>
        {message && (
          <p className="text-xs text-text-muted mt-0.5 leading-relaxed">
            {message}
          </p>
        )}
      </div>
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          className="rounded p-1 text-text-muted hover:text-text hover:bg-surface-subtle"
          aria-label="Dismiss alert"
        >
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  );
};
