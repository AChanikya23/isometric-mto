"use client";

import { useState } from "react";
import { getDrawingFileUrl } from "@/lib/api";
import { ZoomIn, ZoomOut, RotateCw, ExternalLink } from "lucide-react";

interface Props {
  jobId: string;
  filename: string;
  contentType: string;
}

export default function DrawingPreview({ jobId, filename, contentType }: Props) {
  const [zoom, setZoom] = useState(1);
  const [rotation, setRotation] = useState(0);
  const fileUrl = getDrawingFileUrl(jobId);
  const isPdf = contentType === "application/pdf";

  return (
    <div className="rounded-2xl bg-slate-900 border border-slate-800 overflow-hidden flex flex-col">
      {/* Toolbar */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800 shrink-0">
        <div className="flex items-center gap-2 min-w-0">
          <div className="w-2 h-2 rounded-full bg-blue-400 shrink-0" />
          <span className="text-xs text-slate-400 truncate font-mono">{filename}</span>
        </div>
        <div className="flex items-center gap-1 shrink-0">
          <button
            onClick={() => setZoom((z) => Math.max(0.4, z - 0.2))}
            className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-colors"
            title="Zoom out"
          >
            <ZoomOut size={14} />
          </button>
          <span className="text-xs text-slate-500 w-10 text-center tabular-nums">
            {Math.round(zoom * 100)}%
          </span>
          <button
            onClick={() => setZoom((z) => Math.min(3, z + 0.2))}
            className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-colors"
            title="Zoom in"
          >
            <ZoomIn size={14} />
          </button>
          <button
            onClick={() => setRotation((r) => (r + 90) % 360)}
            className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-colors"
            title="Rotate"
          >
            <RotateCw size={14} />
          </button>
          <a
            href={fileUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-colors"
            title="Open in new tab"
          >
            <ExternalLink size={14} />
          </a>
        </div>
      </div>

      {/* Preview area */}
      <div className="flex-1 overflow-auto bg-slate-950/50 min-h-[300px] flex items-center justify-center p-4">
        {isPdf ? (
          <iframe
            src={fileUrl}
            className="w-full h-full min-h-[500px] rounded border-0"
            title="Isometric Drawing Preview"
          />
        ) : (
          <div
            style={{
              transform: `scale(${zoom}) rotate(${rotation}deg)`,
              transformOrigin: "center center",
              transition: "transform 0.2s ease",
            }}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={fileUrl}
              alt="Isometric Drawing"
              className="max-w-full max-h-[60vh] object-contain rounded shadow-2xl"
              style={{ imageRendering: "crisp-edges" }}
            />
          </div>
        )}
      </div>
    </div>
  );
}
