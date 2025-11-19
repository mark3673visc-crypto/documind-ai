"use client";

import { AlertTriangle, ArrowUp, FileText, Loader2, MessageSquare, Sparkles } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { CitationList } from "@/components/citation-list";
import { Markdown } from "@/components/markdown";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { api, ApiError } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { Citation, DocumentInfo, SummaryLength, SummaryResponse } from "@/types/api";

interface Message {
  id: number;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  insufficient?: boolean;
  error?: boolean;
}

let nextId = 1;

export function AssistantPanel({
  document,
  suggestions,
  onNavigate,
}: {
  document: DocumentInfo;
  suggestions: string[];
  onNavigate: (citation: Citation) => void;
}) {
  return (
    <Tabs defaultValue="chat" className="flex h-full flex-col gap-0">
      <div className="flex h-11 shrink-0 items-center border-b px-3">
        <TabsList className="h-8">
          <TabsTrigger value="chat" className="text-xs">
            <MessageSquare /> Ask
          </TabsTrigger>
          <TabsTrigger value="summary" className="text-xs">
            <Sparkles /> Summary
          </TabsTrigger>
        </TabsList>
      </div>
      {/* forceMount keeps chat history and summaries when switching tabs. */}
      <TabsContent
        value="chat"
        forceMount
        className="flex min-h-0 flex-col data-[state=inactive]:hidden"
      >
        <ChatTab document={document} suggestions={suggestions} onNavigate={onNavigate} />
      </TabsContent>
      <TabsContent
        value="summary"
        forceMount
        className="min-h-0 overflow-y-auto data-[state=inactive]:hidden"
      >
        <SummaryTab document={document} />
      </TabsContent>
    </Tabs>
  );
}

function ChatTab({
  document,
  suggestions,
  onNavigate,
}: {
  document: DocumentInfo;
  suggestions: string[];
  onNavigate: (citation: Citation) => void;
}) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [pending, setPending] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ behavior: "smooth", block: "end" });
  }, [messages, pending]);

  const ask = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || pending) return;
    setQuestion("");
    setMessages((m) => [...m, { id: nextId++, role: "user", content: trimmed }]);
    setPending(true);
    try {
      const response = await api.chat([document.id], trimmed);
      setMessages((m) => [
        ...m,
        {
          id: nextId++,
          role: "assistant",
          content: response.answer,
          citations: response.citations,
          insufficient: response.insufficient_evidence,
        },
      ]);
    } catch (error) {
      const message = error instanceof ApiError ? error.message : "Something went wrong.";
      setMessages((m) => [
        ...m,
        { id: nextId++, role: "assistant", content: message, error: true },
      ]);
    } finally {
      setPending(false);
    }
  };

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex-1 space-y-4 overflow-y-auto p-4" aria-live="polite">
        {messages.length === 0 && (
          <div className="space-y-3">
            <div className="text-muted-foreground text-sm">
              Ask a question about{" "}
              <span className="text-foreground font-medium">{document.filename}</span>. Answers cite
              the pages they come from.
            </div>
            {suggestions.length > 0 && (
              <div className="flex flex-col items-start gap-1.5">
                {suggestions.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => ask(s)}
                    className="hover:bg-accent hover:text-accent-foreground focus-visible:ring-ring/50 rounded-md border px-2.5 py-1.5 text-left text-xs outline-none focus-visible:ring-[3px]"
                  >
                    {s}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
        {messages.map((message) =>
          message.role === "user" ? (
            <div key={message.id} className="flex justify-end">
              <div className="bg-primary text-primary-foreground max-w-[85%] rounded-2xl rounded-br-sm px-3.5 py-2 text-sm">
                {message.content}
              </div>
            </div>
          ) : (
            <div key={message.id} className="max-w-full">
              {(message.insufficient || message.error) && (
                <div
                  className={cn(
                    "mb-1 flex items-center gap-1.5 text-xs font-medium",
                    message.error ? "text-destructive" : "text-amber-600 dark:text-amber-400",
                  )}
                >
                  <AlertTriangle className="size-3.5" />
                  {message.error ? "Request failed" : "Not enough evidence"}
                </div>
              )}
              <Markdown>{message.content}</Markdown>
              {message.citations && (
                <CitationList citations={message.citations} onNavigate={onNavigate} />
              )}
            </div>
          ),
        )}
        {pending && (
          <div className="text-muted-foreground flex items-center gap-2 text-sm">
            <Loader2 className="size-4 animate-spin" /> Searching the document…
          </div>
        )}
        <div ref={endRef} />
      </div>
      <form
        className="border-t p-3"
        onSubmit={(e) => {
          e.preventDefault();
          void ask(question);
        }}
      >
        <div className="relative">
          <label htmlFor="question" className="sr-only">
            Ask about this document
          </label>
          <Textarea
            id="question"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                void ask(question);
              }
            }}
            placeholder="Ask about this document…"
            rows={2}
            maxLength={2000}
            className="resize-none pr-12"
          />
          <Button
            type="submit"
            size="icon-sm"
            className="absolute right-2 bottom-2"
            disabled={!question.trim() || pending}
            aria-label="Send question"
          >
            <ArrowUp />
          </Button>
        </div>
      </form>
    </div>
  );
}

function SummaryTab({ document }: { document: DocumentInfo }) {
  const [length, setLength] = useState<SummaryLength>("short");
  const [results, setResults] = useState<Partial<Record<SummaryLength, SummaryResponse>>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const current = results[length];

  const generate = async (target: SummaryLength) => {
    setLength(target);
    if (results[target]) return;
    setLoading(true);
    setError(null);
    try {
      const response = await api.summarize(document.id, target);
      setResults((r) => ({ ...r, [target]: response }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not generate the summary.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4 p-4">
      <div className="flex gap-2">
        {(["short", "detailed"] as const).map((option) => (
          <Button
            key={option}
            size="sm"
            variant={length === option && (current || loading) ? "default" : "outline"}
            onClick={() => void generate(option)}
            disabled={loading}
          >
            {option === "short" ? "Concise" : "Detailed"}
          </Button>
        ))}
      </div>
      {loading && (
        <div className="text-muted-foreground flex items-center gap-2 text-sm">
          <Loader2 className="size-4 animate-spin" /> Reading all {document.page_count} pages…
        </div>
      )}
      {error && <p className="text-destructive text-sm">{error}</p>}
      {!loading && current && (
        <div>
          <Markdown>{current.summary}</Markdown>
          <p className="text-muted-foreground mt-4 flex items-center gap-1.5 text-xs">
            <FileText className="size-3" />
            Covers all {current.pages_covered} pages
            {current.source === "demo" && " · precomputed demo summary"}
            {current.source === "cached" && " · cached"}
          </p>
        </div>
      )}
      {!loading && !current && !error && (
        <p className="text-muted-foreground text-sm">
          Generate a summary grounded in the full document, not just a few retrieved passages.
        </p>
      )}
    </div>
  );
}
