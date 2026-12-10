---
title: Getting started with uv
date: 2026-11-20
tags: [python, tooling, example]
status: published
summary: Example article. How to create a Python project and install packages with uv.
---
> This is sample text showing what an article looks like. Replace it with your own.

`uv` is a fast tool for Python projects. It handles both packages and virtual environments.

## Create a project

```bash
uv init my-project
cd my-project
uv add django
```

The `uv add` command adds the package to `pyproject.toml` and installs it.

## Run code

Run commands inside the project's environment with `uv run`:

```python
# hello.py
print("Hello from uv!")
```

```bash
uv run python hello.py
```
