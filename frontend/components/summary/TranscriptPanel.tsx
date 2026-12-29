"use client";

import { useEffect, useRef } from "react";
import type { VideoContentResponse } from "@/lib/types";

function formatTime(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

export function TranscriptPanel({
  data,
  currentTime,
  onSeek,
}: {
  data: VideoContentResponse | null;
  currentTime: number;
  onSeek: (seconds: number) => void;
}) {
  const listRef = useRef<HTMLDivElement>(null);
  const segments = data?.transcript ?? [];
  const activeIndex = segments.findIndex(
    (segment) => currentTime >= segment.start_seconds && currentTime < segment.end_seconds,
  );

  useEffect(() => {
    if (activeIndex < 0) return;
    const node = listRef.current?.querySelector<HTMLElement>(`[data-segment="${activeIndex}"]`);
    node?.scrollIntoView({ block: "nearest" });
  }, [activeIndex]);

  return (
    <section className="panel transcript-panel stack">
      <div>
        <p className="eyebrow">Speech</p>
        <h2>Transcript</h2>
        <p className="muted">
          {segments.length ? `${segments.length} segments. Click a line to jump.` : "Transcript appears after speech is processed."}
        </p>
      </div>
      {segments.length ? (
        <div className="transcript-list" ref={listRef}>
          {segments.map((segment, index) => {
            const active = index === activeIndex;
            return (
              <button
                type="button"
                className={active ? "transcript-row is-active" : "transcript-row"}
                data-segment={index}
                key={`${segment.start_seconds}-${index}`}
                onClick={() => onSeek(segment.start_seconds)}
              >
                <span className="transcript-time">{formatTime(segment.start_seconds)}</span>
                <span>{segment.text}</span>
              </button>
            );
          })}
        </div>
      ) : (
        <p className="muted">No transcript is available yet.</p>
      )}
    </section>
  );
}
