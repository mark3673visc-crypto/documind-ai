import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { CitationList } from "@/components/citation-list";
import type { Citation } from "@/types/api";

const citations: Citation[] = [
  { document_id: "d1", chunk_id: "c1", page_number: 4, excerpt: "8.1 Thirty days of notice." },
  {
    document_id: "d1",
    chunk_id: "c1",
    page_number: 4,
    excerpt: "8.2 Seven days during probation.",
  },
  { document_id: "d1", chunk_id: "c2", page_number: 2, excerpt: "3.1 Salary of $120,000." },
];

describe("CitationList", () => {
  it("renders one chip per page and navigates to the cited page", async () => {
    const onNavigate = vi.fn();
    render(<CitationList citations={citations} onNavigate={onNavigate} />);

    expect(screen.getAllByRole("button", { name: /Go to page/ })).toHaveLength(2);
    await userEvent.click(screen.getByRole("button", { name: "Go to page 2" }));
    expect(onNavigate).toHaveBeenCalledWith(citations[2]);
  });

  it("expands every evidence excerpt on demand", async () => {
    render(<CitationList citations={citations} onNavigate={() => {}} />);
    expect(screen.queryByText(/Seven days during probation/)).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Show evidence" }));
    expect(screen.getByText(/Thirty days of notice/)).toBeInTheDocument();
    expect(screen.getByText(/Seven days during probation/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Hide evidence/ })).toHaveAttribute(
      "aria-expanded",
      "true",
    );
  });

  it("renders nothing without citations", () => {
    const { container } = render(<CitationList citations={[]} onNavigate={() => {}} />);
    expect(container).toBeEmptyDOMElement();
  });
});
