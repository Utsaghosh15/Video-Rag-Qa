"""MongoDB client helpers."""

from functools import lru_cache
from typing import Any

from pymongo import MongoClient
from pymongo.database import Database

from api.config import get_settings


@lru_cache
def get_client() -> MongoClient:
    """Return a cached MongoDB client."""
    settings = get_settings()
    return MongoClient(settings.mongodb_uri)


def get_database() -> Database:
    """Return the VidAI database handle."""
    settings = get_settings()
    return get_client()[settings.mongodb_db_name]


def close_client() -> None:
    """Close the cached MongoDB client."""
    client = get_client()
    client.close()
    get_client.cache_clear()


def ping() -> bool:
    """Return True if MongoDB responds to a ping."""
    get_client().admin.command("ping")
    return True


def serialize(document: dict[str, Any] | None) -> dict[str, Any] | None:
    """Return a document dict as stored."""
    return document
