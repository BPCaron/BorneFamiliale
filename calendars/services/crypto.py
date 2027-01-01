from cryptography.fernet import Fernet
from django.conf import settings

# Ce module ne doit importer aucun modèle : models.py l'importe déjà, et
# l'import deviendrait circulaire.


def encrypt(value: str) -> str:
    """
    Chiffre un texte avec Fernet.

    Le même texte donne un résultat différent à chaque appel : c'est voulu.
    encode/decode font le passage entre texte et octets, exigé par Fernet.
    """
    cipher = Fernet(settings.CALENDAR_ENCRYPTION_KEY)
    return cipher.encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt(value: str) -> str:
    """
    Déchiffre un texte. Lève InvalidToken si la clé est mauvaise ou si la
    valeur a été altérée.
    """
    cipher = Fernet(settings.CALENDAR_ENCRYPTION_KEY)
    return cipher.decrypt(value.encode("utf-8")).decode("utf-8")
