/**
 * API client for the FastAPI backend.
 * Base URL is read from NEXT_PUBLIC_API_URL (defaults to localhost:8000).
 */

import type { MTOResponse, UploadResponse } from "@/types/mto";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/** Upload a drawing file and return the job_id */
export async function uploadDrawing(
  file: File,
  onProgress?: (pct: number) => void
): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);

  // Use XMLHttpRequest to get upload progress events
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();

    xhr.upload.addEventListener("progress", (e) => {
      if (e.lengthComputable && onProgress) {
        onProgress(Math.round((e.loaded / e.total) * 100));
      }
    });

    xhr.addEventListener("load", () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve(JSON.parse(xhr.responseText));
        } catch {
          reject(new Error("Invalid JSON from server"));
        }
      } else {
        try {
          const err = JSON.parse(xhr.responseText);
          reject(new Error(err.detail || `Upload failed: ${xhr.status}`));
        } catch {
          reject(new Error(`Upload failed: ${xhr.status}`));
        }
      }
    });

    xhr.addEventListener("error", () => reject(new Error("Network error during upload")));
    xhr.addEventListener("timeout", () => reject(new Error("Upload timed out")));

    xhr.open("POST", `${API_BASE}/api/upload`);
    xhr.timeout = 60000; // 60 s
    xhr.send(form);
  });
}

/** Poll for MTO result */
export async function getMTO(jobId: string): Promise<MTOResponse> {
  const res = await fetch(`${API_BASE}/api/mto/${jobId}`, { cache: "no-store" });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Failed to fetch MTO: ${res.status}`);
  }
  return res.json();
}

/** Return the URL for the uploaded drawing file (for <img> / <iframe> preview) */
export function getDrawingFileUrl(jobId: string): string {
  return `${API_BASE}/api/mto/${jobId}/file`;
}

/** Return the CSV download URL */
export function getCsvDownloadUrl(jobId: string): string {
  return `${API_BASE}/api/mto/${jobId}/csv`;
}

/** Poll until status is "done" or "error", calling onStatus on each poll */
export async function pollUntilDone(
  jobId: string,
  onStatus: (status: MTOResponse) => void,
  intervalMs = 1500,
  maxAttempts = 60
): Promise<MTOResponse> {
  for (let i = 0; i < maxAttempts; i++) {
    const data = await getMTO(jobId);
    onStatus(data);
    if (data.status === "done" || data.status === "error") {
      return data;
    }
    await new Promise((r) => setTimeout(r, intervalMs));
  }
  throw new Error("Processing timed out. Please try again.");
}
