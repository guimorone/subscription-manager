from typing import ClassVar

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from utils.dates import calculate_age
from utils.models import BaseModel

User = get_user_model()


class Character(BaseModel):
    name = models.CharField(max_length=15, unique=True, verbose_name="Name")
    age_from = models.PositiveIntegerField(blank=True, null=True, verbose_name="Age From")
    age_to = models.PositiveIntegerField(blank=True, null=True, verbose_name="Age To")
    image_url = models.URLField(verbose_name="Image URL")

    class Meta:
        verbose_name = "Character"
        verbose_name_plural = "Characters"
        db_table = "profiles_character"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(age_from__isnull=True) | Q(age_to__isnull=True) | Q(age_from__lte=models.F("age_to")),
                name="character_age_valid_range",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        super().clean()
        if self.age_from is not None and self.age_to is not None and self.age_from > self.age_to:
            raise ValidationError({"age_to": "Age to must be greater than or equal to age from."})

    def get_age_range_text(self) -> str:
        start = self.age_from if self.age_from is not None else 0
        end = self.age_to if self.age_to is not None else "Unlimited"

        return f"{start} to {end}"


class Profile(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="profiles", db_index=True, verbose_name="User")
    name = models.CharField(max_length=25, db_index=True, verbose_name="Name")
    birthday = models.DateField(verbose_name="Birthday")
    character = models.ForeignKey(
        Character, on_delete=models.CASCADE, related_name="profiles", db_index=True, verbose_name="Character"
    )

    class Meta:
        verbose_name = "Profile"
        verbose_name_plural = "Profiles"
        db_table = "profiles_profile"

    def __str__(self) -> str:
        return f"{self.name} - {self.user}"

    @property
    def age(self) -> int:
        return calculate_age(self.birthday)

    def clean(self) -> None:
        super().clean()
        if self.character and self.birthday:
            age = self.age
            age_from = self.character.age_from
            age_to = self.character.age_to

            if age_from is not None and age < age_from:
                raise ValidationError(
                    {"character": f"Profile age ({age}) is below the character's minimum age ({age_from})."}
                )

            if age_to is not None and age > age_to:
                raise ValidationError(
                    {"character": f"Profile age ({age}) exceeds the character's maximum age ({age_to})."}
                )


class ProfileLimit(BaseModel):
    profile = models.OneToOneField(
        Profile, on_delete=models.CASCADE, related_name="limit", db_index=True, verbose_name="Profile"
    )
    all_activities = models.PositiveIntegerField(blank=True, null=True, verbose_name="All Activities")
    games = models.PositiveIntegerField(blank=True, null=True, verbose_name="Games")
    books = models.PositiveIntegerField(blank=True, null=True, verbose_name="Books")
    videos = models.PositiveIntegerField(blank=True, null=True, verbose_name="Videos")

    class Meta:
        verbose_name = "Profile Limit"
        verbose_name_plural = "Profile Limits"
        db_table = "profiles_profilelimit"

    def __str__(self) -> str:
        return (
            f"All activities: {self.all_activities if self.all_activities is not None else 0}, "
            f"games: {self.games if self.games is not None else 0}, "
            f"videos: {self.videos if self.videos is not None else 0}, "
            f"books: {self.books if self.books is not None else 0}"
        )
