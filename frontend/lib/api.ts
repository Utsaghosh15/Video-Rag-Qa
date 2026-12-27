/** Typed API client for the VidAI FastAPI backend. */

import type {
  AskResponse,
  ChatMessage,
  ChunkListResponse,
  StatusResponse,
  SummaryResponse,
  UploadResponse,
  VideoContentResponse,
} from "./types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function parseJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const raw = await response.text();
    let message = raw || `Request failed with ${response.status}`;
    try {
      const parsed = JSON.parse(raw) as { detail?: string };
      if (parsed.detail) {
        message = parsed.detail;
      }
    } catch {
      // Keep the raw response body when it is not JSON.
    }
    throw new Error(message);
  }
  return (await response.json()) as T;
}

export async function uploadVideo(file: File): Promise<UploadResponse> {
  const body = new FormData();
  body.append("file", file);
  const response = await fetch(`${API_BASE_URL}/upload`, { method: "POST", body });
  return parseJson<UploadResponse>(response);
}

export async function getStatus(videoId: string): Promise<StatusResponse> {
  const response = await fetch(`${API_BASE_URL}/status/${videoId}`);
  return parseJson<StatusResponse>(response);
}

export async function getSummary(videoId: string): Promise<SummaryResponse> {
  const response = await fetch(`${API_BASE_URL}/summary/${videoId}`);
  return parseJson<SummaryResponse>(response);
}

export async function refreshSummary(videoId: string): Promise<SummaryResponse> {
  const response = await fetch(`${API_BASE_URL}/summary/${videoId}/refresh`, {
    method: "POST",
  });
  return parseJson<SummaryResponse>(response);
}

export async function approveSummary(videoId: string): Promise<SummaryResponse> {
  const response = await fetch(`${API_BASE_URL}/videos/${videoId}/approve`, {
    method: "POST",
  });
  return parseJson<SummaryResponse>(response);
}

export async function getChunks(videoId: string): Promise<ChunkListResponse> {
  const response = await fetch(`${API_BASE_URL}/videos/${videoId}/chunks`);
  return parseJson<ChunkListResponse>(response);
}

export async function getChatHistory(videoId: string): Promise<ChatMessage[]> {
  const response = await fetch(`${API_BASE_URL}/chat/${videoId}`);
  const thread = await parseJson<{
    messages: Array<{
      role: "user" | "assistant";
      content: string;
      timestamps?: ChatMessage["timestamps"];
    }>;
  }>(response);
  return thread.messages.map((message, index) => ({
    id: `${message.role}-${index}`,
    role: message.role,
    content: message.content,
    timestamps: message.timestamps ?? [],
  }));
}

export async function askQuestionMultipart(
  videoId: string,
  question: string,
  screenshot?: File | null,
): Promise<AskResponse> {
  const body = new FormData();
  body.append("video_id", videoId);
  body.append("question", question);
  
  if (screenshot) {
    body.append("screenshot", screenshot);
  }
  const response = await fetch(`${API_BASE_URL}/ask/multipart`, {
    method: "POST",
    body,
  });
  return parseJson<AskResponse>(response);
}

export function videoPlaybackUrl(videoId: string): string {
  return `${API_BASE_URL}/videos/${videoId}/file`;
}

export async function getVideoContent(videoId: string): Promise<VideoContentResponse> {
  const response = await fetch(`${API_BASE_URL}/videos/${videoId}/content`);
  return parseJson<VideoContentResponse>(response);
}

export function frameImageUrl(videoId: string, frameId: string): string {
  return `${API_BASE_URL}/videos/${videoId}/frames/${frameId}`;
}

export async function reprocessVideo(videoId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/videos/${videoId}/reprocess`, {
    method: "POST",
  });
  await parseJson<{ video_id: string; status: string }>(response);
}
