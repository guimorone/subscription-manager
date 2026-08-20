import inspect
from typing import Any

from django.contrib import messages
from django.db import models
from django.http import HttpRequest, HttpResponseRedirect
from django.shortcuts import redirect
from django.urls import reverse
from guardian.admin import GuardedModelAdmin
from import_export.admin import ImportExportModelAdmin
from polymorphic.admin import PolymorphicChildModelAdmin, PolymorphicParentModelAdmin
from simple_history.admin import SimpleHistoryAdmin
from unfold.admin import ModelAdmin
from unfold.contrib.import_export.forms import ImportForm, SelectableFieldsExportForm
from unfold.decorators import action
from unfold.paginator import InfinitePaginator

from partners.models import Partner
from utils.forms import UnfoldPolymorphicModelChoiceForm


class BooleanDisplayCallable:
    def __init__(self, field_name: str) -> None:
        self.field_name = field_name
        self.boolean = True
        self.short_description = field_name.replace("_", " ").title()
        self.admin_order_field = field_name

    def __call__(self, obj: Any) -> bool | None:
        return getattr(obj, self.field_name, None)


class Base3rdPartyAdmin(SimpleHistoryAdmin, ModelAdmin):
    list_filter_submit = True


class BaseSmallVolumeAdmin(GuardedModelAdmin, Base3rdPartyAdmin):
    def _get_boolean_field_names(self) -> set[str]:
        if self.model is None:
            return set()

        boolean_fields = set()

        for field in self.model._meta.get_fields():
            if isinstance(field, models.BooleanField):
                boolean_fields.add(field.name)

        for attr_name in dir(self.model):
            if attr_name.startswith("_"):
                continue

            # NOTE: getattr_static skips the descriptor protocol, so deprecated class properties stay unevaluated
            if isinstance(attr := inspect.getattr_static(self.model, attr_name, None), property):
                return_annotation = getattr(attr.fget, "__annotations__", {}).get("return")
                if return_annotation is bool:
                    boolean_fields.add(attr_name)

        return boolean_fields

    def get_list_display(self, request: HttpRequest) -> list[str]:
        list_display = list(super().get_list_display(request))
        boolean_fields = self._get_boolean_field_names()

        result = []
        for field in [*list_display, "created_at", "updated_at"]:
            if field in boolean_fields:
                method_name = f"display_{field}"
                if not hasattr(self.__class__, method_name):
                    setattr(self.__class__, method_name, BooleanDisplayCallable(field))

                result.append(method_name)
            else:
                result.append(field)

        return result

    def get_list_filter(self, request: HttpRequest) -> tuple[Any, ...]:
        list_filter = tuple(super().get_list_filter(request))
        return (*list_filter, "created_at", "updated_at")

    def get_readonly_fields(self, request: HttpRequest, obj: Any = None) -> tuple[str, ...]:
        readonly_fields = tuple(super().get_readonly_fields(request, obj))
        if obj is not None:
            return (*readonly_fields, "created_at", "updated_at")

        return readonly_fields

    def get_fieldsets(self, request: HttpRequest, obj: Any = None) -> list[tuple[str | None, dict[str, Any]]]:
        fieldsets = list(super().get_fieldsets(request, obj))
        if obj is not None:
            timestamp_fields = ("created_at", "updated_at")
            for _, (_, fieldset_dict) in enumerate(fieldsets):
                if "fields" in fieldset_dict:
                    fieldset_dict["fields"] = tuple(f for f in fieldset_dict["fields"] if f not in timestamp_fields)

            fieldsets.append(("Timestamps", {"fields": timestamp_fields, "classes": ("collapse",)}))

        return fieldsets


class BaseAdmin(ImportExportModelAdmin, BaseSmallVolumeAdmin):
    import_form_class = ImportForm
    export_form_class = SelectableFieldsExportForm
    paginator = InfinitePaginator
    show_full_result_count = False


class ChangeListMixin:
    def init_change_list_template(self) -> None:
        if getattr(self, "change_list_template", None):
            self.ie_base_change_list_template = self.change_list_template
        else:
            self.ie_base_change_list_template = "admin/change_list.html"

        if template := getattr(self, "import_export_change_list_template", None):
            try:
                setattr(self, "change_list_template", template)
            except AttributeError, TypeError:
                pass

        if not hasattr(self, "change_list_template") or getattr(self, "change_list_template", None) is None:
            try:
                setattr(self, "change_list_template", self.ie_base_change_list_template)
            except AttributeError, TypeError:
                pass


class BaseSmallVolumeParentPolymorphicAdmin(ChangeListMixin, BaseSmallVolumeAdmin, PolymorphicParentModelAdmin):
    polymorphic_list = False
    add_type_form = UnfoldPolymorphicModelChoiceForm


class BaseSmallVolumeChildPolymorphicAdmin(ChangeListMixin, BaseSmallVolumeAdmin, PolymorphicChildModelAdmin):
    show_in_index = True


class BaseParentPolymorphicAdmin(ChangeListMixin, BaseAdmin, PolymorphicParentModelAdmin):
    polymorphic_list = False
    add_type_form = UnfoldPolymorphicModelChoiceForm


class BaseChildPolymorphicAdmin(ChangeListMixin, BaseAdmin, PolymorphicChildModelAdmin):
    show_in_index = True


class PartnerAdminMixin:
    @action(description="Regenerate All API Keys", icon="vpn_key")  # ty: ignore[call-non-callable]
    def regenerate_all_api_keys(self, request: HttpRequest) -> HttpResponseRedirect:
        partners = self.model.objects.all()
        count = 0
        for partner in partners:
            partner.regenerate_api_key()
            partner.save()
            count += 1

        messages.success(request, f"Regenerated API keys for {count} {'partner' if count == 1 else 'partners'}.")
        opts = self.model._meta

        return redirect(reverse(f"admin:{opts.app_label}_{opts.model_name}_changelist"))

    @action(description="Regenerate API Key", icon="vpn_key")  # ty: ignore[call-non-callable]
    def regenerate_api_key(self, request: HttpRequest, object_id: int) -> HttpResponseRedirect:
        partner = self.model.objects.get(pk=object_id)
        new_key = partner.regenerate_api_key()
        partner.save()

        messages.success(request, f"New API key for {partner}: {new_key}")
        opts = self.model._meta

        return redirect(reverse(f"admin:{opts.app_label}_{opts.model_name}_change", args=[object_id]))


class PartnerCodeFilterMixin:
    def formfield_for_foreignkey(self, db_field: models.ForeignKey, request: HttpRequest, **kwargs: Any) -> Any:
        if (
            db_field.name == "partner"
            and self.model is not None
            and (temp_instance := self.model())
            and (expected_code := temp_instance.get_expected_partner_code())
        ):
            kwargs["queryset"] = Partner.objects.filter(code=expected_code)

        return super().formfield_for_foreignkey(db_field, request, **kwargs)
