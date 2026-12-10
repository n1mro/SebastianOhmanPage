import os
import subprocess
import sys
from pathlib import Path

from django.test import Client

ROOT = Path(__file__).resolve().parent.parent


def test_healthz_is_ok_and_outside_language_prefix():
    response = Client().get("/healthz/")
    assert response.status_code == 200
    assert response.content == b"ok"


def _import_settings(**env):
    base = {k: v for k, v in os.environ.items() if not k.startswith("DJANGO_")}
    return subprocess.run(
        [sys.executable, "-c", "import config.settings as s; print(s.DEBUG, s.ALLOWED_HOSTS)"],
        cwd=ROOT,
        env={**base, **env},
        capture_output=True,
        text=True,
    )


def test_production_refuses_to_start_without_secret_key():
    result = _import_settings()
    assert result.returncode != 0
    assert "DJANGO_SECRET_KEY" in result.stderr


def test_production_settings_read_environment():
    result = _import_settings(DJANGO_SECRET_KEY="x", DJANGO_ALLOWED_HOSTS="a.example,b.example")
    assert result.returncode == 0, result.stderr
    assert "False ['a.example', 'b.example']" in result.stdout


def test_render_hostname_is_allowed_automatically():
    result = _import_settings(DJANGO_SECRET_KEY="x", RENDER_EXTERNAL_HOSTNAME="site.onrender.com")
    assert "site.onrender.com" in result.stdout


def test_production_trusts_proxy_https_header_and_redirects():
    code = (
        "import config.settings as s;"
        "print(s.SECURE_PROXY_SSL_HEADER, s.SECURE_SSL_REDIRECT, s.SECURE_HSTS_SECONDS)"
    )
    base = {k: v for k, v in os.environ.items() if not k.startswith("DJANGO_")}
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT,
        env={**base, "DJANGO_SECRET_KEY": "x"},
        capture_output=True,
        text=True,
    )
    assert "('HTTP_X_FORWARDED_PROTO', 'https') True" in result.stdout
