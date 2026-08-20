from django.db import models
from django_countries.fields import CountryField

from utils.models import BaseModel


class Region(BaseModel):
    code = models.CharField(max_length=50, unique=True, db_index=True, verbose_name="Code")
    countries = CountryField(multiple=True, blank=True, verbose_name="Countries")

    class Meta:
        verbose_name = "Region"
        verbose_name_plural = "Regions"
        db_table = "territories_region"

    def __str__(self) -> str:
        return self.code
