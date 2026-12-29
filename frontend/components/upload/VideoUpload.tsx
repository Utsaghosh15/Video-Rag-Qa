"use client";

import { useRouter } from "next/navigation";
import { useState, type DragEvent, type FormEvent } from "react";
import { uploadVideo } from "@/lib/api";
import { ACCEPTED_VIDEO_ACCEPT_ATTR, ACCEPTED_VIDEO_EXTENSIONS } from "@/lib/types";

export function VideoUpload() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [dragging, setDragging] = useState(false);

  function chooseFile(next: File | null) {
    setFile(next);
    setError(null);
  }

  function onDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setDragging(false);
    chooseFile(event.dataTransfer.files?.[0] ?? null);
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) {
      setError("Choose a video file first.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const result = await uploadVideo(file);
      router.push(`/videos/${result.video_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="panel stack upload-card" onSubmit={onSubmit}>
      <div className="upload-copy">
        <h2>Upload a video</h2>
      </div>
      <label
        className={dragging ? "dropzone is-dragging" : "dropzone"}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
      >
        <span className="dropzone-icon" aria-hidden="true">↑</span>
        <strong>{file ? file.name : "Drop a video here, or choose a file"}</strong>
        <span className="muted">
          {ACCEPTED_VIDEO_EXTENSIONS.join(", ").toUpperCase()} · up to 500 MB · 30 minutes
        </span>
        <input
          className="visually-hidden"
          type="file"
          accept={ACCEPTED_VIDEO_ACCEPT_ATTR}
          onChange={(event) => chooseFile(event.target.files?.[0] ?? null)}
        />
        <span className="button">Choose file</span>
      </label>
      <div className="row upload-actions">
        <button className="button-primary" type="submit" disabled={busy}>
          {busy ? "Uploading…" : "Upload and process"}
        </button>
        {file ? <span className="muted">{Math.round(file.size / (1024 * 1024))} MB selected</span> : null}
      </div>
      {error ? <p className="error-text">{error}</p> : null}
    </form>
  );
}
