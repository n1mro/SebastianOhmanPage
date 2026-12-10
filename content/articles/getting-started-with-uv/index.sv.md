---
title: Komma igång med uv
date: 2026-11-20
tags: [python, verktyg, exempel]
status: published
summary: Exempelartikel. Hur du skapar ett Python-projekt och installerar paket med uv.
---
> Det här är en exempeltext som visar hur en artikel ser ut. Byt ut den mot din egen.

`uv` är ett snabbt verktyg för Python-projekt. Det hanterar både paket och virtuella miljöer.

## Skapa ett projekt

```bash
uv init mitt-projekt
cd mitt-projekt
uv add django
```

Kommandot `uv add` lägger till paketet i `pyproject.toml` och installerar det.

## Köra kod

Kör kommandon i projektets miljö med `uv run`:

```python
# hej.py
print("Hej från uv!")
```

```bash
uv run python hej.py
```
