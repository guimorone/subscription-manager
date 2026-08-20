import structlog
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django_countries.fields import CountryField

from users.utils import BRAZIL_CODE, fetch_address_by_zip_code
from utils.models import BaseModel

logger = structlog.get_logger(__name__)

User = get_user_model()


class UserAddress(BaseModel):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="address", db_index=True, verbose_name="User"
    )
    country = CountryField(verbose_name="Country")
    state = models.CharField(max_length=100, blank=True, verbose_name="State/Province")
    city = models.CharField(max_length=100, verbose_name="City")
    street = models.CharField(max_length=255, verbose_name="Street")
    number = models.CharField(max_length=255, blank=True, verbose_name="Number")
    neighbourhood = models.CharField(max_length=100, blank=True, verbose_name="Neighbourhood")
    zip_code = models.CharField(max_length=50, verbose_name="ZIP/Postal Code")

    class Meta:
        verbose_name = "User Address"
        verbose_name_plural = "User Addresses"
        db_table = "users_user_address"

    def _fetch_address_data(self) -> None:
        if not self.zip_code:
            return

        try:
            if address_data := fetch_address_by_zip_code(self.zip_code, self.country):
                self.city = address_data.city or self.city
                self.state = address_data.state or self.state
                self.street = address_data.street or self.street
                self.neighbourhood = address_data.neighbourhood or self.neighbourhood

                logger.info(
                    "Fetched address data from zip code",
                    zip_code=self.zip_code,
                    city=self.city,
                    state=self.state,
                    neighbourhood=self.neighbourhood,
                    country=self.country.code,
                )
        except Exception as e:
            logger.warning(
                "Failed to fetch address from zip code",
                zip_code=self.zip_code,
                country=self.country.code,
                error=str(e),
                exc_info=True,
            )

    def _validate_brazil_address(self) -> None:
        if self.country.code != BRAZIL_CODE:
            return

        if not self.state:
            raise ValidationError({"state": "State is required for Brazil addresses."})

    def _validate_country_address(self) -> None:
        validators = {BRAZIL_CODE: self._validate_brazil_address}

        if validator := validators.get(self.country.code):
            validator()

    def clean(self) -> None:
        self._fetch_address_data()
        super().clean()
        self._validate_country_address()

    def __str__(self) -> str:
        parts = []
        street_str = self.street
        if self.number:
            street_str = f"{street_str}, {self.number}"

        if street_str:
            parts.append(street_str)
        if self.neighbourhood:
            parts.append(self.neighbourhood)
        parts.append(self.city)
        if self.state:
            parts.append(self.state)
        parts.append(self.country.code)
        parts.append(self.zip_code)

        return ", ".join(parts)
