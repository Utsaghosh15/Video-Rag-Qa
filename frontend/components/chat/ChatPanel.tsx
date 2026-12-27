"use client";

import { useEffect, useState, type FormEvent } from "react";
import { ScreenshotAttach } from "@/components/chat/ScreenshotAttach";
import { askQuestionMultipart, getChatHistory } from "@/lib/api";
import type { ChatMessage, TimestampCitation } from "@/lib/types";

export function ChatPanel({
  videoId,
  disabled = false,
  onSeek,
}: {
  videoId: string;
  disabled?: boolean;
  onSeek: (seconds: number) => void;
}) {
  const [question, setQuestion] = useState("");
  const [screenshot, setScreenshot] = useState<File | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (disabled) return;
    void getChatHistory(videoId)
      .then(setMessages)
      .catch(() => {
        // History is optional; asking still works if this request fails.
      });
  }, [disabled, videoId]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed) return;
    setBusy(true);
    setError(null);
    setMessages((current) => [
      ...current,
      { id: `user-${Date.now()}`, role: "user", content: trimmed, timestamps: [] },
    ]);
    try {
      const result = await askQuestionMultipart(videoId, trimmed, screenshot);
      setMessages((current) => [
        ...current,
        {
          id: `assistant-${Date.now()}`,
          role: "assistant",
          content: result.answer,
          timestamps: result.timestamps,
        },
      ]);
      setQuestion("");
      setScreenshot(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ask failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel stack">
      <h2>Ask</h2>
      <div className="stack">
        {messages.length === 0 ? (
          <p className="muted">Ask a question about this video after indexing.</p>
        ) : (
          messages.map((message) => (
            <article key={message.id}>
              <strong>{message.role === "user" ? "You" : "VidAI"}</strong>
              <p>{message.content}</p>
              <TimestampList timestamps={message.timestamps} onSeek={onSeek} />
            </article>
          ))
        )}
      </div>
      <form className="stack" onSubmit={onSubmit}>
        <textarea
          rows={3}
          value={question}
          disabled={disabled || busy}
          placeholder="What happens at the start?"
          onChange={(event) => setQuestion(event.target.value)}
        />
        <ScreenshotAttach file={screenshot} onChange={setScreenshot} disabled={disabled || busy} />
        <button type="submit" disabled={disabled || busy}>
          {busy ? "Asking…" : "Send"}
        </button>
        {disabled ? <p className="muted">Chat unlocks after you approve the summary and indexing finishes.</p> : null}
        {error ? <p style={{ color: "var(--danger)" }}>{error}</p> : null}
      </form>
    </section>
  );
}

function TimestampList({
  timestamps,
  onSeek,
}: {
  timestamps: TimestampCitation[];
  onSeek: (seconds: number) => void;
}) {
  if (timestamps.length === 0) return null;
  return (
    <div className="row">
      {timestamps.map((stamp, index) => (
        <button key={`${stamp.start_seconds}-${index}`} type="button" onClick={() => onSeek(stamp.start_seconds)}>
          {formatTimestamp(stamp.start_seconds)}
          {stamp.label ? ` · ${stamp.label}` : ""}
        </button>
      ))}
    </div>
  );
}

function formatTimestamp(seconds: number): string {
  const whole = Math.max(0, Math.floor(seconds));
  const mins = Math.floor(whole / 60);
  const secs = whole % 60;
  return `${mins}:${secs.toString().padStart(2, "0")}`;
}
