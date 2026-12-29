import { VideoUpload } from "@/components/upload/VideoUpload";

export default function HomePage() {
  return (
    <main className="page stack">
      <section className="hero">
        <p className="eyebrow">VidAI</p>
        <h1>Ask a video what it said and what it showed.</h1>
        <p className="lede">
          Upload a lecture, demo, or conversation. Review the transcript beside the video,
          approve the summary, then ask questions with timestamps.
        </p>
      </section>

      <VideoUpload />

      <section className="feature-grid">
        <article className="feature-card">
          <h2>Speech and visuals</h2>
          <p>The summary uses both the transcript and descriptions of selected frames.</p>
        </article>
        <article className="feature-card">
          <h2>Review first</h2>
          <p>Refresh the summary if needed, then approve it before chat is unlocked.</p>
        </article>
        <article className="feature-card">
          <h2>Jump to the moment</h2>
          <p>Answers include timestamps you can click to seek the player.</p>
        </article>
      </section>
    </main>
  );
}
