import { afterEach, describe, expect, it, vi } from "vitest";

import { api, ApiError, toApiError } from "@/lib/api";

afterEach(() => vi.unstubAllGlobals());

describe("toApiError", () => {
  it("uses the server's error message and code", async () => {
    const response = new Response(
      JSON.stringify({ error: { code: "no_text", message: "Scanned PDFs require OCR." } }),
      { status: 422 },
    );
    const error = await toApiError(response);
    expect(error).toBeInstanceOf(ApiError);
    expect(error.message).toBe("Scanned PDFs require OCR.");
    expect(error.code).toBe("no_text");
    expect(error.status).toBe(422);
  });

  it("falls back to a generic message for non-JSON bodies", async () => {
    const error = await toApiError(new Response("<html>", { status: 502 }));
    expect(error.message).toBe("Request failed (502).");
  });
});

describe("api.chat", () => {
  it("posts the selected documents and question", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          answer: "30 days",
          insufficient_evidence: false,
          citations: [],
          mode: "demo",
        }),
        { status: 200 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    const result = await api.chat(["doc-1"], "Notice period?");
    expect(result.answer).toBe("30 days");
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toMatch(/\/api\/chat$/);
    expect(JSON.parse(init.body)).toEqual({ document_ids: ["doc-1"], question: "Notice period?" });
  });

  it("turns network failures into a readable error", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));
    await expect(api.listDocuments()).rejects.toMatchObject({ code: "network_error" });
  });
});
