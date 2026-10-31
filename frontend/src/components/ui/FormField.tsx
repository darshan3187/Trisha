import * as React from "react";
import { cn } from "@/lib/utils";

export interface FormFieldProps extends React.HTMLAttributes<HTMLDivElement> {
  label?: string;
  required?: boolean;
  error?: string;
  hint?: string;
  htmlFor?: string;
}

export const FormField: React.FC<FormFieldProps> = ({
  className,
  label,
  required,
  error,
  hint,
  htmlFor,
  children,
  ...props
}) => {
  return (
    <div className={cn("space-y-1.5", className)} {...props}>
      {label && (
        <label
          htmlFor={htmlFor}
          className="block text-sm font-medium text-text select-none"
        >
          {label}
          {required && (
            <span className="text-concern-high ml-1" aria-hidden="true">
              *
            </span>
          )}
        </label>
      )}
      {children}
      {error && <p className="text-xs text-concern-high font-medium">{error}</p>}
      {hint && !error && <p className="text-xs text-text-subtle">{hint}</p>}
    </div>
  );
};
