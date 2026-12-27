"""Local media storage."""

from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from api.config import get_settings


class FileStorage:
    """Resolve and persist uploaded and processed media files."""

    def __init__(
        self,
        upload_dir: str | None = None,
        processed_dir: str | None = None,
        frames_dir: str | None = None,
    ) -> None:
        settings = get_settings()
        self.upload_dir = Path(upload_dir or settings.upload_dir)
        self.processed_dir = Path(processed_dir or settings.processed_dir)
        self.frames_dir = Path(frames_dir or settings.frames_dir)

    def ensure_dirs(self) -> None:
        """Create storage directories if they do not exist."""
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self.frames_dir.mkdir(parents=True, exist_ok=True)

    async def save_upload(self, video_id: str, file: UploadFile) -> Path:
        """Save the original upload and return its path."""
        self.ensure_dirs()
        suffix = Path(file.filename or "video.mp4").suffix.lower() or ".mp4"
        dest_dir = self.upload_dir / video_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / f"original{suffix}"
        with dest.open("wb") as handle:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                handle.write(chunk)
        await file.close()
        return dest

    def converted_path(self, video_id: str) -> Path:
        """Return the target path for the H.264/AAC MP4."""
        path = self.processed_dir / video_id / "video.mp4"
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def frames_path(self, video_id: str) -> Path:
        """Return the directory for extracted frames."""
        path = self.frames_dir / video_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def screenshot_path(self, video_id: str, message_id: str | None = None) -> Path:
        """Return the path for a user-attached screenshot."""
        folder = self.upload_dir / video_id / "screenshots"
        folder.mkdir(parents=True, exist_ok=True)
        return folder / f"{message_id or uuid4()}.png"


def get_storage() -> FileStorage:
    """Return the default file storage helper."""
    return FileStorage()
