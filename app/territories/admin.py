from typing import ClassVar

from django.contrib import admin
from django.forms import ModelForm
from unfold.widgets import UnfoldAdminSelect2MultipleWidget

from territories.models import Region
from utils.admin import BaseSmallVolumeAdmin


class RegionForm(ModelForm):
    class Meta:
        model = Region
        fields = ("code", "countries")
        widgets: ClassVar[dict[str, type]] = {"countries": UnfoldAdminSelect2MultipleWidget}


@admin.register(Region)
class RegionAdmin(BaseSmallVolumeAdmin):
    form = RegionForm
    list_display = ("id", "code", "countries")
    search_fields = ("code",)
