"""Application configuration and video ingest rules."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed settings for the API, workers, and media pipeline."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "vidai"

    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = Field(default="", repr=False)
    qdrant_collection: str = "vidai_embeddings"

    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    storage_root: str = "./data"
    upload_dir: str = "./data/uploads"
    processed_dir: str = "./data/processed"
    frames_dir: str = "./data/frames"

    allowed_video_extensions: str = ".mp4,.mov,.webm,.mkv"
    allowed_video_content_types: str = (
        "video/mp4,video/quicktime,video/webm,video/x-matroska"
    )
    max_upload_bytes: int = 524_288_000
    max_duration_seconds: int = 1800
    target_video_codec: str = "h264"
    target_audio_codec: str = "aac"
    target_container: str = "mp4"
    target_pixel_format: str = "yuv420p"
    max_summary_generations: int = 3
    max_chunks_per_video: int = 200
    chunk_target_seconds: float = 30.0
    chunk_overlap_seconds: float = 5.0
    frame_sample_fps: float = 0.2

    whisperx_model: str = "large-v3"
    whisperx_device: str = "cpu"
    whisperx_compute_type: str = "int8"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    llm_model: str = "gpt-4o"
    openai_api_key: str = Field(default="", repr=False)

    @property
    def cors_origin_list(self) -> list[str]:
        """Return CORS origins as a list."""
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def allowed_extensions(self) -> set[str]:
        """Return accepted video file extensions, including the leading dot."""
        return {
            item.strip().lower()
            for item in self.allowed_video_extensions.split(",")
            if item.strip()
        }

    @property
    def allowed_content_types(self) -> set[str]:
        """Return accepted video MIME types."""
        return {
            item.strip().lower()
            for item in self.allowed_video_content_types.split(",")
            if item.strip()
        }


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
