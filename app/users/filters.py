from django.core.validators import EMPTY_VALUES
from django.db.models import Exists, OuterRef, Q, QuerySet
from django.http import HttpRequest
from unfold.contrib.filters.admin import TextFilter

from users.models import User
from users.models.user_credential import PhoneNumberUserCredential


class EmailFilter(TextFilter):
    title = "Email"
    parameter_name = "email"

    def queryset(self, request: HttpRequest, queryset: QuerySet[User]) -> QuerySet[User]:
        if (email_value := self.value()) not in EMPTY_VALUES:
            return queryset.filter(Q(email__icontains=email_value)).distinct()

        return queryset


class PhoneNumberFilter(TextFilter):
    title = "Phone Number"
    parameter_name = "phone_number"

    def queryset(self, request: HttpRequest, queryset: QuerySet[User]) -> QuerySet[User]:
        if (phone_value := self.value()) not in EMPTY_VALUES:
            phone_credentials = PhoneNumberUserCredential.objects.filter(
                user_id=OuterRef("pk"), msisdn__icontains=phone_value
            )
            return queryset.filter(Exists(phone_credentials))

        return queryset
