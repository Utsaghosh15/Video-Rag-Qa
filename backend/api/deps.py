"""FastAPI dependency providers."""

from api.config import Settings, get_settings
from db.mongodb import get_database
from db.qdrant import get_qdrant
from storage.files import get_storage as storage_factory


def settings_dep() -> Settings:
    """Provide application settings to route handlers."""
    return get_settings()


def get_db():
    """Provide a MongoDB database handle."""
    return get_database()


def get_storage():
    """Provide the media storage helper."""
    return storage_factory()


def get_vector_db():
    """Provide the Qdrant client."""
    return get_qdrant()
