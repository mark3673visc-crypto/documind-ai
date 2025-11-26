import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { UploadDropzone } from "@/components/upload-dropzone";
import { validateUpload } from "@/lib/validate-upload";

const pdf = (size = 10, name = "contract.pdf") =>
  new File([new Uint8Array(size)], name, { type: "application/pdf" });

describe("validateUpload", () => {
  it("accepts a PDF within the limit", () => {
    expect(validateUpload(pdf(), 20)).toBeNull();
  });

  it("rejects other file types, empty files and oversized files", () => {
    expect(validateUpload(new File(["x"], "notes.txt", { type: "text/plain" }), 20)).toMatch(
      /Only PDF/,
    );
    expect(validateUpload(pdf(0), 20)).toMatch(/empty/);
    expect(validateUpload(pdf(2 * 1024 * 1024), 1)).toMatch(/1 MB/);
  });
});

describe("UploadDropzone", () => {
  const setup = () => {
    const onFile = vi.fn();
    const onError = vi.fn();
    render(
      <UploadDropzone
        maxMb={1}
        maxPages={100}
        uploading={false}
        onFile={onFile}
        onError={onError}
      />,
    );
    return { onFile, onError, input: screen.getByLabelText("Choose file") as HTMLInputElement };
  };

  it("shows the supported type and limits", () => {
    setup();
    expect(screen.getByText(/Text-based PDF · up to 1 MB · 100 pages/)).toBeInTheDocument();
  });

  it("passes a valid PDF to onFile", async () => {
    const { onFile, onError, input } = setup();
    await userEvent.upload(input, pdf());
    expect(onFile).toHaveBeenCalledOnce();
    expect(onError).not.toHaveBeenCalled();
  });

  it("reports an error for an oversized PDF", async () => {
    const { onFile, onError, input } = setup();
    await userEvent.upload(input, pdf(2 * 1024 * 1024));
    expect(onFile).not.toHaveBeenCalled();
    expect(onError).toHaveBeenCalledWith(expect.stringMatching(/1 MB/));
  });
});
