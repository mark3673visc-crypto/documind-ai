"use client";

import { BookOpenCheck, FileSearch, Quote, Sparkles } from "lucide-react";

import { UploadDropzone } from "@/components/upload-dropzone";
import { Button } from "@/components/ui/button";
import type { Health } from "@/types/api";

const FEATURES = [
  { icon: Sparkles, title: "Summaries", text: "Concise or detailed, covering every page." },
  { icon: FileSearch, title: "Ask anything", text: "Semantic search finds the relevant passages." },
  { icon: Quote, title: "Verified citations", text: "Every answer links to its source page." },
];

export function Landing({
  health,
  uploading,
  fileInputRef,
  onFile,
  onError,
  onLoadSample,
}: {
  health: Health;
  uploading: boolean;
  fileInputRef: React.RefObject<HTMLInputElement | null>;
  onFile: (file: File) => void;
  onError: (message: string) => void;
  onLoadSample: () => void;
}) {
  return (
    <div className="flex h-full overflow-y-auto">
      <div className="m-auto w-full max-w-xl space-y-8 p-6 sm:p-10">
        <div className="space-y-3 text-center">
          <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
            Understand any document in seconds
          </h1>
          <p className="text-muted-foreground">
            Upload a PDF, get a grounded summary, and ask questions. Answers come with page
            citations you can click to verify.
          </p>
        </div>

        {health.uploads_enabled ? (
          <>
            <UploadDropzone
              maxMb={health.max_upload_mb}
              maxPages={health.max_document_pages}
              uploading={uploading}
              onFile={onFile}
              onError={onError}
              inputRef={fileInputRef}
            />
            <div className="text-center">
              <Button variant="link" onClick={onLoadSample}>
                <BookOpenCheck /> Or try the synthetic sample contract
              </Button>
            </div>
          </>
        ) : (
          <div className="bg-card rounded-xl border p-6 text-center text-sm">
            <p className="font-medium">Demo mode</p>
            <p className="text-muted-foreground mt-1">
              Select the sample document in the sidebar. Uploads are disabled in this public demo.
            </p>
          </div>
        )}

        <div className="grid gap-3 sm:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <div key={title} className="bg-card rounded-lg border p-4">
              <Icon className="text-brand mb-2 size-4" aria-hidden />
              <p className="text-sm font-medium">{title}</p>
              <p className="text-muted-foreground mt-0.5 text-xs">{text}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
