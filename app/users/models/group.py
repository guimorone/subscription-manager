from django.contrib.auth.models import GroupManager, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import models
from guardian.mixins import GuardianGroupMixin
from guardian.models import GroupObjectPermissionAbstract

from utils.models import BaseModel


class Group(BaseModel, GuardianGroupMixin):
    name = models.CharField(max_length=150, unique=True, verbose_name="Name")
    description = models.TextField(blank=True, verbose_name="Description")
    permissions = models.ManyToManyField(
        Permission, blank=True, related_name="users_group_set", verbose_name="Permissions"
    )

    objects = GroupManager()

    class Meta:
        verbose_name = "Group"
        verbose_name_plural = "Groups"
        db_table = "users_group"

    def __str__(self) -> str:
        return self.name

    def natural_key(self) -> tuple[models.CharField]:
        return (self.name,)


class GroupObjectPermission(GroupObjectPermissionAbstract):
    content_type = models.ForeignKey(
        ContentType, on_delete=models.CASCADE, related_name="users_groupobjectpermission_set"
    )
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name="users_groupobjectpermission_set")
    group = models.ForeignKey(Group, on_delete=models.CASCADE)

    class Meta(GroupObjectPermissionAbstract.Meta):
        abstract = False
        db_table = "users_groupobjectpermission"
