"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { ScreenshotAttach } from "@/components/chat/ScreenshotAttach";
import { askQuestionMultipart, getChatHistory } from "@/lib/api";
import type { ChatMessage, TimestampCitation } from "@/lib/types";

export function ChatPanel({
  videoId,
  disabled = false,
  open,
  onOpenChange,
  onSeek,
}: {
  videoId: string;
  disabled?: boolean;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSeek: (seconds: number) => void;
}) {
  const [question, setQuestion] = useState("");
  const [screenshot, setScreenshot] = useState<File | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const listRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (disabled) return;
    void getChatHistory(videoId)
      .then(setMessages)
      .catch(() => {
        // History is optional; asking still works if this request fails.
      });
  }, [disabled, videoId]);

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onOpenChange(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onOpenChange]);

  useEffect(() => {
    if (!open) return;
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight });
  }, [messages, open]);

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
    <div className={open ? "chat-dock is-open" : "chat-dock"}>
      {open ? (
        <section className="chat-panel" aria-label="Video chat">
          <div className="chat-header">
            <div>
              <p className="eyebrow">Conversation</p>
              <h2>Ask this video</h2>
            </div>
            <button type="button" className="chat-close" onClick={() => onOpenChange(false)}>
              Close
            </button>
          </div>
          <div className="message-list" ref={listRef}>
            {messages.length === 0 ? (
              <p className="muted">
                {disabled
                  ? "Ask a question after the summary is approved and indexed."
                  : "Ask what was said or shown. Answers include timestamps you can click."}
              </p>
            ) : (
              messages.map((message) => (
                <article className={`message ${message.role}`} key={message.id}>
                  <strong>{message.role === "user" ? "You" : "VidAI"}</strong>
                  <p>{message.content}</p>
                  <TimestampList timestamps={message.timestamps} onSeek={onSeek} />
                </article>
              ))
            )}
          </div>
          <form className="stack composer" onSubmit={onSubmit}>
            <textarea
              rows={2}
              value={question}
              disabled={disabled || busy}
              placeholder="What is written on the board?"
              onChange={(event) => setQuestion(event.target.value)}
            />
            <div className="composer-actions">
              <ScreenshotAttach file={screenshot} onChange={setScreenshot} disabled={disabled || busy} />
              <button className="button-primary" type="submit" disabled={disabled || busy}>
                {busy ? "Asking…" : "Send"}
              </button>
            </div>
            {disabled ? (
              <p className="muted">Chat unlocks after you approve the summary and indexing finishes.</p>
            ) : null}
            {error ? <p className="error-text">{error}</p> : null}
          </form>
        </section>
      ) : null}
      <button
        className="chat-launcher"
        type="button"
        aria-expanded={open}
        onClick={() => onOpenChange(!open)}
      >
        {open ? "Hide chat" : "Ask this video"}
      </button>
    </div>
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
        <button
          className="time-chip"
          key={`${stamp.start_seconds}-${index}`}
          type="button"
          title={stamp.label ?? undefined}
          onClick={() => onSeek(stamp.start_seconds)}
        >
          {formatTimestamp(stamp.start_seconds)}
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
