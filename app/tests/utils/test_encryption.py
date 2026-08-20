from typing import Any
from unittest.mock import patch

from cryptography.fernet import Fernet

from utils.encryption import decrypt, encrypt, generate_hash


@patch("utils.encryption._encryptor")
def test_encrypt_decrypt_roundtrip(mock_encryptor: Any) -> None:
    enc = Fernet(Fernet.generate_key())
    mock_encryptor.encrypt.side_effect = enc.encrypt
    mock_encryptor.decrypt.side_effect = enc.decrypt
    value = "secret"
    encrypted = encrypt(value)
    assert encrypted != value
    decrypted = decrypt(encrypted)
    assert decrypted == value


def test_generate_hash_deterministic() -> None:
    h1 = generate_hash("value")
    h2 = generate_hash("value")
    assert h1 == h2


def test_generate_hash_length() -> None:
    h = generate_hash("value")
    assert len(h) == 64 + 32


def test_generate_hash_different_inputs() -> None:
    assert generate_hash("a") != generate_hash("b")


def test_generate_hash_contains_salt_suffix() -> None:
    h = generate_hash("x")
    assert len(h) == 96
    salt = h[64:]
    assert len(salt) == 32
    assert all(c in "0123456789abcdef" for c in salt)
