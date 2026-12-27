import { VideoUpload } from "@/components/upload/VideoUpload";

export default function HomePage() {
  return (
    <main className="page stack">
      <header>
        <h1>VidAI</h1>
        <p className="muted">
          Upload a video, review the summary, approve it to index chunks in Qdrant,
          then ask questions with clickable timestamps.
        </p>
      </header>
      <VideoUpload />
    </main>
  );
}
