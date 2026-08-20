from hashlib import sha256

from cryptography.fernet import Fernet

from utils.config import config

_encryptor = Fernet(config.django.encryption_secret_key.encode())


def encrypt(value: str) -> str:
    return _encryptor.encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt(encrypted_value: str) -> str:
    return _encryptor.decrypt(encrypted_value.encode("utf-8")).decode("utf-8")


def generate_hash(value: str) -> str:
    salt = sha256(value.encode("utf-8")).hexdigest()[:32]
    combined = f"{value}{salt}"

    return sha256(combined.encode("utf-8")).hexdigest() + salt
