"""Job lifecycle types shared by API, workers, and persistence."""

from typing import Literal

JobStatus = Literal[
    "pending",
    "running",
    "awaiting_approval",
    "indexing",
    "ready",
    "failed",
]

ProcessingStage = Literal[
    "queued",
    "validate",
    "convert",
    "split",
    "transcribe",
    "extract_frames",
    "describe_frames",
    "summarize",
    "awaiting_approval",
    "chunk",
    "embed",
    "ready",
    "failed",
]
