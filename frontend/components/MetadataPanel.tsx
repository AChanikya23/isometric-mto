import type { DrawingMeta } from "@/types/mto";
import { FileText, Hash, GitCommit, Gauge, Layers, Thermometer, Tag } from "lucide-react";

interface Props {
  meta: DrawingMeta;
}

interface FieldProps {
  label: string;
  value: string | null | undefined;
  icon: React.ReactNode;
}

function Field({ label, value, icon }: FieldProps) {
  if (!value) return null;
  return (
    <div className="flex items-start gap-3 py-2.5 border-b border-slate-800 last:border-0">
      <div className="text-slate-500 mt-0.5 shrink-0">{icon}</div>
      <div className="min-w-0">
        <p className="text-xs text-slate-500 uppercase tracking-wider font-medium">{label}</p>
        <p className="text-sm text-slate-200 font-mono mt-0.5 truncate" title={value}>
          {value}
        </p>
      </div>
    </div>
  );
}

export default function MetadataPanel({ meta }: Props) {
  return (
    <div className="rounded-2xl bg-slate-900 border border-slate-800 overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-800 flex items-center gap-2">
        <FileText size={16} className="text-blue-400" />
        <h3 className="text-sm font-semibold text-slate-200">Drawing Metadata</h3>
        {meta.is_mock && (
          <span className="ml-auto text-xs bg-amber-500/10 text-amber-400 border border-amber-500/20 rounded-full px-2 py-0.5">
            MOCK
          </span>
        )}
      </div>

      <div className="px-5 py-1 divide-y-0">
        <Field label="Drawing No." value={meta.drawing_no} icon={<Hash size={14} />} />
        <Field label="Revision" value={meta.revision} icon={<GitCommit size={14} />} />
        <Field label="Line Number" value={meta.line_number} icon={<Tag size={14} />} />
        <Field label="Nominal Pipe Size" value={meta.nps} icon={<Gauge size={14} />} />
        <Field label="Material Class" value={meta.material_class} icon={<Layers size={14} />} />
        <Field label="Service" value={meta.service} icon={<FileText size={14} />} />
        <Field label="Design Pressure" value={meta.design_pressure} icon={<Gauge size={14} />} />
        <Field label="Design Temperature" value={meta.design_temperature} icon={<Thermometer size={14} />} />
        <Field label="Project" value={meta.project} icon={<FileText size={14} />} />
        <Field label="Sheet" value={meta.sheet} icon={<FileText size={14} />} />
      </div>

      {Object.values(meta).every((v) => !v || v === false) && (
        <p className="px-5 py-4 text-sm text-slate-500 italic">
          No title block metadata could be extracted from this drawing.
        </p>
      )}
    </div>
  );
}
