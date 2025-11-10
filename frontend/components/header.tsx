"use client";

import { FileSearch, Upload } from "lucide-react";

import { ThemeToggle } from "@/components/theme-toggle";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import type { Health } from "@/types/api";

const GITHUB_URL = "https://github.com/mark3673visc-crypto/documind-ai";

const MODE_LABEL: Record<Health["mode"], string> = {
  demo: "Demo mode",
  live: "Live · Gemini",
  local: "Local · Ollama",
};

const MODE_HELP: Record<Health["mode"], string> = {
  demo: "Precomputed answers for the bundled synthetic sample. No AI calls, no uploads.",
  live: "Real ingestion and answers using the Gemini API (free tier).",
  local: "Real ingestion and answers using local Ollama models.",
};

function GitHubIcon(props: React.SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" {...props}>
      <path d="M12 .5a11.5 11.5 0 0 0-3.64 22.41c.58.1.79-.25.79-.56v-2c-3.2.7-3.88-1.37-3.88-1.37-.53-1.33-1.28-1.69-1.28-1.69-1.05-.71.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.71 1.26 3.37.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.68 0-1.26.45-2.28 1.19-3.09-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.77 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.83 1.19 3.09 0 4.41-2.69 5.38-5.25 5.67.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 12 .5Z" />
    </svg>
  );
}

export function Header({
  health,
  onUploadClick,
}: {
  health: Health | null;
  onUploadClick: () => void;
}) {
  return (
    <header className="bg-card/60 flex h-14 shrink-0 items-center gap-3 border-b px-4 backdrop-blur">
      <div className="flex items-center gap-2">
        <div className="bg-primary text-primary-foreground flex size-7 items-center justify-center rounded-md">
          <FileSearch className="size-4" aria-hidden />
        </div>
        <span className="font-semibold tracking-tight">DocuMind</span>
      </div>
      {health && (
        <Tooltip>
          <TooltipTrigger asChild>
            <Badge variant={health.mode === "demo" ? "secondary" : "default"} tabIndex={0}>
              {MODE_LABEL[health.mode]}
            </Badge>
          </TooltipTrigger>
          <TooltipContent className="max-w-64">{MODE_HELP[health.mode]}</TooltipContent>
        </Tooltip>
      )}
      <div className="ml-auto flex items-center gap-1">
        {health?.uploads_enabled && (
          <Button size="sm" onClick={onUploadClick} className="mr-1">
            <Upload /> <span className="hidden sm:inline">Upload document</span>
          </Button>
        )}
        <ThemeToggle />
        <Button variant="ghost" size="icon-sm" asChild>
          <a href={GITHUB_URL} target="_blank" rel="noreferrer" aria-label="View source on GitHub">
            <GitHubIcon className="size-4" />
          </a>
        </Button>
      </div>
    </header>
  );
}
