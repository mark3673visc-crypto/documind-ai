/** Client-side pre-checks; the server re-validates everything. */
export function validateUpload(file: File, maxMb: number): string | null {
  const isPdf = file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf");
  if (!isPdf) return "Only PDF files are supported.";
  if (file.size === 0) return "The file is empty.";
  if (file.size > maxMb * 1024 * 1024) return `The file exceeds the ${maxMb} MB limit.`;
  return null;
}
