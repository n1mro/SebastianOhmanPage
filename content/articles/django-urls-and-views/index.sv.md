---
title: URL:er och vyer i Django
date: 2026-12-01
tags: [python, django, exempel]
status: published
summary: Exempelartikel. Hur en adress kopplas till en vy i Django.
---
> Det här är en exempeltext som visar hur en artikel ser ut. Byt ut den mot din egen.

I Django kopplar du en adress till en funktion, en *vy*, med `path()`.

```python
# urls.py
from django.urls import path

from . import views

urlpatterns = [
    path("hej/", views.hej, name="hej"),
]
```

```python
# views.py
from django.http import HttpResponse


def hej(request):
    return HttpResponse("Hej!")
```

Namnet i `name="hej"` använder du sedan med `reverse()` eller `{% url %}` i mallar, så att adressen bara står på ett ställe.
