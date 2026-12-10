import pytest
from django.test import override_settings

from apps.content import services
from apps.content.loader import ContentError

from .test_content_loader import FIXTURES, write


@pytest.fixture(autouse=True)
def fresh_cache():
    services.get_index.cache_clear()
    yield
    services.get_index.cache_clear()


def test_index_uses_content_dir_setting():
    with override_settings(CONTENT_DIR=FIXTURES):
        assert services.get_index().get("article", "first-article", "sv") is not None


def test_index_is_cached():
    with override_settings(CONTENT_DIR=FIXTURES):
        assert services.get_index() is services.get_index()


def test_invalid_content_raises_naming_the_file(tmp_path):
    bad = write(tmp_path / "articles" / "x" / "index.sv.md", "no metadata")
    with override_settings(CONTENT_DIR=tmp_path), pytest.raises(ContentError) as err:
        services.get_index()
    assert str(bad) in str(err.value)
