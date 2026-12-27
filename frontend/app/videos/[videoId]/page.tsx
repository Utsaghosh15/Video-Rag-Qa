"use client";

import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { ChatPanel } from "@/components/chat/ChatPanel";
import { ChunkList } from "@/components/chunks/ChunkList";
import { VideoPlayer, type VideoPlayerHandle } from "@/components/player/VideoPlayer";
import { ProcessingStatus } from "@/components/status/ProcessingStatus";
import { SummaryPanel } from "@/components/summary/SummaryPanel";
import {
  approveSummary,
  getChunks,
  getStatus,
  getSummary,
  refreshSummary,
  videoPlaybackUrl,
} from "@/lib/api";
import type { ChunkListResponse, StatusResponse, SummaryResponse } from "@/lib/types";

export default function VideoPage() {
  const params = useParams<{ videoId: string }>();
  const videoId = params.videoId;
  const playerRef = useRef<VideoPlayerHandle>(null);
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [summary, setSummary] = useState<SummaryResponse | null>(null);
  const [chunks, setChunks] = useState<ChunkListResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const nextStatus = await getStatus(videoId);
      setStatus(nextStatus);
      setError(null);
      if (["awaiting_approval", "indexing", "ready", "running"].includes(nextStatus.status)) {
        setSummary(await getSummary(videoId));
      }
      if (nextStatus.approved || nextStatus.status === "ready" || nextStatus.status === "indexing") {
        setChunks(await getChunks(videoId));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load status");
    }
  }, [videoId]);

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => {
      void refresh();
    }, 3000);
    return () => window.clearInterval(timer);
  }, [refresh]);

  const seekTo = (seconds: number) => {
    playerRef.current?.seekTo(seconds);
  };

  async function onRefreshSummary() {
    setBusy(true);
    try {
      setSummary(await refreshSummary(videoId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Refresh failed");
    } finally {
      setBusy(false);
    }
  }

  async function onApprove() {
    setBusy(true);
    try {
      setSummary(await approveSummary(videoId));
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approve failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page stack">
      <header>
        <h1>Video {videoId}</h1>
        <p className="muted">Review the summary, inspect chunks, approve indexing, then chat.</p>
      </header>

      <ProcessingStatus status={status} error={error} />

      <div className="watch-layout">
        <section className="stack">
          <VideoPlayer ref={playerRef} src={videoPlaybackUrl(videoId)} />
          <SummaryPanel
            summary={summary}
            busy={busy}
            onRefresh={onRefreshSummary}
            onApprove={onApprove}
            onSeek={seekTo}
          />
          <ChunkList data={chunks} onSeek={seekTo} />
        </section>
        <ChatPanel videoId={videoId} onSeek={seekTo} disabled={status?.status !== "ready"} />
      </div>
    </main>
  );
}
