"use client";

import { AlertCircle, CheckCircle2, FileText, Loader2, RotateCw, Trash2 } from "lucide-react";

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { cn, formatBytes } from "@/lib/utils";
import type { DocumentInfo } from "@/types/api";

function StatusIcon({ status }: { status: DocumentInfo["status"] }) {
  if (status === "processing")
    return <Loader2 className="text-brand size-3.5 animate-spin" aria-label="Processing" />;
  if (status === "failed")
    return <AlertCircle className="text-destructive size-3.5" aria-label="Failed" />;
  return <CheckCircle2 className="text-success size-3.5" aria-label="Ready" />;
}

export function DocumentSidebar({
  documents,
  selectedId,
  canManage,
  onSelect,
  onDelete,
  onRetry,
}: {
  documents: DocumentInfo[];
  selectedId: string | null;
  canManage: boolean;
  onSelect: (id: string) => void;
  onDelete: (doc: DocumentInfo) => void;
  onRetry: (doc: DocumentInfo) => void;
}) {
  return (
    <nav aria-label="Documents" className="flex h-full flex-col">
      <div className="text-muted-foreground px-4 pt-4 pb-2 text-xs font-medium tracking-wide uppercase">
        Documents
      </div>
      {documents.length === 0 ? (
        <p className="text-muted-foreground px-4 py-2 text-sm">No documents yet.</p>
      ) : (
        <ul className="flex-1 space-y-0.5 overflow-y-auto px-2 pb-4">
          {documents.map((doc) => (
            <li key={doc.id} className="group relative">
              <button
                type="button"
                onClick={() => onSelect(doc.id)}
                aria-current={doc.id === selectedId ? "true" : undefined}
                className={cn(
                  "focus-visible:ring-ring/50 flex w-full items-start gap-2.5 rounded-md px-2 py-2 pr-16 text-left text-sm outline-none focus-visible:ring-[3px]",
                  doc.id === selectedId ? "bg-accent text-accent-foreground" : "hover:bg-muted",
                )}
              >
                <FileText className="text-muted-foreground mt-0.5 size-4 shrink-0" aria-hidden />
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-medium">{doc.filename}</span>
                  <span className="text-muted-foreground flex items-center gap-1.5 text-xs">
                    <StatusIcon status={doc.status} />
                    {doc.status === "ready"
                      ? `${doc.page_count} pages · ${formatBytes(doc.size_bytes)}`
                      : doc.status === "processing"
                        ? "Processing…"
                        : "Failed"}
                  </span>
                </span>
              </button>
              {canManage && (
                <div className="absolute top-1.5 right-1.5 flex gap-0.5 opacity-0 transition-opacity group-focus-within:opacity-100 group-hover:opacity-100">
                  {doc.status === "failed" && (
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      aria-label={`Retry ${doc.filename}`}
                      onClick={() => onRetry(doc)}
                    >
                      <RotateCw />
                    </Button>
                  )}
                  <AlertDialog>
                    <AlertDialogTrigger asChild>
                      <Button variant="ghost" size="icon-sm" aria-label={`Delete ${doc.filename}`}>
                        <Trash2 />
                      </Button>
                    </AlertDialogTrigger>
                    <AlertDialogContent>
                      <AlertDialogHeader>
                        <AlertDialogTitle>Delete this document?</AlertDialogTitle>
                        <AlertDialogDescription>
                          “{doc.filename}”, its extracted text and embeddings will be permanently
                          removed.
                        </AlertDialogDescription>
                      </AlertDialogHeader>
                      <AlertDialogFooter>
                        <AlertDialogCancel>Cancel</AlertDialogCancel>
                        <AlertDialogAction onClick={() => onDelete(doc)}>Delete</AlertDialogAction>
                      </AlertDialogFooter>
                    </AlertDialogContent>
                  </AlertDialog>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </nav>
  );
}
