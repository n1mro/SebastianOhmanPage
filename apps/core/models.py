from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Custom user model, in place from the first migration. Used from phase 2."""
