"use client";

import { FileUp, Loader2 } from "lucide-react";
import { useRef, useState } from "react";

import { validateUpload } from "@/lib/validate-upload";
import { cn } from "@/lib/utils";

export function UploadDropzone({
  maxMb,
  maxPages,
  uploading,
  onFile,
  onError,
  inputRef,
}: {
  maxMb: number;
  maxPages: number;
  uploading: boolean;
  onFile: (file: File) => void;
  onError: (message: string) => void;
  inputRef?: React.RefObject<HTMLInputElement | null>;
}) {
  const localRef = useRef<HTMLInputElement>(null);
  const ref = inputRef ?? localRef;
  const [dragging, setDragging] = useState(false);

  const handle = (file: File | undefined) => {
    if (!file) return;
    const problem = validateUpload(file, maxMb);
    if (problem) onError(problem);
    else onFile(file);
  };

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragging(false);
        handle(e.dataTransfer.files[0]);
      }}
      className={cn(
        "flex flex-col items-center gap-3 rounded-xl border-2 border-dashed p-8 text-center transition-colors",
        dragging ? "border-brand bg-accent/50" : "border-border",
      )}
    >
      <div className="bg-accent text-accent-foreground flex size-11 items-center justify-center rounded-full">
        {uploading ? <Loader2 className="size-5 animate-spin" /> : <FileUp className="size-5" />}
      </div>
      <div>
        <p className="font-medium">Drop a PDF here</p>
        <p className="text-muted-foreground mt-1 text-sm">
          Text-based PDF · up to {maxMb} MB · {maxPages} pages
        </p>
      </div>
      <label
        className={cn(
          "border-input bg-card hover:bg-accent focus-within:ring-ring/50 cursor-pointer rounded-md border px-3 py-1.5 text-sm font-medium focus-within:ring-[3px]",
          uploading && "pointer-events-none opacity-50",
        )}
      >
        Choose file
        <input
          ref={ref}
          type="file"
          accept="application/pdf,.pdf"
          className="sr-only"
          disabled={uploading}
          onChange={(e) => {
            handle(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
      </label>
      <p className="text-muted-foreground max-w-sm text-xs">
        Document text is sent to the configured AI provider. Don&apos;t upload confidential or
        personal documents to a public free-tier deployment.
      </p>
    </div>
  );
}
