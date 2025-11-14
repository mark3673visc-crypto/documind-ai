// Copies the PDF.js worker that matches react-pdf's pdfjs-dist version into public/.
import { copyFileSync, mkdirSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";

const require = createRequire(import.meta.url);
const reactPdfDir = dirname(require.resolve("react-pdf/package.json"));
const worker = require.resolve("pdfjs-dist/build/pdf.worker.min.mjs", { paths: [reactPdfDir] });
mkdirSync("public", { recursive: true });
copyFileSync(worker, join("public", "pdf.worker.min.mjs"));
console.log("Copied PDF.js worker to public/pdf.worker.min.mjs");
