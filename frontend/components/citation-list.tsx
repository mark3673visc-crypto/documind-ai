"use client";

import { ChevronDown, FileText } from "lucide-react";
import { useState } from "react";

import { cn } from "@/lib/utils";
import type { Citation } from "@/types/api";

export function CitationList({
  citations,
  onNavigate,
}: {
  citations: Citation[];
  onNavigate: (citation: Citation) => void;
}) {
  const [open, setOpen] = useState(false);
  if (citations.length === 0) return null;
  // One chip per document page; the evidence list keeps every excerpt.
  const pages = citations.filter(
    (c, i) =>
      citations.findIndex(
        (other) => other.document_id === c.document_id && other.page_number === c.page_number,
      ) === i,
  );

  return (
    <div className="mt-3 space-y-2">
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="text-muted-foreground text-xs">Sources:</span>
        {pages.map((citation) => (
          <button
            key={`${citation.document_id}-${citation.page_number}`}
            type="button"
            onClick={() => onNavigate(citation)}
            className="bg-accent text-accent-foreground hover:bg-accent/70 focus-visible:ring-ring/50 inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium outline-none focus-visible:ring-[3px]"
            aria-label={`Go to page ${citation.page_number}`}
          >
            <FileText className="size-3" aria-hidden />
            Page {citation.page_number}
          </button>
        ))}
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          className="text-muted-foreground hover:text-foreground focus-visible:ring-ring/50 inline-flex items-center gap-0.5 rounded px-1 text-xs outline-none focus-visible:ring-[3px]"
        >
          {open ? "Hide evidence" : "Show evidence"}
          <ChevronDown className={cn("size-3 transition-transform", open && "rotate-180")} />
        </button>
      </div>
      {open && (
        <ul className="space-y-2">
          {citations.map((citation, index) => (
            <li key={`${citation.chunk_id}-${index}`}>
              <button
                type="button"
                onClick={() => onNavigate(citation)}
                className="border-brand/60 bg-muted/50 hover:bg-muted w-full rounded-r-md border-l-2 px-3 py-2 text-left text-xs"
              >
                <span className="text-muted-foreground mb-1 block font-medium">
                  Page {citation.page_number}
                </span>
                <q className="text-foreground/90 italic">{citation.excerpt}</q>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
