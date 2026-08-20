from django.contrib import admin
from django_celery_beat.admin import (
    ClockedScheduleAdmin as BaseClockedScheduleAdmin,
    PeriodicTaskAdmin as BasePeriodicTaskAdmin,
    PeriodicTaskForm,
    TaskSelectWidget,
)
from django_celery_beat.models import ClockedSchedule, CrontabSchedule, IntervalSchedule, PeriodicTask, SolarSchedule
from unfold.widgets import UnfoldAdminSelectWidget, UnfoldAdminTextInputWidget

from utils.admin import Base3rdPartyAdmin

admin.site.unregister(PeriodicTask)
admin.site.unregister(IntervalSchedule)
admin.site.unregister(CrontabSchedule)
admin.site.unregister(SolarSchedule)
admin.site.unregister(ClockedSchedule)


class UnfoldTaskSelectWidget(UnfoldAdminSelectWidget, TaskSelectWidget):
    pass


class UnfoldPeriodicTaskForm(PeriodicTaskForm):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["task"].widget = UnfoldAdminTextInputWidget()
        self.fields["regtask"].widget = UnfoldTaskSelectWidget()


@admin.register(ClockedSchedule)
class ClockedScheduleAdmin(BaseClockedScheduleAdmin, Base3rdPartyAdmin):
    readonly_fields = ()


@admin.register(CrontabSchedule)
class CrontabScheduleAdmin(Base3rdPartyAdmin):
    readonly_fields = ()


@admin.register(IntervalSchedule)
class IntervalScheduleAdmin(Base3rdPartyAdmin):
    readonly_fields = ()


@admin.register(PeriodicTask)
class PeriodicTaskAdmin(BasePeriodicTaskAdmin, Base3rdPartyAdmin):
    form = UnfoldPeriodicTaskForm
    readonly_fields = ("last_run_at",)


@admin.register(SolarSchedule)
class SolarScheduleAdmin(Base3rdPartyAdmin):
    readonly_fields = ()
