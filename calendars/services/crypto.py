from cryptography.fernet import Fernet
from django.conf import settings


def encrypt(value: str) -> str:
    cipher = Fernet(settings.CALENDAR_ENCRYPTION_KEY)
    return cipher.encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt(value: str) -> str:
    cipher = Fernet(settings.CALENDAR_ENCRYPTION_KEY)
    return cipher.decrypt(value.encode("utf-8")).decode("utf-8")