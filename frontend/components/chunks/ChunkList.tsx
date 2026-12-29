"use client";

import type { ChunkListResponse } from "@/lib/types";

function formatTime(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

export function ChunkList({
  data,
  onSeek,
}: {
  data: ChunkListResponse | null;
  onSeek: (seconds: number) => void;
}) {
  const chunks = data?.chunks ?? [];

  return (
    <details className="panel stack chunk-panel">
      <summary className="chunk-summary-toggle">
        <span>
          <span className="eyebrow">Index</span>
          <h2>Search chunks</h2>
        </span>
        <span className="muted">
          {data ? `${data.chunk_count} / ${data.max_chunks} chunks` : "After approval"}
          {data?.indexed ? " · Indexed" : ""}
        </span>
      </summary>
      {chunks.length > 0 ? (
        <>
          <div className="chunk-timeline" title="Chunk timeline">
            {chunks.map((chunk) => (
              <button
                key={`bar-${chunk.id}`}
                type="button"
                className={`chunk-block chunk-${chunk.kind}`}
                style={{
                  flexGrow: Math.max(
                    1,
                    ((chunk.end_seconds ?? chunk.start_seconds ?? 0) - (chunk.start_seconds ?? 0)) || 1,
                  ),
                }}
                title={`${chunk.kind} @ ${chunk.start_seconds ?? 0}s`}
                onClick={() => onSeek(chunk.start_seconds ?? 0)}
              />
            ))}
          </div>
          <div className="legend">
            <span><i className="swatch chunk-transcript" /> Transcript</span>
            <span><i className="swatch chunk-summary" /> Summary</span>
            <span><i className="swatch chunk-frame" /> Visual</span>
          </div>
        </>
      ) : null}
      <div className="chunk-list">
        {chunks.map((chunk) => (
          <div className="chunk-row" key={chunk.id}>
            <div className="row">
              <strong className="chunk-kind">{chunk.kind}</strong>
              <span className="muted">
                {chunk.start_seconds != null ? formatTime(chunk.start_seconds) : "n/a"}
                {chunk.end_seconds != null ? `–${formatTime(chunk.end_seconds)}` : ""}
              </span>
              <button className="time-chip" type="button" onClick={() => onSeek(chunk.start_seconds ?? 0)}>
                Seek
              </button>
            </div>
            <p>{chunk.text}</p>
          </div>
        ))}
      </div>
    </details>
  );
}
