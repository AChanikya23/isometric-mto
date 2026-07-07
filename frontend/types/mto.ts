/**
 * TypeScript interfaces matching the backend Pydantic models.
 * Keep in sync with backend/app/models/mto.py
 */

export type Category =
  | "PIPE"
  | "FITTING"
  | "FLANGE"
  | "VALVE"
  | "GASKET"
  | "BOLT"
  | "SUPPORT"
  | "INSTRUMENT";

export type Unit = "M" | "EA" | "SET";

export type EndType = "BW" | "SW" | "THD" | "FLGD" | "BE" | "PE";

export type JobStatus = "pending" | "processing" | "done" | "error";

export interface DrawingMeta {
  drawing_no: string | null;
  revision: string | null;
  line_number: string | null;
  nps: string | null;
  material_class: string | null;
  service: string | null;
  design_pressure: string | null;
  design_temperature: string | null;
  project: string | null;
  sheet: string | null;
  is_mock: boolean;
}

export interface MTOItem {
  item_no: number;
  category: Category;
  description: string;
  size_nps: string;
  schedule_rating: string | null;
  material_spec: string | null;
  end_type: EndType | null;
  quantity: number;
  unit: Unit;
  length_m: number | null;
  confidence: number | null;
  remarks: string | null;
}

export interface MTOSummary {
  total_pipe_length_m: number;
  fittings: number;
  flanges: number;
  valves: number;
  gaskets: number;
  bolt_sets: number;
  supports: number;
  field_welds: number;
}

export interface MTOResponse {
  job_id: string;
  status: JobStatus;
  drawing_meta: DrawingMeta | null;
  items: MTOItem[];
  summary: MTOSummary | null;
  error: string | null;
}

export interface UploadResponse {
  job_id: string;
  status: string;
  filename: string;
  message: string;
}
