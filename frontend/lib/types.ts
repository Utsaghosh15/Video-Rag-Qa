/** Shared frontend types matching backend API schemas. */

export type JobStatus =
  | "pending"
  | "running"
  | "awaiting_approval"
  | "indexing"
  | "ready"
  | "failed";

export type ProcessingStage =
  | "queued"
  | "validate"
  | "convert"
  | "split"
  | "transcribe"
  | "extract_frames"
  | "describe_frames"
  | "summarize"
  | "awaiting_approval"
  | "chunk"
  | "embed"
  | "ready"
  | "failed";

export interface VideoProbe {
  container: string | null;
  duration_seconds: number | null;
  size_bytes: number | null;
  width: number | null;
  height: number | null;
  rotation_degrees: number;
  is_variable_frame_rate: boolean;
  has_audio: boolean;
  video_codec: string | null;
  audio_codec: string | null;
  avg_frame_rate: string | null;
}

export interface UploadResponse {
  video_id: string;
  job_id: string;
  filename: string;
  status: JobStatus;
}

export interface StatusResponse {
  video_id: string;
  job_id: string;
  status: JobStatus;
  stage: ProcessingStage;
  progress: number;
  error: string | null;
  probe: VideoProbe | null;
  approved: boolean;
  indexed: boolean;
  updated_at: string | null;
}

export interface SummarySection {
  title: string;
  text: string;
  start_seconds: number | null;
  end_seconds: number | null;
}

export interface SummaryResponse {
  video_id: string;
  status: JobStatus;
  summary: string | null;
  sections: SummarySection[];
  generation_count: number;
  generations_remaining: number;
  approved: boolean;
  approved_at: string | null;
}

export interface TimestampCitation {
  start_seconds: number;
  end_seconds: number | null;
  label: string | null;
  source: string | null;
}

export interface AskResponse {
  video_id: string;
  question: string;
  answer: string;
  timestamps: TimestampCitation[];
  used_screenshot: boolean;
}

export interface ChunkItem {
  id: string;
  video_id: string;
  kind: "transcript" | "summary" | "frame";
  text: string;
  start_seconds: number | null;
  end_seconds: number | null;
  source_id: string | null;
  indexed: boolean;
}

export interface ChunkListResponse {
  video_id: string;
  chunk_count: number;
  max_chunks: number;
  indexed: boolean;
  chunks: ChunkItem[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamps: TimestampCitation[];
}

export const ACCEPTED_VIDEO_EXTENSIONS = [".mp4", ".mov", ".webm", ".mkv"] as const;
export const ACCEPTED_VIDEO_ACCEPT_ATTR =
  ".mp4,.mov,.webm,.mkv,video/mp4,video/quicktime,video/webm,video/x-matroska";

export interface VideoContentResponse {
  video_id: string;
  frames: Array<{
    id: string;
    timestamp_seconds: number;
    description: string | null;
    visible_text: string | null;
  }>;
  transcript: Array<{
    start_seconds: number;
    end_seconds: number;
    text: string;
    speaker?: string | null;
  }>;
}
