"""Django-facing access to the content index (the loader itself knows nothing of Django)."""

from functools import lru_cache
from pathlib import Path

from django.conf import settings

from .loader import ContentIndex, load_content


def _signature(content_dir: Path) -> tuple:
    """Changes whenever a content file is added, removed or edited."""
    if not content_dir.is_dir():
        return ()
    return tuple(
        sorted(
            (str(p), p.stat().st_mtime_ns)
            for p in content_dir.rglob("*")
            if p.is_file() and p.suffix in {".md", ".yaml"}
        )
    )


@lru_cache(maxsize=4)
def _load(content_dir: Path, languages: tuple[str, ...], signature: tuple) -> ContentIndex:
    return load_content(content_dir, languages)


def get_index() -> ContentIndex:
    content_dir = Path(settings.CONTENT_DIR)
    languages = tuple(code for code, _ in settings.LANGUAGES)
    # In development the index reloads when a file changes; in production it loads once.
    signature = _signature(content_dir) if settings.DEBUG else ()
    return _load(content_dir, languages, signature)


get_index.cache_clear = _load.cache_clear  # type: ignore[attr-defined]
