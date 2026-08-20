import json
from collections.abc import Sequence
from typing import Any

from django import forms
from django.core.exceptions import FieldDoesNotExist
from django.db import models

from utils.encryption import decrypt, encrypt, generate_hash

HASHED_FIELD_MAX_LENGTH = 128


class EncryptedTextField(models.TextField):
    """
    A CharField that stores data encrypted using Fernet encryption.
    Data is automatically encrypted when saving and decrypted when reading.
    """

    def __init__(self, *args, **kwargs) -> None:
        kwargs.setdefault("db_index", True)
        kwargs.setdefault("help_text", "This field will be encrypted in the database level")
        super().__init__(*args, **kwargs)

    def get_prep_value(self, value: str | None) -> str | None:
        if value is None or value == "":
            return value

        return encrypt(value)

    def from_db_value(self, value: str | None, _expression: Any = None, _connection: Any = None) -> str | None:
        if value is None or value == "":
            return value

        return decrypt(value)


class EncryptedJSONField(EncryptedTextField):
    def to_python(self, value: Any) -> dict | list | None:
        if value is None or value == "":
            return None
        if isinstance(value, (dict, list)):
            return value
        if isinstance(value, str):
            return json.loads(value)

        return value

    def get_prep_value(self, value: dict | list | None) -> str | None:
        if value is None:
            return None

        return super().get_prep_value(json.dumps(value, sort_keys=True))

    def from_db_value(self, value: str | None, _expression: Any = None, _connection: Any = None) -> dict | list | None:
        if value is None or value == "":
            return None

        decrypted = super().from_db_value(value)
        if decrypted is None:
            return None

        return json.loads(decrypted)

    def formfield(
        self,
        form_class: type[forms.Field] | None = None,
        choices_form_class: type[forms.ChoiceField] | None = None,
        **kwargs,
    ) -> forms.Field | None:
        return super().formfield(form_class=forms.JSONField, choices_form_class=choices_form_class, **kwargs)


class HashedCharField(models.CharField):
    """
    A CharField that stores data as a one-way hash.
    The original value cannot be retrieved - only used for comparison/lookup.
    """

    def __init__(self, *args, **kwargs) -> None:
        kwargs.setdefault("max_length", HASHED_FIELD_MAX_LENGTH)
        kwargs.setdefault("db_index", True)
        super().__init__(*args, **kwargs)

    def get_prep_value(self, value: str | None) -> str | None:
        if value is None or value == "":
            return value

        return generate_hash(value)


class HashedEncryptedTextField(EncryptedTextField):
    """
    A CharField that stores encrypted data and auto-manages companion hash and indexed fields.

    The hash field enables unique constraints and lookups without decrypting.
    The indexed field stores the last N characters for partial search.

    Args:
        hash_field: Name of the field to store the hash (for unique lookups)
        indexed_field: Optional name of field to store last N chars (for partial search)
        indexed_length: Number of trailing characters to store in indexed_field (default: 4)
        hash_field_unique: Whether the hash field should have unique constraint (default: False)
    """

    def __init__(
        self,
        hash_field: str,
        indexed_field: str | None = None,
        indexed_length: int = 4,
        hash_field_unique: bool = False,
        *args,
        **kwargs,
    ) -> None:
        self.hash_field = hash_field
        self.indexed_field = indexed_field
        self.indexed_length = indexed_length
        self.hash_field_unique = hash_field_unique
        super().__init__(*args, **kwargs)

    def contribute_to_class(self, cls: type[models.Model], name: str, private_only: bool = False) -> None:
        if not hasattr(self, "_hash_field"):
            try:
                cls._meta.get_field(self.hash_field)
            except FieldDoesNotExist:
                self.add_hash_field(cls)

        if self.indexed_field and not hasattr(self, "_indexed_field"):
            try:
                cls._meta.get_field(self.indexed_field)
            except FieldDoesNotExist:
                self.add_indexed_field(cls)

        super().contribute_to_class(cls, name, private_only)

    def add_hash_field(self, cls: type[models.Model]) -> None:
        hash_field_instance = HashedCharField(unique=self.hash_field_unique, editable=False, verbose_name="Hashed Code")
        hash_field_instance.creation_counter = self.creation_counter - 1

        cls.add_to_class(self.hash_field, hash_field_instance)
        self._hash_field = hash_field_instance

    def add_indexed_field(self, cls: type[models.Model]) -> None:
        if not self.indexed_field:
            return

        indexed_field_instance = models.CharField(
            max_length=self.indexed_length, db_index=True, editable=False, verbose_name="Indexed Code"
        )
        indexed_field_instance.creation_counter = self.creation_counter - 1

        cls.add_to_class(self.indexed_field, indexed_field_instance)
        self._indexed_field = indexed_field_instance

    def deconstruct(self) -> tuple[str, str, Sequence[Any], dict[str, Any]]:
        name, path, args, kwargs = super().deconstruct()
        kwargs["hash_field"] = self.hash_field
        if self.indexed_field:
            kwargs["indexed_field"] = self.indexed_field
        if self.indexed_length != 4:
            kwargs["indexed_length"] = self.indexed_length
        if self.hash_field_unique:
            kwargs["hash_field_unique"] = self.hash_field_unique

        return name, path, args, kwargs

    def pre_save(self, model_instance: models.Model, add: bool) -> str | None:
        if value := getattr(model_instance, self.attname):
            setattr(model_instance, self.hash_field, value)
            if self.indexed_field:
                indexed_value = value[-self.indexed_length :] if len(value) >= self.indexed_length else value
                setattr(model_instance, self.indexed_field, indexed_value)

        return super().pre_save(model_instance, add)
