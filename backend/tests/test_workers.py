"""Chunking and pipeline contracts."""

from workers.chunk import build_chunks
from workers.pipeline import INDEX_STAGES, INGEST_STAGES


def test_ingest_stage_order() -> None:
    assert INGEST_STAGES == (
        "validate",
        "convert",
        "split",
        "transcribe",
        "extract_frames",
        "describe_frames",
        "summarize",
    )


def test_index_stage_order() -> None:
    assert INDEX_STAGES == ("chunk", "embed")


def test_build_chunks_is_callable() -> None:
    assert callable(build_chunks)
