"""Markdown to HTML with Pygments syntax highlighting. Pure Python, no Django."""

from functools import lru_cache

from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

_formatter = HtmlFormatter(nowrap=True)


def _highlight(code: str, lang: str, _attrs: str) -> str:
    """Return highlighted HTML, or "" so markdown-it falls back to a plain escaped block."""
    if not lang:
        return ""
    try:
        lexer = get_lexer_by_name(lang)
    except ClassNotFound:
        return ""
    # markdown-it keeps output that starts with "<pre" as is, so we build the wrapper here.
    inner = highlight(code, lexer, _formatter)
    css_class = f"language-{lexer.aliases[0]}"
    return f'<pre class="highlight"><code class="{css_class}">{inner}</code></pre>\n'


# Raw HTML in content is escaped (html=False): the safe default. Tables are enabled.
_md = MarkdownIt("commonmark", {"html": False, "highlight": _highlight}).enable("table")


@lru_cache(maxsize=512)
def render_markdown(text: str) -> str:
    return _md.render(text)
