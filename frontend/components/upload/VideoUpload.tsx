"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { uploadVideo } from "@/lib/api";
import { ACCEPTED_VIDEO_ACCEPT_ATTR, ACCEPTED_VIDEO_EXTENSIONS } from "@/lib/types";

export function VideoUpload() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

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
    <form className="panel stack" onSubmit={onSubmit}>
      <h2>Upload video</h2>
      <p className="muted">
        Accepted formats: {ACCEPTED_VIDEO_EXTENSIONS.join(", ").toUpperCase()}.
      </p>
      <input
        type="file"
        accept={ACCEPTED_VIDEO_ACCEPT_ATTR}
        onChange={(event) => setFile(event.target.files?.[0] ?? null)}
      />
      <div className="row">
        <button type="submit" disabled={busy}>
          {busy ? "Uploading…" : "Upload"}
        </button>
        {file ? <span className="muted">{file.name}</span> : null}
      </div>
      {error ? <p style={{ color: "var(--danger)" }}>{error}</p> : null}
    </form>
  );
}
