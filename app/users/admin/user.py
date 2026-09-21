from typing import ClassVar

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from profiles.inlines import ProfileInline
from subscriptions.datasets import SubscriptionDataset
from users.datasets import UserCredentialDataset
from users.filters import EmailFilter, PhoneNumberFilter
from users.inlines import UserAddressInline, UserAgreementInline, UserIdentityDocumentInline
from utils.admin import BaseAdmin

User = get_user_model()


@admin.register(User)
class UserAdmin(BaseUserAdmin, BaseAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm
    inlines: ClassVar[list[type]] = [UserAddressInline, UserAgreementInline, UserIdentityDocumentInline, ProfileInline]
    change_form_datasets: ClassVar[list[type]] = [UserCredentialDataset, SubscriptionDataset]
    search_fields = (*BaseUserAdmin.search_fields, "username", "email")
    list_filter = (*BaseUserAdmin.list_filter, EmailFilter, PhoneNumberFilter)
    list_display = ("id", "username", "email", "first_name", "last_name", "is_staff", "is_active")
    readonly_fields = (*BaseAdmin.readonly_fields, "last_login", "date_joined")
