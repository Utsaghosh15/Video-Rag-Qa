"use client";

import type { ChunkListResponse } from "@/lib/types";

export function ChunkList({
  data,
  onSeek,
}: {
  data: ChunkListResponse | null;
  onSeek: (seconds: number) => void;
}) {
  const chunks = data?.chunks ?? [];
  const maxEnd = Math.max(
    1,
    ...chunks.map((chunk) => chunk.end_seconds ?? chunk.start_seconds ?? 0),
  );

  return (
    <section className="panel stack">
      <h2>Chunks</h2>
      <p className="muted">
        {data ? `${data.chunk_count} / ${data.max_chunks} chunks` : "Chunks appear after approval."}
        {data?.indexed ? " · Indexed in Qdrant" : ""}
      </p>
      {chunks.length > 0 ? (
        <div className="chunk-timeline" title="Chunk timeline">
          {chunks.map((chunk) => (
            <button
              key={`bar-${chunk.id}`}
              type="button"
              className={`chunk-block chunk-${chunk.kind}`}
              style={{ flexGrow: Math.max(1, ((chunk.end_seconds ?? chunk.start_seconds ?? 0) - (chunk.start_seconds ?? 0)) || 1) }}
              title={`${chunk.kind} @ ${chunk.start_seconds ?? 0}s`}
              onClick={() => onSeek(chunk.start_seconds ?? 0)}
            />
          ))}
        </div>
      ) : null}
      <div>
        {chunks.map((chunk) => (
          <div className="chunk-row" key={chunk.id}>
            <div className="row">
              <strong>{chunk.kind}</strong>
              <span className="muted">
                {chunk.start_seconds != null ? `${chunk.start_seconds.toFixed(1)}s` : "n/a"}
                {chunk.end_seconds != null ? `–${chunk.end_seconds.toFixed(1)}s` : ""}
              </span>
              <button type="button" onClick={() => onSeek(chunk.start_seconds ?? 0)}>
                Seek
              </button>
            </div>
            <p>{chunk.text}</p>
          </div>
        ))}
      </div>
      <p className="muted">Timeline scale ends at {maxEnd.toFixed(1)}s.</p>
    </section>
  );
}
