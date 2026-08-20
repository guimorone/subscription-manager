from typing import Any

from django.http import HttpRequest
from unfold.admin import ModelAdmin
from unfold.datasets import BaseDataset as UnfoldBaseDataset


class BaseDatasetAdmin(ModelAdmin):
    list_per_page = 20

    def get_list_display(self, request: HttpRequest) -> list[str]:
        list_display = list(super().get_list_display(request))
        return [*list_display, "created_at", "updated_at"]

    def get_list_filter(self, request: HttpRequest) -> tuple[Any, ...]:
        list_filter = tuple(super().get_list_filter(request))
        return (*list_filter, "created_at", "updated_at")


class BaseDataset(UnfoldBaseDataset):
    tab = True
