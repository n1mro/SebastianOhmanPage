"""The design must stay accessible: contrast is checked from the real CSS files."""

import re
from pathlib import Path

import pytest
from django.test import Client, override_settings

from apps.content import services

from .test_content_loader import FIXTURES

STATIC = Path(__file__).resolve().parent.parent / "static" / "css"
DARK_MEDIA = "@media (prefers-color-scheme: dark)"
MIN_CONTRAST = 4.5


def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    channels = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def split_schemes(css: str) -> dict[str, str]:
    light, _, dark = css.partition(DARK_MEDIA)
    return {"light": light, "dark": dark}


def variables(block: str) -> dict[str, str]:
    return dict(re.findall(r"(--[\w-]+):\s*(#[0-9a-fA-F]{3,6})\b", block))


@pytest.fixture(scope="module")
def schemes():
    css = (STATIC / "site.css").read_text(encoding="utf-8")
    assert DARK_MEDIA in css, "dark mode is missing"
    parts = split_schemes(css)
    return {name: variables(block) for name, block in parts.items()}


PAIRS = [
    ("--color-text", "--color-bg"),
    ("--color-text", "--color-surface"),
    ("--color-muted", "--color-bg"),
    ("--color-muted", "--color-surface"),
    ("--color-accent", "--color-bg"),
    ("--color-accent", "--color-surface"),
    ("--color-accent-text", "--color-accent"),
    ("--color-badge-text", "--color-badge-bg"),
    ("--color-text", "--color-code-bg"),
]


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize(("fg", "bg"), PAIRS)
def test_palette_contrast(schemes, scheme, fg, bg):
    palette = schemes[scheme]
    assert contrast(palette[fg], palette[bg]) >= MIN_CONTRAST, f"{scheme}: {fg} on {bg}"


def test_browser_is_told_both_schemes_are_supported():
    assert "color-scheme: light dark" in (STATIC / "site.css").read_text(encoding="utf-8")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_syntax_colours_are_readable_on_the_code_background(schemes, scheme):
    css = (STATIC / "pygments.css").read_text(encoding="utf-8")
    block = split_schemes(css)[scheme]
    colours = re.findall(r"pre\.highlight \.\w+ \{[^}]*?color: (#[0-9a-fA-F]{3,6})\b", block)
    assert colours, f"no syntax colours found for {scheme}"
    background = schemes[scheme]["--color-code-bg"]
    too_faint = {c for c in colours if contrast(c, background) < MIN_CONTRAST}
    assert not too_faint, f"{scheme}: low contrast syntax colours {sorted(too_faint)}"


def test_pygments_does_not_override_the_code_background():
    css = (STATIC / "pygments.css").read_text(encoding="utf-8")
    assert not re.search(r"pre\.highlight \{[^}]*background", css)


# --- templates -------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def fixture_content():
    services.get_index.cache_clear()
    with override_settings(CONTENT_DIR=FIXTURES):
        yield
    services.get_index.cache_clear()


@pytest.fixture
def client():
    return Client()


def nav_links(html: str) -> str:
    return re.search(r'<nav aria-label="Huvudmeny".*?</nav>', html, re.S).group(0)


@pytest.mark.parametrize(
    ("path", "current"),
    [
        ("/sv/om-mig/", "/sv/om-mig/"),
        ("/sv/artiklar/", "/sv/artiklar/"),
        ("/sv/artiklar/first-article/", "/sv/artiklar/"),  # section stays marked on detail pages
        ("/sv/artiklar/tagg/django/", "/sv/artiklar/"),
        ("/sv/kurser/intro/variables/", "/sv/kurser/"),
        ("/sv/kunskaper/", "/sv/kunskaper/"),
        ("/sv/larresa/", "/sv/larresa/"),
    ],
)
def test_current_section_is_marked_in_the_menu(client, path, current):
    nav = nav_links(client.get(path).content.decode())
    marked = re.findall(r'<a href="([^"]+)"[^>]*aria-current="page"', nav)
    assert marked == [current]


def test_no_menu_item_is_marked_on_the_home_page(client):
    assert "aria-current" not in nav_links(client.get("/sv/").content.decode())


def test_footer_has_navigation_and_feed(client):
    html = client.get("/sv/").content.decode()
    footer = re.search(r"<footer.*?</footer>", html, re.S).group(0)
    assert 'href="/sv/om-mig/"' in footer
    assert 'href="/sv/artiklar/feed.xml"' in footer
    assert "Min lärosajt" in footer


def test_footer_is_on_error_pages_too(client):
    assert "<footer" in client.get("/sv/finns-inte/").content.decode()


def test_home_has_hero_with_calls_to_action(client):
    html = client.get("/sv/").content.decode()
    hero = re.search(r'<section class="hero".*?</section>', html, re.S).group(0)
    assert "<h1>Välkommen</h1>" in hero
    assert "Om mig (sv)." in hero
    assert 'href="/sv/artiklar/"' in hero
    assert 'href="/sv/kurser/"' in hero
    assert html.count("<h1") == 1


def test_hero_is_translated(client):
    hero = re.search(
        r'<section class="hero".*?</section>', client.get("/en/").content.decode(), re.S
    ).group(0)
    assert "<h1>Welcome</h1>" in hero
    assert 'href="/en/articles/"' in hero


def test_long_text_uses_the_reading_style(client):
    assert 'class="prose"' in client.get("/sv/artiklar/first-article/").content.decode()
    assert 'class="prose"' in client.get("/sv/kurser/intro/variables/").content.decode()
    assert 'class="prose"' in client.get("/sv/om-mig/").content.decode()
