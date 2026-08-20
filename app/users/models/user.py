from asgiref.sync import sync_to_async
from django.contrib.auth.models import AbstractUser, UserManager as BaseUserManager
from django.db import models
from guardian.mixins import GuardianUserMixin

from utils import generate_unique_string
from utils.models import BaseModel


class UserManager(BaseUserManager):
    def create_user(
        self, username: str | None = None, email: str | None = None, password: str | None = None, **extra_fields
    ) -> User:
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)

        if not username:
            if email:
                username = email
            else:
                username = generate_unique_string()

        return self._create_user(username, email, password, **extra_fields)

    async def acreate_user(
        self, username: str | None = None, email: str | None = None, password: str | None = None, **extra_fields
    ) -> User:
        return await sync_to_async(self.create_user)(username, email, password, **extra_fields)


class User(AbstractUser, BaseModel, GuardianUserMixin):
    username = models.CharField(max_length=150, unique=True, default=generate_unique_string, verbose_name="Username")
    email = models.EmailField(blank=True, null=True, unique=True, verbose_name="Email Address")
    password = models.CharField(max_length=128, blank=True, verbose_name="Password")
    groups = models.ManyToManyField(
        "users.Group",
        blank=True,
        help_text="The groups this user belongs to. A user will get all permissions granted to each of their groups.",
        related_name="user_set",
        related_query_name="user",
        verbose_name="Groups",
    )

    objects = UserManager()

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"
        db_table = "users_user"

    def save(self, *args, **kwargs) -> None:
        if self.email == "":
            self.email = None

        super().save(*args, **kwargs)

    def __str__(self) -> str:
        if self.pk:
            if self.username:
                return f"{self.pk:,} - {self.username}"

            return f"{self.pk:,}"

        return super().__str__()

    @property
    def is_anonymous(self) -> bool:
        if self.pk is None:
            return True

        return (not self.credentials.exists()) and (not self.email or not self.has_usable_password())
