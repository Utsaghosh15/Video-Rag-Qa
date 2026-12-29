"use client";

import type { SummaryResponse } from "@/lib/types";

function formatTime(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

export function SummaryPanel({
  summary,
  busy,
  onRefresh,
  onApprove,
  onSeek,
}: {
  summary: SummaryResponse | null;
  busy: boolean;
  onRefresh: () => void;
  onApprove: () => void;
  onSeek: (seconds: number) => void;
}) {
  const canRefresh = Boolean(
    summary &&
      !summary.approved &&
      summary.generations_remaining > 0 &&
      ["awaiting_approval", "failed"].includes(summary.status),
  );
  const canApprove = Boolean(summary?.summary && !summary.approved && summary.status === "awaiting_approval");

  return (
    <section className="panel stack">
      <div className="status-meta">
        <div>
          <p className="eyebrow">Review</p>
          <h2>Summary</h2>
        </div>
        {summary?.approved ? <span className="badge badge-approved">Approved</span> : null}
      </div>
      {summary?.summary ? (
        <p className="summary-copy">{summary.summary}</p>
      ) : (
        <p className="muted">The summary appears after speech and frames are analyzed.</p>
      )}
      {summary?.sections?.length ? (
        <div className="stack">
          {summary.sections.map((section) => (
            <article className="section-card" key={section.title}>
              <strong>{section.title}</strong>
              <p>{section.text}</p>
              {section.start_seconds != null ? (
                <button
                  className="time-chip"
                  type="button"
                  onClick={() => onSeek(section.start_seconds ?? 0)}
                >
                  {formatTime(section.start_seconds)}
                </button>
              ) : null}
            </article>
          ))}
        </div>
      ) : null}
      <p className="muted">
        Generations used: {summary?.generation_count ?? 0}. Remaining refreshes:{" "}
        {summary?.generations_remaining ?? 0}.
      </p>
      {summary?.approved ? null : (
        <div className="row">
          <button type="button" onClick={onRefresh} disabled={!canRefresh || busy}>
            Refresh summary
          </button>
          <button className="button-primary" type="button" onClick={onApprove} disabled={!canApprove || busy}>
            Approve and index
          </button>
        </div>
      )}
      {summary?.approved ? <p className="ok-text">Summary approved.</p> : null}
    </section>
  );
}
