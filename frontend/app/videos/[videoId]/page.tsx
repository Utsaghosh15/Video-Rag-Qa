"use client";

import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { ChatPanel } from "@/components/chat/ChatPanel";
import { ChunkList } from "@/components/chunks/ChunkList";
import { VideoPlayer, type VideoPlayerHandle } from "@/components/player/VideoPlayer";
import { ProcessingStatus } from "@/components/status/ProcessingStatus";
import { SummaryPanel } from "@/components/summary/SummaryPanel";
import { TranscriptPanel } from "@/components/summary/TranscriptPanel";
import { VideoContent } from "@/components/summary/VideoContent";
import {
  approveSummary,
  getChunks,
  getStatus,
  getSummary,
  getVideoContent,
  refreshSummary,
  reprocessVideo,
  videoPlaybackUrl,
} from "@/lib/api";
import type {
  ChunkListResponse,
  StatusResponse,
  SummaryResponse,
  VideoContentResponse,
} from "@/lib/types";

export default function VideoPage() {
  const params = useParams<{ videoId: string }>();
  const videoId = params.videoId;
  const playerRef = useRef<VideoPlayerHandle>(null);
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [summary, setSummary] = useState<SummaryResponse | null>(null);
  const [chunks, setChunks] = useState<ChunkListResponse | null>(null);
  const [content, setContent] = useState<VideoContentResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [chatOpen, setChatOpen] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const nextStatus = await getStatus(videoId);
      setStatus(nextStatus);
      setError(null);
      setSummary(await getSummary(videoId));
      setContent(await getVideoContent(videoId));
      if (nextStatus.approved || nextStatus.status === "ready" || nextStatus.status === "indexing") {
        setChunks(await getChunks(videoId));
      } else {
        setChunks(null);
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
    setCurrentTime(seconds);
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

  async function onReprocess() {
    const confirmed = window.confirm(
      "Reprocess this video? Its current transcript, visual descriptions, summary, and search index will be replaced. You will need to approve the new summary.",
    );
    if (!confirmed) return;
    setBusy(true);
    try {
      await reprocessVideo(videoId);
      setSummary(null);
      setChunks(null);
      setContent(null);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reprocessing failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page video-page stack">
      <header className="video-heading">
        <div>
          <p className="eyebrow">Review workspace</p>
          <h1 className="page-title">Watch, approve, then ask.</h1>
        </div>
        <div className="video-meta">
          {status?.probe?.duration_seconds != null ? (
            <span className="meta-chip">{formatDuration(status.probe.duration_seconds)}</span>
          ) : null}
          {status?.probe?.width && status.probe.height ? (
            <span className="meta-chip">
              {status.probe.width}×{status.probe.height}
            </span>
          ) : null}
          {status?.approved ? <span className="meta-chip">Summary approved</span> : null}
          {status?.indexed ? <span className="meta-chip">Search ready</span> : null}
        </div>
      </header>

      <ProcessingStatus status={status} error={error} />

      <div className="watch-stage">
        <VideoPlayer
          ref={playerRef}
          src={videoPlaybackUrl(videoId)}
          onTimeUpdate={setCurrentTime}
        />
        <TranscriptPanel data={content} currentTime={currentTime} onSeek={seekTo} />
      </div>

      <div className="review-stack">
        <SummaryPanel
          summary={summary}
          busy={busy}
          onRefresh={onRefreshSummary}
          onApprove={onApprove}
          onSeek={seekTo}
        />
        <VideoContent
          videoId={videoId}
          data={content}
          status={status}
          busy={busy}
          onSeek={seekTo}
          onReprocess={onReprocess}
        />
        <ChunkList data={chunks} onSeek={seekTo} />
      </div>

      <ChatPanel
        videoId={videoId}
        onSeek={seekTo}
        disabled={status?.status !== "ready"}
        open={chatOpen}
        onOpenChange={setChatOpen}
      />
    </main>
  );
}

function formatDuration(seconds: number): string {
  const whole = Math.max(0, Math.round(seconds));
  const mins = Math.floor(whole / 60);
  const secs = whole % 60;
  return `${mins}:${secs.toString().padStart(2, "0")}`;
}
