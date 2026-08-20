import uuid

from django.contrib.auth import get_user_model
from django.db import models

from partners.models import Partner
from utils.models import BaseModel

User = get_user_model()


class JWTSession(BaseModel):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True, verbose_name="UUID")
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="jwt_sessions", db_index=True, verbose_name="User"
    )

    class Meta:
        verbose_name = "JWT Session"
        verbose_name_plural = "JWT Sessions"
        db_table = "authentication_jwt_session"

    def __str__(self) -> str:
        return str(self.uuid)


class DeviceCodeSession(BaseModel):
    code = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True, verbose_name="Code")
    partner = models.ForeignKey(
        Partner, null=True, on_delete=models.CASCADE, related_name="device_code_sessions", verbose_name="Partner"
    )
    jwt_session = models.OneToOneField(
        JWTSession, null=True, on_delete=models.CASCADE, related_name="device_code_session", verbose_name="JWT Session"
    )

    class Meta:
        verbose_name = "Device Code Session"
        verbose_name_plural = "Device Code Sessions"
        db_table = "authentication_device_code_session"

    def __str__(self) -> str:
        return str(self.code)
