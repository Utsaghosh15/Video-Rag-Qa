# VidAI

Video RAG app. Upload a video, review and optionally refresh the summary, approve it, index chunks in Qdrant, then chat about that video with clickable timestamps.

## Pipeline

1. Upload MP4, MOV, WebM, or MKV.
2. Workers validate, convert to H.264/AAC MP4, split, transcribe, extract frames, describe selected frames, and summarize. Frames are sent to the vision model when FFmpeg detects a scene change, when on-screen text changes, or after `VISION_HEARTBEAT_SECONDS`.
3. The video page shows the summary. You can **Refresh summary** up to `MAX_SUMMARY_GENERATIONS` times.
4. Click **Approve and index**. Workers build chunks and upload vectors to Qdrant.
5. Chat retrieves from Qdrant and loads chunk text from MongoDB.

MongoDB stores videos, jobs, transcripts, frames, chunks, summaries, and chats. Qdrant stores vectors. Redis is the Celery queue.

## Limits

| Limit | Default |
| --- | --- |
| Formats | MP4, MOV, WebM, MKV |
| Convert target | H.264 / AAC MP4 |
| Size | 500 MiB |
| Length | 30 minutes |
| Summary generations | 3 |
| Chunks per video | 200 |

## Setup

```bash
cp .env.example .env
# Set MONGODB_URI, QDRANT_URL, and OPENAI_API_KEY if you want hosted embeddings/LLM.

docker compose up --build
```

- Frontend: http://localhost:3000
- API: http://localhost:8000
- Qdrant: http://localhost:6333

If `OPENAI_API_KEY` is empty, the app uses extractive summaries and local fallback embeddings so you can still exercise the pipeline.

## Layout

```
frontend/          Next.js UI: upload, review, chunks, chat
backend/api/       FastAPI routes and schemas
backend/workers/   Celery ingest and indexing
backend/agents/    Q&A agents
backend/models/    MongoDB / Qdrant models
backend/db/        MongoDB + Qdrant access
backend/media/     FFmpeg, OCR, MLX Whisper / WhisperX, vision, and LLM helpers
```
