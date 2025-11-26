"use client";

import { AlertCircle, BookOpen, Files, Loader2, MessageSquare, RotateCw } from "lucide-react";
import dynamic from "next/dynamic";
import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";

import { AssistantPanel } from "@/components/assistant-panel";
import { DocumentSidebar } from "@/components/document-sidebar";
import { Header } from "@/components/header";
import { Landing } from "@/components/landing";
import { Button } from "@/components/ui/button";
import { api, ApiError } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { Citation, DocumentInfo, Health } from "@/types/api";

const PdfViewer = dynamic(() => import("@/components/pdf-viewer"), {
  ssr: false,
  loading: () => (
    <div className="text-muted-foreground flex h-full items-center justify-center gap-2 text-sm">
      <Loader2 className="size-4 animate-spin" /> Loading viewer…
    </div>
  ),
});

type MobilePanel = "documents" | "viewer" | "assistant";

const errorMessage = (e: unknown) => (e instanceof ApiError ? e.message : "Something went wrong.");

export function Workspace() {
  const [health, setHealth] = useState<Health | null>(null);
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [uploading, setUploading] = useState(false);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [mobilePanel, setMobilePanel] = useState<MobilePanel>("viewer");
  const fileInputRef = useRef<HTMLInputElement>(null);

  const selected = documents.find((d) => d.id === selectedId) ?? null;

  const refresh = useCallback(async () => {
    const docs = await api.listDocuments();
    setDocuments(docs);
    return docs;
  }, []);

  const load = useCallback(async () => {
    try {
      const [healthInfo, docs] = await Promise.all([api.health(), refresh()]);
      setHealth(healthInfo);
      if (healthInfo.mode === "demo" && docs[0]) setSelectedId(docs[0].id);
      api
        .sampleQuestions()
        .then(setSuggestions)
        .catch(() => setSuggestions([]));
    } catch (e) {
      setLoadError(errorMessage(e));
    } finally {
      setLoading(false);
    }
  }, [refresh]);

  useEffect(() => {
    // Initial load; state updates happen asynchronously after the requests resolve.
    const timer = setTimeout(() => void load(), 0);
    return () => clearTimeout(timer);
  }, [load]);

  // Poll while any document is processing.
  const processing = documents.some((d) => d.status === "processing");
  useEffect(() => {
    if (!processing) return;
    const timer = setInterval(async () => {
      try {
        const before = new Map(documents.map((d) => [d.id, d.status]));
        const docs = await refresh();
        for (const doc of docs) {
          if (before.get(doc.id) === "processing" && doc.status === "ready")
            toast.success(`“${doc.filename}” is ready`);
          if (before.get(doc.id) === "processing" && doc.status === "failed")
            toast.error(doc.error_message ?? `“${doc.filename}” failed to process`);
        }
      } catch {
        // transient; next tick retries
      }
    }, 2000);
    return () => clearInterval(timer);
  }, [processing, documents, refresh]);

  const select = (id: string) => {
    setSelectedId(id);
    setPage(1);
    setMobilePanel("viewer");
  };

  const upload = async (file: File) => {
    setUploading(true);
    try {
      const doc = await api.uploadDocument(file);
      await refresh();
      select(doc.id);
      toast.info(doc.status === "ready" ? "Document already uploaded" : "Processing document…");
    } catch (e) {
      toast.error(errorMessage(e));
    } finally {
      setUploading(false);
    }
  };

  const loadSample = async () => {
    try {
      const doc = await api.loadSample();
      await refresh();
      select(doc.id);
    } catch (e) {
      toast.error(errorMessage(e));
    }
  };

  const remove = async (doc: DocumentInfo) => {
    try {
      await api.deleteDocument(doc.id);
      if (selectedId === doc.id) setSelectedId(null);
      await refresh();
      toast.success("Document deleted");
    } catch (e) {
      toast.error(errorMessage(e));
    }
  };

  const retry = async (doc: DocumentInfo) => {
    try {
      await api.reprocessDocument(doc.id);
      await refresh();
    } catch (e) {
      toast.error(errorMessage(e));
    }
  };

  const navigate = (citation: Citation) => {
    if (citation.document_id !== selectedId) setSelectedId(citation.document_id);
    setPage(citation.page_number);
    setMobilePanel("viewer");
  };

  if (loading) {
    return (
      <div className="text-muted-foreground flex h-dvh items-center justify-center gap-2 text-sm">
        <Loader2 className="size-4 animate-spin" /> Loading DocuMind…
      </div>
    );
  }

  if (loadError || !health) {
    return (
      <div className="flex h-dvh flex-col items-center justify-center gap-3 p-6 text-center">
        <AlertCircle className="text-destructive size-6" />
        <p className="max-w-md text-sm">{loadError}</p>
        <Button
          variant="outline"
          size="sm"
          onClick={() => {
            setLoading(true);
            setLoadError(null);
            void load();
          }}
        >
          <RotateCw /> Retry
        </Button>
      </div>
    );
  }

  const canManage = health.uploads_enabled;

  return (
    <div className="flex h-dvh flex-col">
      <Header health={health} onUploadClick={() => fileInputRef.current?.click()} />
      <div className="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-[260px_minmax(0,1fr)_400px]">
        <aside
          className={cn(
            "bg-card/40 min-h-0 border-r lg:block",
            mobilePanel === "documents" ? "block" : "hidden",
          )}
        >
          <DocumentSidebar
            documents={documents}
            selectedId={selectedId}
            canManage={canManage}
            onSelect={select}
            onDelete={remove}
            onRetry={retry}
          />
        </aside>

        <main
          className={cn("min-h-0 lg:block", mobilePanel === "viewer" ? "block" : "hidden")}
          aria-label="Document viewer"
        >
          {selected?.status === "ready" ? (
            <PdfViewer url={api.fileUrl(selected.id)} page={page} onPageChange={setPage} />
          ) : selected?.status === "processing" ? (
            <StatusMessage icon={<Loader2 className="text-brand size-6 animate-spin" />}>
              Extracting text and building the search index for “{selected.filename}”…
            </StatusMessage>
          ) : selected?.status === "failed" ? (
            <StatusMessage icon={<AlertCircle className="text-destructive size-6" />}>
              <span className="block">{selected.error_message ?? "Processing failed."}</span>
              <Button
                variant="outline"
                size="sm"
                className="mt-3"
                onClick={() => void retry(selected)}
              >
                <RotateCw /> Retry
              </Button>
            </StatusMessage>
          ) : (
            <Landing
              health={health}
              uploading={uploading}
              fileInputRef={fileInputRef}
              onFile={upload}
              onError={(m) => toast.error(m)}
              onLoadSample={loadSample}
            />
          )}
        </main>

        <aside
          className={cn(
            "bg-card/40 min-h-0 border-l lg:block",
            mobilePanel === "assistant" ? "block" : "hidden",
          )}
          aria-label="AI assistant"
        >
          {selected?.status === "ready" ? (
            <AssistantPanel
              key={selected.id}
              document={selected}
              suggestions={selected.is_sample ? suggestions : []}
              onNavigate={navigate}
            />
          ) : (
            <StatusMessage icon={<MessageSquare className="text-muted-foreground size-6" />}>
              Select a ready document to ask questions and generate summaries.
            </StatusMessage>
          )}
        </aside>
      </div>

      {/* Hidden input used by the header upload button when the dropzone is not visible. */}
      {selected && canManage && (
        <input
          ref={fileInputRef}
          type="file"
          accept="application/pdf,.pdf"
          className="sr-only"
          tabIndex={-1}
          aria-hidden
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void upload(file);
            e.target.value = "";
          }}
        />
      )}

      <nav
        aria-label="Panels"
        className="bg-card grid h-14 shrink-0 grid-cols-3 border-t lg:hidden"
      >
        {(
          [
            ["documents", "Documents", Files],
            ["viewer", "Document", BookOpen],
            ["assistant", "Assistant", MessageSquare],
          ] as const
        ).map(([key, label, Icon]) => (
          <button
            key={key}
            type="button"
            onClick={() => setMobilePanel(key)}
            aria-current={mobilePanel === key ? "page" : undefined}
            className={cn(
              "flex flex-col items-center justify-center gap-0.5 text-xs",
              mobilePanel === key ? "text-primary" : "text-muted-foreground",
            )}
          >
            <Icon className="size-4" />
            {label}
          </button>
        ))}
      </nav>
    </div>
  );
}

function StatusMessage({ icon, children }: { icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="text-muted-foreground flex h-full flex-col items-center justify-center gap-3 p-8 text-center text-sm">
      {icon}
      <div className="max-w-sm">{children}</div>
    </div>
  );
}
