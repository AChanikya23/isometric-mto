import UploadZone from "@/components/UploadZone";
import { ArrowRight, Zap, Shield, Download } from "lucide-react";

export default function HomePage() {
  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-16 space-y-20">
      {/* Hero */}
      <section className="text-center space-y-6 animate-fade-in-up">
        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full border border-blue-500/30 bg-blue-500/10 text-blue-300 text-xs font-medium">
          <Zap size={12} />
          Powered by Google Gemini Vision AI
        </div>

        <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight">
          Isometric Drawing
          <br />
          <span className="bg-gradient-to-r from-blue-400 via-cyan-400 to-violet-400 bg-clip-text text-transparent">
            → MTO Generator
          </span>
        </h1>

        <p className="text-lg text-slate-400 max-w-2xl mx-auto leading-relaxed">
          Upload a piping isometric drawing and automatically extract a complete{" "}
          <strong className="text-slate-300">Material Take-Off</strong> — every pipe, fitting,
          flange, valve, gasket, and bolt set — in seconds.
        </p>

        <div className="flex flex-wrap items-center justify-center gap-6 text-sm text-slate-500">
          {[
            { icon: <Shield size={14} />, text: "ASME B16.9 / B16.5 compliant" },
            { icon: <Download size={14} />, text: "CSV export" },
            { icon: <ArrowRight size={14} />, text: "PNG · JPEG · PDF" },
          ].map(({ icon, text }) => (
            <div key={text} className="flex items-center gap-1.5">
              {icon}
              {text}
            </div>
          ))}
        </div>
      </section>

      {/* Upload zone */}
      <section className="animate-fade-in-up" style={{ animationDelay: "0.1s" }}>
        <UploadZone />
      </section>

      {/* How it works */}
      <section
        className="grid sm:grid-cols-3 gap-6 animate-fade-in-up"
        style={{ animationDelay: "0.2s" }}
      >
        {[
          {
            step: "01",
            title: "Upload Drawing",
            desc: "Drop a PNG, JPEG, WebP, or PDF piping isometric. Up to 20 MB.",
            color: "blue",
          },
          {
            step: "02",
            title: "AI Extraction",
            desc: "Gemini Vision analyses the drawing and identifies every piping component using ASME vocabulary.",
            color: "violet",
          },
          {
            step: "03",
            title: "Structured MTO",
            desc: "Get a complete Material Take-Off table with quantities, specs, and CSV export.",
            color: "cyan",
          },
        ].map(({ step, title, desc, color }) => (
          <div
            key={step}
            className="relative p-6 rounded-2xl bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition-all duration-300 group"
          >
            <div className={`text-4xl font-bold text-${color}-500/20 group-hover:text-${color}-500/30 transition-colors mb-4`}>
              {step}
            </div>
            <h3 className="font-semibold text-slate-200 mb-2">{title}</h3>
            <p className="text-sm text-slate-500 leading-relaxed">{desc}</p>
          </div>
        ))}
      </section>
    </div>
  );
}
