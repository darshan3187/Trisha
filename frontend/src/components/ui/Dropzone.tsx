import * as React from "react";
import { UploadCloud, FileText } from "lucide-react";
import { cn } from "@/lib/utils";

export interface DropzoneProps extends React.HTMLAttributes<HTMLDivElement> {
  maxSizeMB?: number;
  maxPages?: number;
  onFileSelect?: (file: File) => void;
  disabled?: boolean;
}

export const Dropzone: React.FC<DropzoneProps> = ({
  className,
  maxSizeMB = 50,
  maxPages = 600,
  onFileSelect,
  disabled = false,
  ...props
}) => {
  const [isDragOver, setIsDragOver] = React.useState(false);
  const inputRef = React.useRef<HTMLInputElement>(null);

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    if (!disabled) setIsDragOver(true);
  };

  const handleDragLeave = () => {
    setIsDragOver(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
    if (disabled) return;
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      onFileSelect?.(e.dataTransfer.files[0]);
    }
  };

  return (
    <div
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      onClick={() => !disabled && inputRef.current?.click()}
      className={cn(
        "relative flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-border bg-surface-subtle/50 px-6 py-12 text-center transition-all cursor-pointer hover:border-primary/50 hover:bg-surface-subtle",
        isDragOver && "border-primary bg-surface-subtle ring-4 ring-primary/5",
        disabled && "opacity-50 cursor-not-allowed hover:border-border hover:bg-surface-subtle/50",
        className
      )}
      {...props}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".pdf,application/pdf"
        className="sr-only"
        disabled={disabled}
        onChange={(e) => {
          if (e.target.files && e.target.files.length > 0) {
            onFileSelect?.(e.target.files[0]);
          }
        }}
      />
      <div className="flex h-14 w-14 items-center justify-center rounded-full bg-surface shadow-subtle border border-border/80 text-primary mb-4">
        <UploadCloud className="h-7 w-7 stroke-[1.75]" />
      </div>
      <h4 className="text-base font-semibold text-text mb-1">
        Upload Official DRHP or RHP PDF
      </h4>
      <p className="text-sm text-text-muted max-w-sm mb-4 leading-relaxed">
        Drag and drop your prospectus filing here, or click to browse.
      </p>
      <div className="flex flex-wrap items-center justify-center gap-2 text-xs text-text-subtle font-medium">
        <span className="inline-flex items-center gap-1 rounded bg-surface px-2 py-1 border border-border">
          <FileText className="h-3.5 w-3.5 text-text-muted" />
          PDF only (header verified)
        </span>
        <span className="rounded bg-surface px-2 py-1 border border-border">
          Max {maxSizeMB} MB
        </span>
        <span className="rounded bg-surface px-2 py-1 border border-border">
          Max {maxPages} pages
        </span>
      </div>
    </div>
  );
};
