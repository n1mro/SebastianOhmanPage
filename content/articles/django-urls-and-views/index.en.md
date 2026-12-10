---
title: URLs and views in Django
date: 2026-12-01
tags: [python, django, example]
status: published
summary: Example article. How an address is connected to a view in Django.
---
> This is sample text showing what an article looks like. Replace it with your own.

In Django you connect an address to a function, a *view*, with `path()`.

```python
# urls.py
from django.urls import path

from . import views

urlpatterns = [
    path("hello/", views.hello, name="hello"),
]
```

```python
# views.py
from django.http import HttpResponse


def hello(request):
    return HttpResponse("Hello!")
```

You then use the name in `name="hello"` with `reverse()` or `{% url %}` in templates, so the address is only written in one place.
