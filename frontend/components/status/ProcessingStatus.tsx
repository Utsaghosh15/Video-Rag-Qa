"use client";

import type { StatusResponse } from "@/lib/types";

const STAGE_LABELS: Record<string, string> = {
  queued: "Queued",
  validate: "Checking the video",
  convert: "Converting the video",
  split: "Preparing segments",
  transcribe: "Transcribing speech",
  extract_frames: "Extracting frames",
  describe_frames: "Describing selected frames",
  summarize: "Writing the summary",
  awaiting_approval: "Waiting for your review",
  chunk: "Building search chunks",
  embed: "Indexing for search",
  ready: "Ready to chat",
  failed: "Processing failed",
};

export function ProcessingStatus({
  status,
  error,
}: {
  status: StatusResponse | null;
  error: string | null;
}) {
  const progress = Math.round((status?.progress ?? 0) * 100);
  const badgeClass =
    status?.status === "ready"
      ? "badge badge-ready"
      : status?.status === "failed"
        ? "badge badge-failed"
        : "badge";

  return (
    <section className="panel status-card stack">
      <div className="status-meta">
        <div>
          <p className="eyebrow">Status</p>
          <h2>Processing</h2>
        </div>
        {status ? <span className={badgeClass}>{status.status.replaceAll("_", " ")}</span> : null}
      </div>
      {error ? <p className="error-text">{error}</p> : null}
      {!status && !error ? <p className="muted">Waiting for status…</p> : null}
      {status ? (
        <>
          <div className="progress-track" aria-label={`Progress ${progress}%`}>
            <div className="progress-fill" style={{ width: `${progress}%` }} />
          </div>
          <div className="status-line">
            <p className="muted">{STAGE_LABELS[status.stage] ?? status.stage.replaceAll("_", " ")}</p>
            <p className="muted">{progress}% complete</p>
          </div>
          {status.error ? <p className="error-text">{status.error}</p> : null}
        </>
      ) : null}
    </section>
  );
}
