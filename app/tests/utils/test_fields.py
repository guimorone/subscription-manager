from typing import Any
from unittest.mock import MagicMock, patch

from utils.fields import (
    HASHED_FIELD_MAX_LENGTH,
    EncryptedJSONField,
    EncryptedTextField,
    HashedCharField,
    HashedEncryptedTextField,
)


@patch("utils.fields.encrypt")
@patch("utils.fields.decrypt")
def test_encrypted_text_field_get_prep_value_none(mock_decrypt: Any, mock_encrypt: Any) -> None:
    field = EncryptedTextField()
    assert field.get_prep_value(None) is None
    assert field.get_prep_value("") == ""
    mock_encrypt.assert_not_called()


@patch("utils.fields.encrypt")
def test_encrypted_text_field_get_prep_value_encrypts(mock_encrypt: Any) -> None:
    mock_encrypt.return_value = "encrypted"
    field = EncryptedTextField()
    assert field.get_prep_value("plain") == "encrypted"
    mock_encrypt.assert_called_once_with("plain")


@patch("utils.fields.decrypt")
def test_encrypted_text_field_from_db_value_decrypts(mock_decrypt: Any) -> None:
    mock_decrypt.return_value = "plain"
    field = EncryptedTextField()
    assert field.from_db_value("encrypted") == "plain"
    mock_decrypt.assert_called_once_with("encrypted")


@patch("utils.fields.decrypt")
def test_encrypted_text_field_from_db_value_none(mock_decrypt: Any) -> None:
    field = EncryptedTextField()
    assert field.from_db_value(None) is None
    assert field.from_db_value("") == ""
    mock_decrypt.assert_not_called()


def test_encrypted_json_field_to_python() -> None:
    field = EncryptedJSONField()
    assert field.to_python(None) is None
    assert field.to_python("") is None
    assert field.to_python({"a": 1}) == {"a": 1}
    assert field.to_python("[1,2]") == [1, 2]


@patch("utils.fields.EncryptedTextField.get_prep_value")
def test_encrypted_json_field_get_prep_value(mock_super_get_prep: Any) -> None:
    mock_super_get_prep.return_value = "enc"
    field = EncryptedJSONField()
    assert field.get_prep_value({"a": 1}) == "enc"
    mock_super_get_prep.assert_called_once()


def test_hashed_char_field_default_max_length() -> None:
    field = HashedCharField()
    assert field.max_length == HASHED_FIELD_MAX_LENGTH


def test_hashed_char_field_get_prep_value_none() -> None:
    field = HashedCharField()
    assert field.get_prep_value(None) is None
    assert field.get_prep_value("") == ""


def test_hashed_char_field_get_prep_value_hashes() -> None:
    field = HashedCharField()
    out = field.get_prep_value("secret")
    assert out is not None
    assert out != "secret"
    assert len(out) == 96


def test_hashed_encrypted_text_field_deconstruct() -> None:
    field = HashedEncryptedTextField(hash_field="hashed_code", indexed_field="idx", indexed_length=6)
    _name, _path, _args, kwargs = field.deconstruct()
    assert kwargs["hash_field"] == "hashed_code"
    assert kwargs["indexed_field"] == "idx"
    assert kwargs["indexed_length"] == 6


def test_hashed_encrypted_text_field_pre_save_sets_hash_and_indexed() -> None:
    field = HashedEncryptedTextField(hash_field="hashed_code", indexed_field="idx", indexed_length=4)
    field.attname = "code"
    model_instance = MagicMock()
    model_instance.code = "12345678"
    field.pre_save(model_instance, True)
    assert getattr(model_instance, "hashed_code") == "12345678"
    assert getattr(model_instance, "idx") == "5678"
