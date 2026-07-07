"use client";

import { useState, useMemo } from "react";
import type { MTOItem, Category } from "@/types/mto";
import { getCsvDownloadUrl } from "@/lib/api";
import { Download, ChevronUp, ChevronDown, ChevronsUpDown } from "lucide-react";

interface Props {
  items: MTOItem[];
  jobId: string;
}

const CATEGORY_COLORS: Record<Category, string> = {
  PIPE:       "bg-blue-500/10 text-blue-300 border-blue-500/20",
  FITTING:    "bg-violet-500/10 text-violet-300 border-violet-500/20",
  FLANGE:     "bg-cyan-500/10 text-cyan-300 border-cyan-500/20",
  VALVE:      "bg-emerald-500/10 text-emerald-300 border-emerald-500/20",
  GASKET:     "bg-pink-500/10 text-pink-300 border-pink-500/20",
  BOLT:       "bg-orange-500/10 text-orange-300 border-orange-500/20",
  SUPPORT:    "bg-teal-500/10 text-teal-300 border-teal-500/20",
  INSTRUMENT: "bg-yellow-500/10 text-yellow-300 border-yellow-500/20",
};

function ConfidenceBadge({ value }: { value: number | null }) {
  if (value === null) return <span className="text-slate-600">—</span>;
  const pct = Math.round(value * 100);
  const color =
    pct >= 90 ? "text-emerald-400" :
    pct >= 70 ? "text-yellow-400" :
                "text-red-400";
  const barW = `${pct}%`;
  return (
    <div className="flex items-center gap-2">
      <div className="w-12 h-1 bg-slate-700 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full ${pct >= 90 ? "bg-emerald-400" : pct >= 70 ? "bg-yellow-400" : "bg-red-400"}`}
          style={{ width: barW }}
        />
      </div>
      <span className={`text-xs tabular-nums font-medium ${color}`}>{pct}%</span>
    </div>
  );
}

type SortKey = keyof MTOItem;
type SortDir = "asc" | "desc" | null;

export default function MTOTable({ items, jobId }: Props) {
  const [sortKey, setSortKey] = useState<SortKey | null>(null);
  const [sortDir, setSortDir] = useState<SortDir>(null);
  const [filterCategory, setFilterCategory] = useState<Category | "ALL">("ALL");

  const categories = useMemo(
    () => Array.from(new Set(items.map((i) => i.category))),
    [items]
  );

  const filtered = useMemo(
    () => (filterCategory === "ALL" ? items : items.filter((i) => i.category === filterCategory)),
    [items, filterCategory]
  );

  const sorted = useMemo(() => {
    if (!sortKey || !sortDir) return filtered;
    return [...filtered].sort((a, b) => {
      const av = a[sortKey] ?? "";
      const bv = b[sortKey] ?? "";
      const cmp = av < bv ? -1 : av > bv ? 1 : 0;
      return sortDir === "asc" ? cmp : -cmp;
    });
  }, [filtered, sortKey, sortDir]);

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir(sortDir === "asc" ? "desc" : sortDir === "desc" ? null : "asc");
      if (sortDir === "desc") setSortKey(null);
    } else {
      setSortKey(key);
      setSortDir("asc");
    }
  };

  const SortIcon = ({ col }: { col: SortKey }) => {
    if (sortKey !== col) return <ChevronsUpDown size={12} className="text-slate-600" />;
    return sortDir === "asc"
      ? <ChevronUp size={12} className="text-blue-400" />
      : <ChevronDown size={12} className="text-blue-400" />;
  };

  const cols: { key: SortKey; label: string; align?: string }[] = [
    { key: "item_no", label: "#" },
    { key: "category", label: "Category" },
    { key: "description", label: "Description" },
    { key: "size_nps", label: "Size NPS" },
    { key: "schedule_rating", label: "Sched / Rating" },
    { key: "material_spec", label: "Material" },
    { key: "end_type", label: "End" },
    { key: "quantity", label: "Qty", align: "text-right" },
    { key: "unit", label: "Unit" },
    { key: "length_m", label: "Length (m)", align: "text-right" },
    { key: "confidence", label: "Confidence" },
    { key: "remarks", label: "Remarks" },
  ];

  return (
    <div className="space-y-3">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center gap-2 justify-between">
        {/* Category filter */}
        <div className="flex flex-wrap gap-1.5">
          {(["ALL", ...categories] as (Category | "ALL")[]).map((cat) => (
            <button
              key={cat}
              onClick={() => setFilterCategory(cat)}
              className={`text-xs px-3 py-1 rounded-full border transition-all duration-150 font-medium ${
                filterCategory === cat
                  ? "bg-blue-600 border-blue-500 text-white"
                  : "border-slate-700 text-slate-400 hover:border-slate-500 hover:text-slate-200"
              }`}
            >
              {cat}
              {cat !== "ALL" && (
                <span className="ml-1 opacity-60">
                  ({items.filter((i) => i.category === cat).reduce((s, i) => s + i.quantity, 0)})
                </span>
              )}
            </button>
          ))}
        </div>

        {/* CSV download */}
        <a
          href={getCsvDownloadUrl(jobId)}
          download
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-medium transition-colors duration-150"
          id="csv-export-btn"
        >
          <Download size={14} />
          Export CSV
        </a>
      </div>

      {/* Table */}
      <div className="rounded-2xl border border-slate-800 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-900/80 border-b border-slate-800">
                {cols.map((col) => (
                  <th
                    key={col.key}
                    onClick={() => handleSort(col.key)}
                    className={`px-4 py-3 text-left text-xs font-semibold text-slate-400 uppercase tracking-wider cursor-pointer select-none whitespace-nowrap hover:text-slate-200 transition-colors ${col.align || ""}`}
                  >
                    <div className="flex items-center gap-1">
                      {col.label}
                      <SortIcon col={col.key} />
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50">
              {sorted.map((item) => (
                <tr
                  key={item.item_no}
                  className="hover:bg-slate-800/30 transition-colors duration-100"
                >
                  <td className="px-4 py-3 text-slate-500 tabular-nums">{item.item_no}</td>
                  <td className="px-4 py-3">
                    <span className={`inline-flex items-center px-2 py-0.5 rounded-full border text-xs font-medium ${CATEGORY_COLORS[item.category]}`}>
                      {item.category}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-200 max-w-xs">
                    <p className="truncate" title={item.description}>{item.description}</p>
                  </td>
                  <td className="px-4 py-3 text-slate-300 font-mono whitespace-nowrap">{item.size_nps}</td>
                  <td className="px-4 py-3 text-slate-400 whitespace-nowrap">{item.schedule_rating || "—"}</td>
                  <td className="px-4 py-3 text-slate-400 max-w-[180px]">
                    <p className="truncate text-xs" title={item.material_spec || ""}>{item.material_spec || "—"}</p>
                  </td>
                  <td className="px-4 py-3 text-slate-400 font-mono text-xs">{item.end_type || "—"}</td>
                  <td className="px-4 py-3 text-slate-200 tabular-nums text-right font-medium">{item.quantity}</td>
                  <td className="px-4 py-3 text-slate-500 text-xs">{item.unit}</td>
                  <td className="px-4 py-3 text-slate-300 tabular-nums text-right">
                    {item.length_m !== null && item.length_m !== undefined ? item.length_m.toFixed(2) : "—"}
                  </td>
                  <td className="px-4 py-3">
                    <ConfidenceBadge value={item.confidence} />
                  </td>
                  <td className="px-4 py-3 text-slate-500 text-xs max-w-[150px]">
                    <p className="truncate" title={item.remarks || ""}>{item.remarks || "—"}</p>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {sorted.length === 0 && (
          <div className="py-12 text-center text-slate-500">
            <p>No items match the selected filter.</p>
          </div>
        )}
      </div>

      <p className="text-xs text-slate-600 text-right">
        Showing {sorted.length} of {items.length} item(s)
      </p>
    </div>
  );
}
