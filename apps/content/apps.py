from django.apps import AppConfig


class ContentConfig(AppConfig):
    name = "apps.content"

    def ready(self) -> None:
        # Load and validate all content at startup. Invalid content raises ContentError,
        # which stops the server with a message naming the file.
        from .services import get_index

        get_index()
