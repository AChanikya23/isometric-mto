"use client";

import { useCallback, useState } from "react";
import { useRouter } from "next/navigation";
import { uploadDrawing, pollUntilDone } from "@/lib/api";
import { Upload, FileImage, AlertCircle, CheckCircle, Loader2 } from "lucide-react";

const ACCEPTED_TYPES = ["image/png", "image/jpeg", "image/jpg", "image/webp", "application/pdf"];
const MAX_SIZE_MB = 20;

type Phase = "idle" | "uploading" | "processing" | "done" | "error";

interface Props {
  onComplete?: (jobId: string) => void;
}

export default function UploadZone({ onComplete }: Props) {
  const router = useRouter();
  const [phase, setPhase] = useState<Phase>("idle");
  const [uploadPct, setUploadPct] = useState(0);
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");
  const [dragOver, setDragOver] = useState(false);

  const processFile = useCallback(
    async (file: File) => {
      setError("");

      // Client-side validation
      if (!ACCEPTED_TYPES.includes(file.type)) {
        setError(`Unsupported file type: ${file.type}. Please upload PNG, JPEG, WebP, or PDF.`);
        return;
      }
      if (file.size > MAX_SIZE_MB * 1024 * 1024) {
        setError(`File is too large (${(file.size / 1024 / 1024).toFixed(1)} MB). Maximum is ${MAX_SIZE_MB} MB.`);
        return;
      }

      try {
        setPhase("uploading");
        setUploadPct(0);
        setStatusMsg("Uploading drawing…");

        const { job_id } = await uploadDrawing(file, setUploadPct);

        setPhase("processing");
        setUploadPct(100);
        setStatusMsg("AI pipeline running — extracting MTO…");

        await pollUntilDone(
          job_id,
          (data) => {
            if (data.status === "processing") setStatusMsg("Analysing drawing with Gemini Vision…");
          }
        );

        setPhase("done");
        setStatusMsg("Extraction complete!");
        if (onComplete) onComplete(job_id);
        router.push(`/results/${job_id}`);
      } catch (err: unknown) {
        setPhase("error");
        setError(err instanceof Error ? err.message : "An unexpected error occurred.");
      }
    },
    [router, onComplete]
  );

  const onFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) processFile(file);
  };

  const onDrop = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setDragOver(false);
      const file = e.dataTransfer.files?.[0];
      if (file) processFile(file);
    },
    [processFile]
  );

  const isLoading = phase === "uploading" || phase === "processing";

  return (
    <div className="w-full max-w-2xl mx-auto">
      {/* Drop zone */}
      <label htmlFor="file-input" className="block cursor-pointer">
        <div
          onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onDrop={onDrop}
          className={`
            relative flex flex-col items-center justify-center gap-6
            border-2 border-dashed rounded-2xl p-12 transition-all duration-300
            ${dragOver
              ? "border-blue-400 bg-blue-950/40 scale-[1.01]"
              : "border-slate-600 bg-slate-900/50 hover:border-blue-500 hover:bg-slate-800/50"
            }
            ${isLoading ? "pointer-events-none opacity-80" : ""}
          `}
        >
          {/* Icon */}
          <div className={`
            p-5 rounded-full transition-all duration-300
            ${dragOver ? "bg-blue-500/20 text-blue-400" : "bg-slate-800 text-slate-400"}
          `}>
            {isLoading ? (
              <Loader2 size={40} className="animate-spin text-blue-400" />
            ) : phase === "done" ? (
              <CheckCircle size={40} className="text-emerald-400" />
            ) : (
              <Upload size={40} />
            )}
          </div>

          {/* Text */}
          <div className="text-center space-y-2">
            <p className="text-xl font-semibold text-slate-200">
              {isLoading ? statusMsg : "Drop your isometric drawing here"}
            </p>
            {!isLoading && (
              <p className="text-sm text-slate-400">
                or{" "}
                <span className="text-blue-400 font-medium underline underline-offset-2">
                  browse to select a file
                </span>
              </p>
            )}
            <p className="text-xs text-slate-500 mt-2">
              Supports PNG · JPEG · WebP · PDF (single page) · Max 20 MB
            </p>
          </div>

          {/* Upload progress bar */}
          {isLoading && (
            <div className="w-full max-w-xs">
              <div className="flex justify-between text-xs text-slate-400 mb-1">
                <span>{phase === "uploading" ? "Uploading" : "Processing"}</span>
                {phase === "uploading" && <span>{uploadPct}%</span>}
              </div>
              <div className="h-1.5 bg-slate-700 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-blue-500 to-cyan-400 rounded-full transition-all duration-300"
                  style={{
                    width: phase === "processing" ? "100%" : `${uploadPct}%`,
                    animation: phase === "processing" ? "pulse 1.5s ease-in-out infinite" : undefined,
                  }}
                />
              </div>
            </div>
          )}

          {/* File icons row */}
          {!isLoading && (
            <div className="flex gap-3 items-center text-slate-600">
              {["PNG", "JPG", "PDF", "WebP"].map((ext) => (
                <div key={ext} className="flex items-center gap-1 text-xs border border-slate-700 rounded px-2 py-1">
                  <FileImage size={12} />
                  {ext}
                </div>
              ))}
            </div>
          )}
        </div>
      </label>

      <input
        id="file-input"
        type="file"
        accept=".png,.jpg,.jpeg,.webp,.pdf"
        className="sr-only"
        onChange={onFileInput}
        disabled={isLoading}
      />

      {/* Error message */}
      {error && (
        <div className="mt-4 flex items-start gap-3 p-4 rounded-xl bg-red-950/40 border border-red-800/50 text-red-300">
          <AlertCircle size={18} className="shrink-0 mt-0.5" />
          <p className="text-sm">{error}</p>
        </div>
      )}
    </div>
  );
}
