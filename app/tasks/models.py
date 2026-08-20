from django_celery_beat.models import ClockedSchedule, CrontabSchedule, IntervalSchedule, PeriodicTask, SolarSchedule
from simple_history import register

register(ClockedSchedule, app="tasks")
register(CrontabSchedule, app="tasks")
register(IntervalSchedule, app="tasks")
register(PeriodicTask, app="tasks")
register(SolarSchedule, app="tasks")
