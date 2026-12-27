"use client";

import { frameImageUrl } from "@/lib/api";
import type { StatusResponse, VideoContentResponse } from "@/lib/types";

function formatTime(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

export function VideoContent({
  videoId,
  data,
  status,
  busy,
  onSeek,
  onReprocess,
}: {
  videoId: string;
  data: VideoContentResponse | null;
  status: StatusResponse | null;
  busy: boolean;
  onSeek: (seconds: number) => void;
  onReprocess: () => void;
}) {
  const canReprocess = Boolean(
    status && ["awaiting_approval", "ready", "failed"].includes(status.status),
  );

  return (
    <section className="panel stack">
      <div className="row content-header">
        <h2>Visual descriptions</h2>
        {canReprocess ? (
          <button type="button" onClick={onReprocess} disabled={busy}>
            Reprocess video
          </button>
        ) : null}
      </div>
      {data?.frames.length ? (
        <div className="visual-list">
          {data.frames.map((frame) => (
            <article className="visual-frame" key={frame.id}>
              <button
                type="button"
                className="visual-image"
                onClick={() => onSeek(frame.timestamp_seconds)}
                aria-label={`Seek to ${formatTime(frame.timestamp_seconds)}`}
              >
                {/* Frames are served directly by the backend. */}
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={frameImageUrl(videoId, frame.id)}
                  alt={`Video frame at ${formatTime(frame.timestamp_seconds)}`}
                  loading="lazy"
                />
              </button>
              <div className="visual-text">
                <button type="button" onClick={() => onSeek(frame.timestamp_seconds)}>
                  {formatTime(frame.timestamp_seconds)}
                </button>
                {frame.description ? <p>{frame.description}</p> : null}
                {frame.visible_text ? (
                  <p>
                    <strong>Visible text:</strong>
                    <br />
                    {frame.visible_text}
                  </p>
                ) : null}
              </div>
            </article>
          ))}
        </div>
      ) : (
        <p className="muted">
          {canReprocess
            ? "No visual descriptions are available. Reprocess the video to analyze its frames."
            : "Visual descriptions appear as frames are analyzed."}
        </p>
      )}

      <details>
        <summary>Transcript ({data?.transcript.length ?? 0} segments)</summary>
        {data?.transcript.length ? (
          <div className="transcript-list">
            {data.transcript.map((segment, index) => (
              <div className="chunk-row" key={`${segment.start_seconds}-${index}`}>
                <button type="button" onClick={() => onSeek(segment.start_seconds)}>
                  {formatTime(segment.start_seconds)}
                </button>
                <p>{segment.text}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="muted">No transcript is available.</p>
        )}
      </details>
    </section>
  );
}
