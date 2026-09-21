from datetime import date

from django.utils import timezone


def calculate_age(birthday: date) -> int:
    """Whole years since a birthday, measured in the project's configured timezone."""
    today = timezone.localdate()

    return today.year - birthday.year - ((today.month, today.day) < (birthday.month, birthday.day))
