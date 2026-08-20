from django.core.exceptions import ValidationError
from django.db.models import DateTimeField, Model
from polymorphic.models import PolymorphicModel
from simple_history.models import HistoricalRecords


class BaseModel(Model):
    created_at = DateTimeField(auto_now_add=True, verbose_name="Created At")
    updated_at = DateTimeField(auto_now=True, verbose_name="Updated At")
    history = HistoricalRecords(inherit=True)

    class Meta:
        abstract = True


class BasePolymorphicModel(BaseModel, PolymorphicModel):
    class Meta:
        abstract = True

    @property
    def value(self) -> str:
        return "-"

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)

    def clean(self) -> None:
        super().clean()
        self.validate_partner_code()

    def validate_partner_code(self) -> None:
        get_expected_code = getattr(self, "get_expected_partner_code", None)
        if callable(get_expected_code) and hasattr(self, "kind"):
            if (expected_code := get_expected_code()) and self.kind != expected_code:
                raise ValidationError(
                    {"partner": f"{self.__class__.__name__} must have a partner with code {expected_code}."}
                )
