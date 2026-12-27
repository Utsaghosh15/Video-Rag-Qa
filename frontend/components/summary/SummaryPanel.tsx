"use client";

import type { SummaryResponse } from "@/lib/types";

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
      <h2>Summary</h2>
      {summary?.summary ? <p>{summary.summary}</p> : <p className="muted">Summary appears after transcription.</p>}
      {summary?.sections?.length ? (
        <div className="stack">
          {summary.sections.map((section) => (
            <article key={section.title}>
              <strong>{section.title}</strong>
              <p>{section.text}</p>
              {section.start_seconds != null ? (
                <button type="button" onClick={() => onSeek(section.start_seconds ?? 0)}>
                  Seek {section.start_seconds.toFixed(1)}s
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
      <div className="row">
        <button type="button" onClick={onRefresh} disabled={!canRefresh || busy}>
          Refresh summary
        </button>
        <button type="button" onClick={onApprove} disabled={!canApprove || busy}>
          Approve and index
        </button>
      </div>
      {summary?.approved ? <p style={{ color: "var(--ok)" }}>Summary approved.</p> : null}
    </section>
  );
}
