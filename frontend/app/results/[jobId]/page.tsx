"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import type { MTOResponse } from "@/types/mto";
import { getMTO } from "@/lib/api";
import DrawingPreview from "@/components/DrawingPreview";
import MTOTable from "@/components/MTOTable";
import SummaryCards from "@/components/SummaryCards";
import MetadataPanel from "@/components/MetadataPanel";
import { ArrowLeft, Loader2, AlertCircle, RefreshCw } from "lucide-react";
import Link from "next/link";

const POLL_INTERVAL_MS = 2000;
const MAX_POLLS = 60; // 2 min timeout

export default function ResultsPage() {
  const params = useParams();
  const router = useRouter();
  const jobId = params.jobId as string;

  const [mto, setMto] = useState<MTOResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [pollCount, setPollCount] = useState(0);

  const fetchMTO = useCallback(async () => {
    try {
      const data = await getMTO(jobId);
      setMto(data);

      if (data.status === "done" || data.status === "error") {
        setLoading(false);
        if (data.status === "error") {
          setError(data.error || "An unknown error occurred during processing.");
        }
      }
      return data.status;
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to fetch results.");
      setLoading(false);
      return "error";
    }
  }, [jobId]);

  useEffect(() => {
    if (!jobId) {
      router.push("/");
      return;
    }

    let cancelled = false;
    let polls = 0;

    const poll = async () => {
      if (cancelled) return;
      const status = await fetchMTO();
      polls++;
      setPollCount(polls);

      if (status === "done" || status === "error" || polls >= MAX_POLLS) {
        if (polls >= MAX_POLLS && status !== "done") {
          setError("Processing timed out. Please try uploading again.");
          setLoading(false);
        }
        return;
      }

      if (!cancelled) {
        setTimeout(poll, POLL_INTERVAL_MS);
      }
    };

    poll();
    return () => { cancelled = true; };
  }, [jobId, fetchMTO, router]);

  // ── Loading state ──────────────────────────────────────────────────────────
  if (loading || (mto && mto.status !== "done" && mto.status !== "error")) {
    const statusLabel =
      mto?.status === "processing" ? "Analysing drawing with Gemini Vision…" :
      mto?.status === "pending" ? "Queued — starting pipeline…" :
      "Loading…";

    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center gap-6 px-4">
        <div className="relative">
          <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-blue-500/20 to-violet-500/20 border border-blue-500/20 flex items-center justify-center">
            <Loader2 size={36} className="text-blue-400 animate-spin" />
          </div>
          {/* Pulsing ring */}
          <div className="absolute inset-0 rounded-2xl bg-blue-500/10 animate-ping" />
        </div>

        <div className="text-center space-y-2">
          <p className="text-lg font-semibold text-slate-200">{statusLabel}</p>
          <p className="text-sm text-slate-500">
            This usually takes 15–60 seconds depending on drawing complexity.
          </p>
          {pollCount > 5 && (
            <p className="text-xs text-slate-600 font-mono">
              poll {pollCount}/{MAX_POLLS}
            </p>
          )}
        </div>

        {/* Animated dots */}
        <div className="flex gap-1.5">
          {[0, 1, 2].map((i) => (
            <div
              key={i}
              className="w-2 h-2 rounded-full bg-blue-500/40 animate-bounce"
              style={{ animationDelay: `${i * 0.15}s` }}
            />
          ))}
        </div>
      </div>
    );
  }

  // ── Error state ────────────────────────────────────────────────────────────
  if (error && (!mto || mto.items.length === 0)) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center gap-6 px-4">
        <div className="w-20 h-20 rounded-2xl bg-red-950/30 border border-red-800/50 flex items-center justify-center">
          <AlertCircle size={36} className="text-red-400" />
        </div>
        <div className="text-center space-y-2 max-w-md">
          <p className="text-lg font-semibold text-slate-200">Processing Failed</p>
          <p className="text-sm text-slate-400 bg-red-950/20 border border-red-800/30 rounded-xl p-4 font-mono">
            {error}
          </p>
        </div>
        <div className="flex gap-3">
          <Link
            href="/"
            className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-medium transition-colors"
          >
            <ArrowLeft size={14} />
            Try Another Drawing
          </Link>
          <button
            onClick={() => { setError(null); setLoading(true); fetchMTO(); }}
            className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium transition-colors"
          >
            <RefreshCw size={14} />
            Retry
          </button>
        </div>
      </div>
    );
  }

  if (!mto) return null;

  const meta = mto.drawing_meta;
  const isMock = meta?.is_mock ?? false;

  // ── Results ────────────────────────────────────────────────────────────────
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-fade-in-up">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 text-xs text-slate-500 hover:text-slate-300 transition-colors mb-2"
          >
            <ArrowLeft size={12} />
            Upload Another Drawing
          </Link>
          <h1 className="text-2xl font-bold text-slate-100">
            {meta?.drawing_no ? (
              <>Material Take-Off · <span className="text-blue-400 font-mono">{meta.drawing_no}</span></>
            ) : (
              "Material Take-Off"
            )}
          </h1>
          {meta?.line_number && (
            <p className="text-sm text-slate-400 font-mono">{meta.line_number}</p>
          )}
        </div>

        <div className="flex items-center gap-2 text-xs text-slate-500">
          <div className={`w-2 h-2 rounded-full ${isMock ? "bg-amber-400" : "bg-emerald-400"}`} />
          {isMock ? "Mock data (no API key)" : "Live AI extraction"}
        </div>
      </div>

      {/* Summary cards */}
      {mto.summary && (
        <SummaryCards summary={mto.summary} isMock={isMock} />
      )}

      {/* Side-by-side: drawing preview + metadata */}
      <div className="grid lg:grid-cols-[1fr_280px] gap-6">
        <DrawingPreview
          jobId={jobId}
          filename={meta?.drawing_no || "drawing"}
          contentType="image/png"
        />
        {meta && <MetadataPanel meta={meta} />}
      </div>

      {/* MTO Table */}
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <h2 className="text-lg font-semibold text-slate-200">MTO Items</h2>
          <span className="text-xs bg-slate-800 text-slate-400 border border-slate-700 rounded-full px-2 py-0.5">
            {mto.items.length} items
          </span>
        </div>
        <MTOTable items={mto.items} jobId={jobId} />
      </div>

      {/* Error banner (non-fatal: has data but also has error) */}
      {error && (
        <div className="flex items-start gap-3 p-4 rounded-xl bg-amber-950/30 border border-amber-700/40 text-amber-300 text-sm">
          <AlertCircle size={16} className="shrink-0 mt-0.5" />
          <p>{error}</p>
        </div>
      )}
    </div>
  );
}
