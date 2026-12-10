from apps.content.render import render_markdown


def test_renders_basic_markdown():
    html = render_markdown("# Hej\n\nEn **fet** text.")
    assert "<h1>Hej</h1>" in html
    assert "<strong>fet</strong>" in html


def test_code_blocks_get_syntax_highlighting():
    html = render_markdown('```python\nprint("hej")\n```')
    assert 'class="highlight"' in html
    assert '<span class="' in html  # Pygments token spans


def test_unknown_language_falls_back_to_plain_code():
    html = render_markdown("```nosuchlang\nx < y\n```")
    assert "x &lt; y" in html


def test_code_without_language_is_escaped():
    html = render_markdown("```\n<script>alert(1)</script>\n```")
    assert "<script>" not in html


def test_raw_html_in_markdown_is_escaped():
    html = render_markdown("Hej <script>alert(1)</script>")
    assert "<script>" not in html


def test_tables_are_supported():
    html = render_markdown("| a | b |\n|---|---|\n| 1 | 2 |")
    assert "<table>" in html


def test_highlighted_block_is_a_single_pre_without_nesting():
    html = render_markdown('```python\nprint("hej")\n```')
    assert html.count("<pre") == 1
    assert html.startswith('<pre class="highlight"><code class="language-python">')


def test_plain_block_is_a_single_pre():
    assert render_markdown("```\nx\n```").count("<pre") == 1
