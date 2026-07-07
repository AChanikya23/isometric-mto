import type { MTOSummary } from "@/types/mto";
import { Ruler, Settings, Disc, Gauge, Package, Wrench, GitBranch, Flame } from "lucide-react";

interface Props {
  summary: MTOSummary;
  isMock: boolean;
}

interface CardProps {
  label: string;
  value: string | number;
  unit?: string;
  icon: React.ReactNode;
  colorClass: string;
  bgClass: string;
}

function Card({ label, value, unit, icon, colorClass, bgClass }: CardProps) {
  return (
    <div className="relative overflow-hidden rounded-2xl bg-slate-900 border border-slate-800 p-5 flex flex-col gap-3 group hover:border-slate-700 transition-all duration-300">
      <div className="absolute inset-0 bg-gradient-to-br from-white/[0.02] to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300" />

      <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${bgClass} ${colorClass}`}>
        {icon}
      </div>

      <div>
        <p className="text-2xl font-bold text-white tabular-nums">
          {value}
          {unit && <span className="text-sm font-normal text-slate-400 ml-1">{unit}</span>}
        </p>
        <p className="text-xs text-slate-500 mt-0.5 uppercase tracking-wider font-medium">{label}</p>
      </div>
    </div>
  );
}

export default function SummaryCards({ summary, isMock }: Props) {
  const cards: Omit<CardProps, "">[] = [
    { label: "Pipe Length", value: summary.total_pipe_length_m.toFixed(2), unit: "m", icon: <Ruler size={20} />, colorClass: "text-blue-400", bgClass: "bg-blue-500/10" },
    { label: "Fittings", value: summary.fittings, unit: "EA", icon: <Settings size={20} />, colorClass: "text-violet-400", bgClass: "bg-violet-500/10" },
    { label: "Flanges", value: summary.flanges, unit: "EA", icon: <Disc size={20} />, colorClass: "text-cyan-400", bgClass: "bg-cyan-500/10" },
    { label: "Valves", value: summary.valves, unit: "EA", icon: <Gauge size={20} />, colorClass: "text-emerald-400", bgClass: "bg-emerald-500/10" },
    { label: "Gaskets", value: summary.gaskets, unit: "EA", icon: <Package size={20} />, colorClass: "text-pink-400", bgClass: "bg-pink-500/10" },
    { label: "Bolt Sets", value: summary.bolt_sets, unit: "SET", icon: <Wrench size={20} />, colorClass: "text-orange-400", bgClass: "bg-orange-500/10" },
    { label: "Supports", value: summary.supports, unit: "EA", icon: <GitBranch size={20} />, colorClass: "text-teal-400", bgClass: "bg-teal-500/10" },
    { label: "Field Welds", value: summary.field_welds, unit: "FW", icon: <Flame size={20} />, colorClass: "text-red-400", bgClass: "bg-red-500/10" },
  ];

  return (
    <div className="space-y-4">
      {isMock && (
        <div className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-amber-950/30 border border-amber-700/40 text-amber-300 text-sm">
          <span className="font-bold text-amber-400">⚠ MOCK DATA</span>
          <span className="text-amber-400/70">— Set GEMINI_API_KEY in backend/.env for live extraction</span>
        </div>
      )}

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {cards.map((card) => (
          <Card key={card.label} {...card} />
        ))}
      </div>
    </div>
  );
}
