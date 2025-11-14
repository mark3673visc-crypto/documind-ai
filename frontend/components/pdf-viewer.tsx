"use client";

import { ChevronLeft, ChevronRight, Loader2, ZoomIn, ZoomOut } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Document, Page, pdfjs } from "react-pdf";
import "react-pdf/dist/Page/TextLayer.css";
import "react-pdf/dist/Page/AnnotationLayer.css";

import { Button } from "@/components/ui/button";

pdfjs.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.mjs";

export default function PdfViewer({
  url,
  page,
  onPageChange,
}: {
  url: string;
  page: number;
  onPageChange: (page: number) => void;
}) {
  const [numPages, setNumPages] = useState(0);
  const [scale, setScale] = useState(1);
  const [width, setWidth] = useState(640);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const element = containerRef.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) =>
      setWidth(Math.min(900, Math.max(280, entry.contentRect.width - 48))),
    );
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const go = (target: number) => onPageChange(Math.min(Math.max(1, target), numPages || 1));

  return (
    <div className="flex h-full flex-col">
      <div className="flex h-11 shrink-0 items-center justify-between border-b px-3">
        <div className="flex items-center gap-1">
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label="Previous page"
            disabled={page <= 1}
            onClick={() => go(page - 1)}
          >
            <ChevronLeft />
          </Button>
          <span
            role="status"
            aria-label="Current page"
            className="text-muted-foreground min-w-24 text-center text-sm tabular-nums"
          >
            Page {page} of {numPages || "–"}
          </span>
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label="Next page"
            disabled={!numPages || page >= numPages}
            onClick={() => go(page + 1)}
          >
            <ChevronRight />
          </Button>
        </div>
        <div className="flex items-center gap-1">
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label="Zoom out"
            disabled={scale <= 0.6}
            onClick={() => setScale((s) => Math.round((s - 0.2) * 10) / 10)}
          >
            <ZoomOut />
          </Button>
          <span className="text-muted-foreground w-12 text-center text-xs tabular-nums">
            {Math.round(scale * 100)}%
          </span>
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label="Zoom in"
            disabled={scale >= 2}
            onClick={() => setScale((s) => Math.round((s + 0.2) * 10) / 10)}
          >
            <ZoomIn />
          </Button>
        </div>
      </div>
      <div ref={containerRef} className="bg-muted/40 flex-1 overflow-auto p-6">
        <Document
          file={url}
          onLoadSuccess={({ numPages: n }) => {
            setNumPages(n);
            if (page > n) onPageChange(1);
          }}
          loading={
            <div className="text-muted-foreground flex items-center justify-center gap-2 py-24 text-sm">
              <Loader2 className="size-4 animate-spin" /> Loading document…
            </div>
          }
          error={
            <p className="text-destructive py-24 text-center text-sm">
              The PDF preview could not be loaded.
            </p>
          }
          className="flex justify-center"
        >
          <Page
            pageNumber={page}
            width={width}
            scale={scale}
            className="overflow-hidden rounded-md shadow-lg ring-1 ring-black/5"
          />
        </Document>
      </div>
    </div>
  );
}
